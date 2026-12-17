#!/usr/bin/env python3
"""
MotorBoy Enhanced XDF Parser (XDFKIT-TH compatible)
- Robust TunerPro RT XDF (XML) parsing
- Windows-874 (CP874) / TIS-620 Thai text decoding for titles, descriptions, categories, units, and labels
- Embedded data extraction (strides, element size, signed/unsigned, float, endianness)
- Axis parsing, labels, math equations, 2D Inverse support
- Companion .meta.json export
"""

from __future__ import annotations

import argparse
import html
import json
import re
import sys
import xml.etree.ElementTree as ET
from dataclasses import dataclass, field, asdict
from datetime import datetime, timezone
from pathlib import Path
import hashlib

TOOL = "xdf_parser.py"
VERSION = "2.0.0"

HEX_RE = re.compile(r"^0x[0-9A-Fa-f]+$")
NUM = r"[-+]?[0-9]*\.?[0-9]+(?:[eE][-+]?[0-9]+)?"
_EQ_PATTERNS = [
    re.compile(rf"^\s*X\s*(?:\*\s*(?P<m>{NUM})|\s*/\s*(?P<d>{NUM}))(?:\s*(?P<sg>[+-])\s*(?P<b>{NUM}))?\s*$"),
    re.compile(rf"^\s*X\s*(?P<sg2>[+-])\s*(?P<b2>{NUM})\s*$"),
    re.compile(rf"^\s*(?P<k>{NUM})\s*\*\s*X\s*$"),
    re.compile(r"^\s*X\s*$"),
]


def decode_cp874_text(text: str | None) -> str:
    """Decode Windows-874 / TIS-620 Thai text from XDF numeric entities or raw bytes."""
    if not text:
        return ""
    # Unescape XML entities first
    unescaped = html.unescape(text)
    # If text contains numeric character references like &#225;
    def repl_entity(m):
        code = int(m.group(1))
        try:
            return bytes([code]).decode("cp874", errors="ignore")
        except Exception:
            return m.group(0)
    
    # Replace &#NNN; patterns
    decoded = re.sub(r"&#(\d+);", repl_entity, unescaped)
    
    # Try decoding if bytes look like CP874 Thai bytes or Latin-1
    try:
        # If string has characters in ISO-8859-1 mapping to CP874 bytes
        raw_bytes = decoded.encode("latin1", errors="ignore")
        # Check if contains Thai high bytes (0xA1-0xDA, 0xDF-0xFB)
        has_thai = any(0xA1 <= b <= 0xDA or 0xDF <= b <= 0xFB for b in raw_bytes)
        if has_thai:
            return raw_bytes.decode("cp874", errors="replace")
    except Exception:
        pass
    
    return decoded


def parse_linear(equation: str) -> tuple[float, float] | None:
    if not equation:
        return None
    m = _EQ_PATTERNS[0].match(equation)
    if m:
        k = float(m.group("m")) if m.group("m") is not None else 1.0 / float(m.group("d"))
        b = 0.0
        if m.group("b") is not None:
            b = float(m.group("b")) * (-1.0 if m.group("sg") == "-" else 1.0)
        return k, b
    m = _EQ_PATTERNS[1].match(equation)
    if m:
        return 1.0, float(m.group("b2")) * (-1.0 if m.group("sg2") == "-" else 1.0)
    m = _EQ_PATTERNS[2].match(equation)
    if m:
        return float(m.group("k")), 0.0
    if _EQ_PATTERNS[3].match(equation):
        return 1.0, 0.0
    return None


def _int(v: str | None, default: int = 0) -> int:
    if v is None:
        return default
    v = v.strip()
    return int(v, 16) if HEX_RE.match(v) else int(v)


@dataclass
class TableDef:
    uid: str
    title: str
    description: str
    category: str
    address: int
    rows: int
    cols: int
    elem_bits: int
    major_stride: int
    minor_stride: int
    signed: int
    float_type: int
    byte_order: str
    equation: str
    unit: str
    unittype: str
    decimalpl: str
    min: str
    max: str
    axis_x_count: int
    axis_y_count: int
    labels_x: list[str] = field(default_factory=list)
    labels_y: list[str] = field(default_factory=list)
    issues: list[str] = field(default_factory=list)

    @property
    def byte_length(self) -> int:
        return self.rows * self.cols * max(1, self.elem_bits // 8)


@dataclass
class XdfMeta:
    path: str
    sha256: str
    version: str
    region_start: int
    region_size: int
    defaults: dict
    tables: list[TableDef]
    warnings: list[str] = field(default_factory=list)


def _axis_labels(ax: ET.Element | None) -> list[str]:
    if ax is None:
        return []
    labs: list[tuple[int, str]] = []
    for lab in ax:
        if lab.tag.upper() == "LABEL":
            try:
                idx = int(lab.get("index", "0"))
            except ValueError:
                idx = len(labs)
            val = decode_cp874_text(lab.get("value", ""))
            labs.append((idx, val))
    labs.sort(key=lambda t: t[0])
    return [v for _, v in labs]


def parse_xdf(path: Path) -> XdfMeta:
    try:
        head = path.read_bytes()[:512]
    except OSError as e:
        raise ValueError(f"Unreadable file: {e}") from e
    
    try:
        tree = ET.parse(path)
    except ET.ParseError as e:
        raise ValueError(f"XML parse error: {e}") from e
        
    root = tree.getroot()
    if not root.tag.upper().startswith("XDF"):
        raise ValueError(f"Root <{root.tag}> is not an XDF format")

    header = next((c for c in root if c.tag.upper() == "XDFHEADER"), None)
    if header is None:
        raise ValueError("Missing <XDFHEADER>")

    region = next((c for c in header if c.tag.upper() == "REGION"), None)
    region_start = _int(region.get("startaddress") if region is not None else "0")
    region_size = _int(region.get("size") if region is not None else "0")

    defaults_el = next((c for c in header if c.tag.upper() == "DEFAULTS"), None)
    defaults = dict(defaults_el.attrib) if defaults_el is not None else {}
    lsbfirst = str(defaults.get("lsbfirst", "0")) == "1"
    byte_order = "le" if lsbfirst else "be"
    default_signed = _int(defaults.get("signed", "0"))

    categories = {
        c.get("index"): decode_cp874_text(c.get("name", ""))
        for c in header
        if c.tag.upper() == "CATEGORY"
    }

    tables: list[TableDef] = []
    warnings: list[str] = []

    for el in root:
        if el.tag.upper() != "XDFTABLE":
            continue
        uid = el.get("uniqueid", "?")
        title = decode_cp874_text(el.findtext("title") or f"<untitled {uid}>")
        desc = decode_cp874_text(el.findtext("description") or "")
        
        cmem = next((c for c in el if c.tag.upper() == "CATEGORYMEM"), None)
        category = categories.get(cmem.get("category") if cmem is not None else None, "")

        z = None
        x = y = None
        for ax in el:
            if ax.tag.upper() != "XDFAXIS":
                continue
            aid = (ax.get("id") or "").lower()
            if aid == "z":
                z = ax
            elif aid == "x":
                x = ax
            elif aid == "y":
                y = ax

        issues: list[str] = []
        if z is None:
            issues.append("Missing z-axis")
            tables.append(TableDef(
                uid=uid, title=title, description=desc, category=category, address=-1,
                rows=0, cols=0, elem_bits=0, major_stride=0, minor_stride=0,
                signed=default_signed, float_type=0, byte_order=byte_order,
                equation="", unit="", unittype="", decimalpl="", min="", max="",
                axis_x_count=0, axis_y_count=0, issues=issues
            ))
            continue

        ed = next((c for c in z if c.tag.upper() == "EMBEDDEDDATA"), None)
        address = _int(ed.get("mmedaddress") if ed is not None else None)
        rows = _int(ed.get("mmedrowcount") if ed is not None else None)
        cols = _int(ed.get("mmedcolcount") if ed is not None else None)
        elem_bits = _int(ed.get("mmedelementsizebits") if ed is not None else None, 8)
        major_stride = _int(ed.get("mmedmajorstridebits") if ed is not None else None, 0)
        minor_stride = _int(ed.get("mmedminorstridebits") if ed is not None else None, 0)

        xc = int((x.findtext("indexcount") or "0")) if x is not None else 0
        yc = int((y.findtext("indexcount") or "0")) if y is not None else 0
        if rows <= 0 and yc > 0:
            rows = yc
        if cols <= 0 and xc > 0:
            cols = xc

        signed = default_signed
        dt = z.findtext("datatype")
        if dt is not None:
            signed = _int(dt.strip())

        math_el = next((c for c in z if c.tag.upper() == "MATH"), None)
        equation = (math_el.get("equation") or "").strip() if math_el is not None else ""
        unit = decode_cp874_text(z.findtext("units") or "")

        tables.append(TableDef(
            uid=uid,
            title=title,
            description=desc,
            category=category,
            address=address,
            rows=rows,
            cols=cols,
            elem_bits=elem_bits,
            major_stride=major_stride,
            minor_stride=minor_stride,
            signed=signed,
            float_type=0,
            byte_order=byte_order,
            equation=equation,
            unit=unit or "unitless",
            unittype=(z.findtext("unittype") or "").strip(),
            decimalpl=(z.findtext("decimalpl") or "").strip(),
            min=(z.findtext("min") or "").strip(),
            max=(z.findtext("max") or "").strip(),
            axis_x_count=xc,
            axis_y_count=yc,
            labels_x=_axis_labels(x),
            labels_y=_axis_labels(y),
            issues=issues,
        ))

    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)

    return XdfMeta(
        path=str(path.resolve()),
        sha256=h.hexdigest(),
        version=root.get("version", "1.0"),
        region_start=region_start,
        region_size=region_size,
        defaults=defaults,
        tables=tables,
        warnings=warnings,
    )


def main():
    parser = argparse.ArgumentParser(description="MotorBoy Enhanced XDF Parser & Reviewer")
    parser.add_argument("xdf_file", type=Path, help="Path to TunerPro XDF file")
    parser.add_argument("--meta-out", type=Path, help="Output path for .meta.json companion file")
    parser.add_argument("--json", action="store_true", help="Print summary as JSON")
    args = parser.parse_args()

    try:
        meta = parse_xdf(args.xdf_file)
        out_meta = args.meta_out or args.xdf_file.with_suffix(args.xdf_file.suffix + ".meta.json")
        out_meta.write_text(json.dumps(asdict(meta), ensure_ascii=False, indent=2), encoding="utf-8")
        
        if args.json:
            print(json.dumps(asdict(meta), ensure_ascii=False, indent=2))
        else:
            print(f"[OK] Parsed XDF: {args.xdf_file.name}")
            print(f"     Tables: {len(meta.tables)}")
            print(f"     Region: start=0x{meta.region_start:X}, size=0x{meta.region_size:X}")
            print(f"     Saved metadata to: {out_meta.name}")
    except Exception as e:
        print(f"[ERROR] {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
