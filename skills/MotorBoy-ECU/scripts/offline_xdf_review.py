#!/usr/bin/env python3
"""
ecu-xdf-convert-review — review TunerPro RT XDF definition sets (XML).

Checks: well-formed XML, root XDF/XDFFORMAT, XDFHEADER + REGION present,
per-table address/rows/cols, range fit vs declared region and (optional)
actual binary size, inventory diff vs a baseline. Never edits the XDF.

Binary / non-XML definitions are REFUSED (export via TunerPro RT instead).

Usage:
  python3 offline_xdf_review.py FILE.xdf [--bin ROM.bin] [--inventory OUT.json]
                        [--baseline PREV.json] [--out REPORT.md] [--force] [--json]

Exit codes: 0 = pass, 3 = pass-with-warnings, 1 = fail, 2 = refused/error.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import xml.etree.ElementTree as ET
from dataclasses import dataclass, field, asdict
from datetime import datetime, timezone
from pathlib import Path

TOOL = "offline_xdf_review.py"
VERSION = "1.0.0"

HEX_RE = re.compile(r"^0x[0-9A-Fa-f]+$")
NUM = r"[-+]?[0-9]*\.?[0-9]+(?:[eE][-+]?[0-9]+)?"
_EQ_PATTERNS = [
    # X*k, X*k±b, X/k, X/k±b
    re.compile(
        rf"^\s*X\s*(?:\*\s*(?P<m>{NUM})|\s*/\s*(?P<d>{NUM}))"
        rf"(?:\s*(?P<sg>[+-])\s*(?P<b>{NUM}))?\s*$"
    ),
    # X±b
    re.compile(rf"^\s*X\s*(?P<sg2>[+-])\s*(?P<b2>{NUM})\s*$"),
    # k*X
    re.compile(rf"^\s*(?P<k>{NUM})\s*\*\s*X\s*$"),
    # plain X
    re.compile(r"^\s*X\s*$"),
]


import html

def decode_cp874_text(text: str | None) -> str:
    """Decode Windows-874 / TIS-620 Thai text from XDF numeric entities or raw bytes."""
    if not text:
        return ""
    unescaped = html.unescape(text)
    def repl_entity(m):
        code = int(m.group(1))
        try:
            return bytes([code]).decode("cp874", errors="ignore")
        except Exception:
            return m.group(0)
    decoded = re.sub(r"&#(\d+);", repl_entity, unescaped)
    try:
        raw_bytes = decoded.encode("latin1", errors="ignore")
        has_thai = any(0xA1 <= b <= 0xDA or 0xDF <= b <= 0xFB for b in raw_bytes)
        if has_thai:
            return raw_bytes.decode("cp874", errors="replace")
    except Exception:
        pass
    return decoded


def parse_linear(equation: str) -> tuple[float, float] | None:
    """Parse a linear scale equation to (multiplier, offset); None if not linear."""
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


class XdfError(Exception):
    """Structural problem that prevents parsing (→ verdict fail/refused)."""


def _int(v: str | None, default: int = 0) -> int:
    if v is None:
        return default
    v = v.strip()
    return int(v, 16) if HEX_RE.match(v) else int(v)


@dataclass
class TableDef:
    uid: str
    title: str
    category: str
    address: int
    rows: int
    cols: int
    elem_bits: int
    signed: int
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
class XdfDef:
    path: str
    sha256: str
    version: str
    region_start: int
    region_size: int
    defaults: dict
    tables: list[TableDef]
    warnings: list[str] = field(default_factory=list)


def _axis_labels(ax: ET.Element | None) -> list[str]:
    """Ordered <LABEL value=...> list for an axis (index-sorted)."""
    if ax is None:
        return []
    labs: list[tuple[int, str]] = []
    for lab in ax:
        if lab.tag.upper() == "LABEL":
            try:
                idx = int(lab.get("index", "0"))
            except ValueError:
                idx = len(labs)
            labs.append((idx, lab.get("value", "")))
    labs.sort(key=lambda t: t[0])
    return [v for _, v in labs]


def _sha256(path: Path) -> str:
    import hashlib

    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def parse_xdf(path: Path) -> XdfDef:
    """Parse a TunerPro XDF (XML). Raises XdfError on structural problems."""
    try:
        head = path.read_bytes()[:512]
    except OSError as e:
        raise XdfError(f"unreadable: {e}") from e
    if b"<" not in head.lstrip()[:64]:
        raise XdfError(
            "not an XML definition (binary/unknown format) — export the "
            "definition from TunerPro RT as XML and review the export"
        )
    try:
        tree = ET.parse(path)
    except ET.ParseError as e:
        raise XdfError(f"XML not well-formed: {e}") from e
    root = tree.getroot()
    if not root.tag.upper().startswith("XDF"):
        raise XdfError(f"root element <{root.tag}> is not an XDF definition")

    header = None
    for child in root:
        if child.tag.upper() == "XDFHEADER":
            header = child
            break
    if header is None:
        raise XdfError("missing <XDFHEADER>")

    region_start, region_size = 0, 0
    region = next((c for c in header if c.tag.upper() == "REGION"), None)
    if region is None:
        raise XdfError("missing <REGION> in header (ROM size unknown)")
    region_start = _int(region.get("startaddress"))
    region_size = _int(region.get("size"))
    if region_size <= 0:
        raise XdfError("REGION size is zero or invalid")

    defaults_el = next((c for c in header if c.tag.upper() == "DEFAULTS"), None)
    defaults = dict(defaults_el.attrib) if defaults_el is not None else {}
    lsbfirst = str(defaults.get("lsbfirst", "0")) == "1"
    byte_order = "le" if lsbfirst else "be"
    default_signed = _int(defaults.get("signed", "0"))

    categories = {
        c.get("index"): c.get("name", "")
        for c in header
        if c.tag.upper() == "CATEGORY"
    }

    tables: list[TableDef] = []
    warnings: list[str] = []
    for el in root:
        if el.tag.upper() != "XDFTABLE":
            continue
        uid = el.get("uniqueid", "?")
        title = (el.findtext("title") or "").strip() or f"<untitled {uid}>"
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
            issues.append("missing z-axis (data) — cannot locate table")
            tables.append(
                TableDef(uid=uid, title=title, category=category, address=-1,
                         rows=0, cols=0, elem_bits=0, signed=default_signed,
                         byte_order=byte_order, equation="", unit="", unittype="",
                         decimalpl="", min="", max="", axis_x_count=0,
                         axis_y_count=0, issues=issues)
            )
            continue

        ed = next((c for c in z if c.tag.upper() == "EMBEDDEDDATA"), None)
        if ed is None or ed.get("mmedaddress") is None:
            issues.append("z-axis has no mmedaddress")
            address = -1
        else:
            address = _int(ed.get("mmedaddress"))
        rows = _int(ed.get("mmedrowcount") if ed is not None else None)
        cols = _int(ed.get("mmedcolcount") if ed is not None else None)
        elem_bits = _int(ed.get("mmedelementsizebits") if ed is not None else None, 8)

        xc = int((x.findtext("indexcount") or "0")) if x is not None else 0
        yc = int((y.findtext("indexcount") or "0")) if y is not None else 0
        if rows <= 0 and yc > 0:
            rows = yc
        if cols <= 0 and xc > 0:
            cols = xc
        if rows <= 0 or cols <= 0:
            issues.append(f"invalid dimensions rows={rows} cols={cols}")

        signed = default_signed
        dt = z.findtext("datatype")
        if dt is not None:
            signed = _int(dt.strip())
        elif x is not None and (x.findtext("datatype") or "").strip() not in (None, ""):
            pass

        math_el = next((c for c in z if c.tag.upper() == "MATH"), None)
        equation = (math_el.get("equation") or "").strip() if math_el is not None else ""
        unit = (z.findtext("units") or "").strip()
        tables.append(
            TableDef(
                uid=uid,
                title=title,
                category=category,
                address=address,
                rows=rows,
                cols=cols,
                elem_bits=elem_bits,
                signed=signed,
                byte_order=byte_order,
                equation=equation,
                unit=unit or "unknown",
                unittype=(z.findtext("unittype") or "").strip(),
                decimalpl=(z.findtext("decimalpl") or "").strip(),
                min=(z.findtext("min") or "").strip(),
                max=(z.findtext("max") or "").strip(),
                axis_x_count=xc,
                axis_y_count=yc,
                labels_x=_axis_labels(x),
                labels_y=_axis_labels(y),
                issues=issues,
            )
        )

    if not tables:
        raise XdfError("definition contains no <XDFTABLE> entries")

    return XdfDef(
        path=str(path.resolve()),
        sha256=_sha256(path),
        version=root.get("version", ""),
        region_start=region_start,
        region_size=region_size,
        defaults=defaults,
        tables=tables,
        warnings=warnings,
    )


def review(xdf: XdfDef, bin_path: Path | None = None) -> dict:
    """Range/consistency review → {'verdict': ..., 'issues': [...], ...}."""
    issues: list[dict] = []
    end = xdf.region_start + xdf.region_size
    bin_size = None
    if bin_path is not None:
        try:
            bin_size = bin_path.stat().st_size
        except OSError as e:
            issues.append({"level": "fail", "where": "bin", "msg": f"unreadable binary: {e}"})
        if bin_size is not None and bin_size != xdf.region_size:
            issues.append({
                "level": "warn", "where": "region",
                "msg": f"declared region size 0x{xdf.region_size:X} != binary size 0x{bin_size:X}",
            })

    for t in xdf.tables:
        for msg in t.issues:
            issues.append({"level": "fail", "where": t.title, "msg": msg})
        if t.address < 0:
            continue
        lo, hi = t.address, t.address + t.byte_length
        if hi > end:
            issues.append({
                "level": "fail", "where": t.title,
                "msg": f"table 0x{t.address:X}+{t.byte_length}B overruns declared region (end 0x{end:X})",
            })
        if bin_size is not None and hi > bin_size:
            issues.append({
                "level": "fail", "where": t.title,
                "msg": f"table 0x{t.address:X}+{t.byte_length}B overruns binary (size 0x{bin_size:X})",
            })
        if t.equation and parse_linear(t.equation) is None:
            issues.append({
                "level": "warn", "where": t.title,
                "msg": f"non-linear/unsupported scale equation {t.equation!r} (raw values only on extract)",
            })
        if t.unit == "unknown":
            issues.append({
                "level": "warn", "where": t.title,
                "msg": "no <units> in definition — unit exported as unknown",
            })

    verdict = "pass"
    if any(i["level"] == "fail" for i in issues):
        verdict = "fail"
    elif issues:
        verdict = "pass-with-warnings"
    return {"verdict": verdict, "issues": issues, "table_count": len(xdf.tables)}


def inventory(xdf: XdfDef) -> dict:
    return {
        "path": xdf.path,
        "sha256": xdf.sha256,
        "version": xdf.version,
        "region": {"start": xdf.region_start, "size": xdf.region_size},
        "tables": {
            t.title: {
                "uid": t.uid, "address": hex(t.address), "rows": t.rows,
                "cols": t.cols, "elem_bits": t.elem_bits, "byte_order": t.byte_order,
                "equation": t.equation, "unit": t.unit,
            }
            for t in xdf.tables
        },
    }


def diff_inventory(old: dict, new: dict) -> dict:
    ot, nt = old.get("tables", {}), new.get("tables", {})
    added = sorted(set(nt) - set(ot))
    removed = sorted(set(ot) - set(nt))
    changed = sorted(
        t for t in set(ot) & set(nt) if ot[t] != nt[t]
    )
    return {"added": added, "removed": removed, "changed": changed}


def render_report(xdf: XdfDef, rev: dict, idiff: dict | None, bin_path: Path | None) -> str:
    now = datetime.now(timezone.utc).isoformat(timespec="seconds")
    lines = [
        "# XDF Conversion Review",
        "",
        f"- tool: `{TOOL}` v{VERSION}",
        f"- generated_utc: {now}",
        f"- definition: `{xdf.path}` sha256={xdf.sha256}",
        f"- xdf version attr: {xdf.version or '(none)'}",
        f"- declared region: start=0x{xdf.region_start:X} size=0x{xdf.region_size:X}",
    ]
    if bin_path:
        lines.append(f"- binary: `{bin_path}` (cross-check)")
    lines += ["", f"**Verdict: {rev['verdict'].upper()}** ({rev['table_count']} tables)", ""]
    if idiff is not None:
        lines += [
            "## Inventory diff vs baseline",
            f"- added: {idiff['added'] or '—'}",
            f"- removed: {idiff['removed'] or '—'}",
            f"- changed: {idiff['changed'] or '—'}",
            "",
        ]
    lines += [
        "## Tables",
        "",
        "| title | address | dims | bytes | scale | unit | category |",
        "|-------|---------|------|-------|-------|------|----------|",
    ]
    for t in xdf.tables:
        addr = f"0x{t.address:X}" if t.address >= 0 else "—"
        lines.append(
            f"| {t.title} | {addr} | {t.rows}×{t.cols} | {t.byte_length} "
            f"| `{t.equation or '—'}` | {t.unit} | {t.category or '—'} |"
        )
    if rev["issues"]:
        lines += ["", "## Issues", ""]
        for i in rev["issues"]:
            lines.append(f"- **{i['level'].upper()}** · {i['where']}: {i['msg']}")
    lines += ["", "---", "Inputs were read-only; this report is a new file.", ""]
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description="Review a TunerPro RT XDF conversion (read-only)")
    p.add_argument("xdf", type=Path, help="XDF definition file (XML)")
    p.add_argument("--bin", type=Path, default=None, help="ROM binary for size cross-check")
    p.add_argument("--inventory", type=Path, default=None, help="write table inventory JSON (new file)")
    p.add_argument("--baseline", type=Path, default=None, help="baseline inventory JSON to diff against")
    p.add_argument("--out", type=Path, default=None, help="write markdown report to this NEW file")
    p.add_argument("--force", action="store_true", help="allow overwriting an existing report file")
    p.add_argument("--json", action="store_true", help="print machine-readable JSON summary")
    args = p.parse_args(argv)

    if not args.xdf.is_file():
        print(f"error: not a file: {args.xdf}", file=sys.stderr)
        return 2
    if args.bin is not None and not args.bin.is_file():
        print(f"error: not a file: {args.bin}", file=sys.stderr)
        return 2

    try:
        xdf = parse_xdf(args.xdf)
    except XdfError as e:
        msg = f"REFUSED: {args.xdf.name}: {e}"
        if args.json:
            print(json.dumps({"verdict": "refused", "reason": str(e)}))
        print(msg, file=sys.stderr)
        return 2

    rev = review(xdf, args.bin)

    idiff = None
    if args.baseline is not None:
        try:
            base = json.loads(args.baseline.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as e:
            print(f"error: cannot read baseline: {e}", file=sys.stderr)
            return 2
        idiff = diff_inventory(base, inventory(xdf))

    if args.inventory is not None:
        if args.inventory.exists() and not args.force:
            print(f"error: inventory already exists: {args.inventory} (use --force)", file=sys.stderr)
            return 2
        args.inventory.parent.mkdir(parents=True, exist_ok=True)
        args.inventory.write_text(json.dumps(inventory(xdf), indent=2) + "\n", encoding="utf-8")

    report = render_report(xdf, rev, idiff, args.bin)
    if args.out is not None:
        if args.out.exists() and not args.force:
            print(f"error: report already exists: {args.out} (use --force)", file=sys.stderr)
            return 2
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(report, encoding="utf-8")

    if args.json:
        print(json.dumps({
            "verdict": rev["verdict"],
            "table_count": rev["table_count"],
            "issues": rev["issues"],
            "inventory_diff": idiff,
        }, indent=2))
    else:
        if args.out is None:
            print(report)
        else:
            print(f"report written: {args.out} (verdict: {rev['verdict']})")
            for i in rev["issues"]:
                print(f"  {i['level'].upper()}: {i['where']}: {i['msg']}")

    return {"pass": 0, "pass-with-warnings": 3, "fail": 1}[rev["verdict"]]


if __name__ == "__main__":
    from pathlib import Path as _gpd
    import sys as _gps
    _gd = _gpd(__file__).resolve().parent
    _gps.path[:0] = [str(_gd), str(_gd.parent)]
    sys.exit(main())
