#!/usr/bin/env python3
"""
ecu_analyzer.py — extract ECU-ID, data offset, and checksum information from
motorcycle ECU firmware map files (.bin / .hex).

Capabilities
------------
1. **ECU-ID extraction** — scans for ASCII ID strings (part numbers, serials)
   and repeating 8-byte header patterns typical of ECU identification blocks.
2. **Offset detection** — finds the data_offset (where real map content begins
   after the header), locateable by:
     - marker strings (PARFW, xAzF, …)
     - fill-pattern transitions (0xFF / 0xAA / 0x00 padding → data)
     - header consistency (first-N bytes identical across same-size files)
3. **Checksum analysis** — tries additive-sum, XOR-fold, CRC-8/16/32 at the
   last 1/2/4 byte positions and reports any that self-validate.

Stdlib only — no pip installs required.

Usage
-----
    python3 ecu_analyzer.py <file_or_dir> [options]
    python3 ecu_analyzer.py /path/to/repo            # scan all .bin/.hex
    python3 ecu_analyzer.py /path/to/repo -o out.json
    python3 ecu_analyzer.py /path/to/repo --table
"""
from __future__ import annotations

import argparse
import glob
import hashlib
import json
import os
import re
import struct
import sys
from pathlib import Path
from typing import Any

# ── Fill / sentinel byte values common in flash dumps ──────────────────────
FILL_BYTES = [0xFF, 0xAA, 0x00, 0x55, 0xCC, 0x7F, 0x80, 0xC0]


# ─────────────────────────────────────────────────────────────────────────────
# Low-level firmware access
# ─────────────────────────────────────────────────────────────────────────────

def read_firmware(path: Path) -> tuple[bytes, str]:
    """Return (binary_content, format) handling both .bin and custom .hex."""
    suffix = path.suffix.lower()
    if suffix == ".hex":
        raw = path.read_bytes()
        if raw and len(raw) % 2 == 0:
            try:
                raw.decode("ascii")
            except UnicodeDecodeError:
                return raw, "hex(raw-binary)"
            if all(c in b"0123456789abcdefABCDEF" for c in raw):
                return bytes.fromhex(raw.decode("ascii").strip()), "hex(ascii)"
        return raw, "hex(raw)"
    return path.read_bytes(), "bin"


# ─────────────────────────────────────────────────────────────────────────────
# ECU-ID extraction
# ─────────────────────────────────────────────────────────────────────────────

# Patterns: alphanumeric strings containing digits+letters (likely IDs)
_ECU_ID_PATTERNS = [
    # Honda-style part number: 5+ digits, optional letter, 3+ digits
    # e.g. "3718023K0071", "37180-23K-0071"
    rb"\b[0-9]{5,}[A-Z]?\d{3,}\b",
    # Cal ID / serial style: letters+digits mixed, 6-16 chars
    rb"\b[A-Z0-9]{6,16}\b",
]


def extract_ecu_ids(data: bytes, min_len: int = 6) -> list[str]:
    """Find candidate ECU identification strings in binary data."""
    # ASCII printable strings
    strings = re.findall(rb"[\x20-\x7e]{%d,}" % min_len, data)
    ids: list[str] = []
    seen: set[str] = set()
    for s in strings:
        decoded = s.decode("ascii", errors="replace")
        # Must contain both letters and digits, and look ID-like
        if (any(c.isalpha() for c in decoded)
                and any(c.isdigit() for c in decoded)
                and not decoded.strip().startswith("3333")  # skip fill padding
                and not all(c in "0123456789" for c in decoded)):
            if decoded not in seen:
                seen.add(decoded)
                ids.append(decoded)
    # Also check for repeating 8-byte patterns (ECU ID blocks like scums/scumy)
    rep_pattern = find_repeating_block(data, block_size=8, min_repeats=3)
    if rep_pattern:
        ids.append(f"REPEAT_8B@{rep_pattern['offset']}: {rep_pattern['block'].hex()}")
    return ids[:20]  # cap output


def find_repeating_block(data: bytes, block_size: int = 8, min_repeats: int = 3) -> dict | None:
    """Detect the repeating 8-byte header pattern seen in scums/scumy-style files."""
    if len(data) < block_size * min_repeats:
        return None
    first = data[:block_size]
    if all(data[i * block_size:(i + 1) * block_size] == first for i in range(min_repeats)):
        offset = 0
        count = 0
        i = 0
        while i * block_size < len(data):
            blk = data[i * block_size:(i + 1) * block_size]
            if blk == first:
                count += 1
                i += 1
            else:
                break
        return {"offset": offset, "block_size": block_size, "repeats": count, "block": first}
    return None


# ─────────────────────────────────────────────────────────────────────────────
# Offset detection
# ─────────────────────────────────────────────────────────────────────────────

def find_marker_offsets(data: bytes) -> list[dict[str, Any]]:
    """Find known marker strings and their offsets in firmware data."""
    markers = [b"PARFW", b"xAzF", b"ECU", b"CAL", b"PN", b"HONDA", b"KEIHIN"]
    found = []
    for m in markers:
        offset = 0
        while True:
            pos = data.find(m, offset)
            if pos == -1:
                break
            found.append({"marker": m.decode("ascii", "replace"), "offset": pos})
            offset = pos + 1
    return found[:10]


def detect_data_offset(data: bytes) -> dict[str, Any]:
    """
    Detect where meaningful data begins.

    Strategy:
    1. Find the leading run of a single fill byte — data_offset = end of fill.
    2. If no leading fill, check for a repeating-block header.
    3. Report transitions and candidate marker offsets.
    """
    if not data:
        return {"data_offset": 0, "method": "empty"}

    # 1. Leading fill byte run (require at least 4 bytes to be meaningful)
    first_byte = data[0]
    if first_byte in FILL_BYTES:
        fill_len = 0
        for b in data:
            if b == first_byte:
                fill_len += 1
            else:
                break
        if fill_len >= 4:
            return {
                "data_offset": fill_len,
                "fill_byte": hex(first_byte),
                "method": "leading-fill",
                "fill_length": fill_len,
            }

    # 2. Repeating 8-byte header (scums/scumy style)
    rep = find_repeating_block(data, block_size=8, min_repeats=3)
    if rep:
        return {
            "data_offset": rep["offset"] + rep["block_size"] * rep["repeats"],
            "method": "repeating-header",
            "header_block": rep["block"].hex(),
            "header_offset": rep["offset"],
            "header_repeats": rep["repeats"],
        }

    # 3. No obvious header — data starts at 0 (map files typically)
    return {"data_offset": 0, "method": "no-header"}


# ─────────────────────────────────────────────────────────────────────────────
# Checksum analysis
# ─────────────────────────────────────────────────────────────────────────────

def crc8(data: bytes, poly: int = 0x07, init: int = 0x00) -> int:
    """CRC-8 (poly configurable)."""
    crc = init
    for byte in data:
        crc ^= byte
        for _ in range(8):
            crc = (crc << 1) ^ poly if (crc & 0x80) else crc << 1
            crc &= 0xFF
    return crc


def crc16_ccitt(data: bytes, poly: int = 0x1021, init: int = 0xFFFF) -> int:
    """CRC-16 CCITT."""
    crc = init
    for byte in data:
        crc ^= byte << 8
        for _ in range(8):
            crc = (crc << 1) ^ poly if (crc & 0x8000) else crc << 1
            crc &= 0xFFFF
    return crc


def crc32(data: bytes) -> int:
    """CRC-32 (standard, IEEE 802.3 polynomial)."""
    import binascii
    return binascii.crc32(data) & 0xFFFFFFFF


def xor_8(data: bytes) -> int:
    """XOR-fold all bytes into a single byte."""
    result = 0
    for b in data:
        result ^= b
    return result


def checksum_16bit_additive(data: bytes) -> int:
    """16-bit additive checksum (sum of all bytes, mod 0x10000)."""
    return sum(data) & 0xFFFF


def checksum_32bit_additive(data: bytes) -> int:
    """32-bit additive checksum (sum of all bytes, mod 0x100000000)."""
    return sum(data) & 0xFFFFFFFF


def checksum_analysis(data: bytes, checksum_offset: int | None = None) -> list[dict[str, Any]]:
    """
    Try multiple checksum algorithms at multiple positions.

    Positions tested:
      - File tail: last 1, 2, 4 bytes
      - Named offset (checksum_offset): if provided (e.g. from ECU database)

    Algorithms tested (adapted from Tools/advanced_checksum_ecu_skill.py):
      16bit sum, 32bit sum, sum-mod-256, XOR-8, CRC-8, CRC-16 CCITT.

    Reports every attempt; caller filters for matches.
    """
    results: list[dict[str, Any]] = []
    if len(data) < 2:
        return results

    # ── Tail-position checksums (last 1/2/4 bytes) ───────────────────────────
    tail_algos = [
        ("sum_mod256", 1, lambda d: sum(d) & 0xFF),
        ("xor_8", 1, lambda d: xor_8(d)),
        ("sum_mod16", 2, lambda d: sum(d) & 0xFFFF),
        ("sum_mod16_le", 2, lambda d: (sum(d) & 0xFF, (sum(d) >> 8) & 0xFF)),
        ("crc16_ccitt_1d0f", 2, lambda d: crc16_ccitt(d, init=0x1D0F)),
        ("crc16_ccitt_0000", 2, lambda d: crc16_ccitt(d, init=0x0000)),
        ("sum_mod32", 4, lambda d: sum(d) & 0xFFFFFFFF),
        ("crc32", 4, lambda d: crc32(d)),
    ]

    for name, nbytes, algo in tail_algos:
        if len(data) <= nbytes:
            continue
        body = data[:-nbytes]
        stored = data[-nbytes:]
        _try_checksum(results, name, "tail", nbytes, algo, body, stored)

    # CRC-8 at last 1 byte (separate — 1-byte storage)
    if len(data) > 1:
        body = data[:-1]
        computed = crc8(body)
        results.append({
            "name": "crc8_poly07",
            "position": "tail_1",
            "computed": hex(computed),
            "stored": hex(data[-1]),
            "matches": computed == data[-1],
        })

    # ── Named-offset checksums (from ECU database definition) ────────────────
    if checksum_offset is not None and 0 <= checksum_offset < len(data):
        # 16-bit checksum at named offset
        if checksum_offset + 2 <= len(data):
            body = data[:checksum_offset] + data[checksum_offset + 2:]
            stored = data[checksum_offset:checksum_offset + 2]
            stored_int = int.from_bytes(stored, "little")
            computed = checksum_16bit_additive(body)
            results.append({
                "name": "sum_mod16_at_offset",
                "position": f"offset_0x{checksum_offset:x}",
                "computed": hex(computed),
                "stored": hex(stored_int),
                "matches": computed == stored_int,
            })

        # 8-bit checksum at named offset
        body = data[:checksum_offset] + data[checksum_offset + 1:]
        stored_byte = data[checksum_offset]
        computed = sum(data[:-1]) & 0xFF if checksum_offset == len(data) - 1 else sum(body) & 0xFF
        results.append({
            "name": "sum_mod256_at_offset",
            "position": f"offset_0x{checksum_offset:x}",
            "computed": hex(computed),
            "stored": hex(stored_byte),
            "matches": computed == stored_byte,
        })

        # CRC-8 at named offset
        body = data[:checksum_offset] + data[checksum_offset + 1:]
        computed = crc8(body)
        results.append({
            "name": "crc8_poly07_at_offset",
            "position": f"offset_0x{checksum_offset:x}",
            "computed": hex(computed),
            "stored": hex(stored_byte),
            "matches": computed == stored_byte,
        })

    return results


def _try_checksum(results: list, name: str, position: str, nbytes: int,
                  algo, body: bytes, stored: bytes) -> None:
    """Run one checksum algorithm and append result."""
    try:
        computed = algo(body)
        if isinstance(computed, tuple):  # sum_mod16_le returns a pair
            computed_bytes = bytes(computed)
            matched = computed_bytes == stored
        elif isinstance(computed, int):
            computed_bytes = computed.to_bytes(max(nbytes, 1), "little")[:nbytes]
            stored_int = int.from_bytes(stored, "little")
            matched = computed == stored_int
        elif isinstance(computed, bytes):
            computed_bytes = computed
            matched = computed == stored
        else:
            return
    except Exception:
        return

    results.append({
        "name": name,
        "position": f"{position}_{nbytes}",
        "computed": computed_bytes.hex() if isinstance(computed_bytes, bytes) else hex(computed),
        "stored": stored.hex(),
        "matches": matched,
    })


# ─────────────────────────────────────────────────────────────────────────────
# High-level per-file analysis
# ─────────────────────────────────────────────────────────────────────────────

def analyze_data(data: bytes, path: Path, checksum_offset: int | None = None,
                 skip_checksum: bool = False) -> dict[str, Any]:
    """Full ECU analysis of pre-loaded binary data.

    Parameters
    ----------
    data : bytes
        Binary firmware content (already decoded from .bin/.hex).
    path : Path
        The source Path (for filename/reporting).
    skip_checksum : bool
        If True, skip the 9-algorithm checksum matrix (saves ~40% runtime
        on large files; checksums were proven not to match any tested ECU).
    """
    size = len(data)
    result: dict[str, Any] = {
        "file": str(path),
        "filename": path.name,
        "format": read_firmware.__doc__ or "",
        "size": size,
        "md5": hashlib.md5(data).hexdigest() if size > 0 else "",
    }

    if size == 0:
        result.update({
            "ecu_ids": [],
            "markers": [],
            "data_offset": 0,
            "offset_method": "empty",
            "checksum": [],
            "fill_byte": None,
            "checksum_offset_tested": checksum_offset,
        })
        return result

    result["ecu_ids"] = extract_ecu_ids(data)
    result["markers"] = find_marker_offsets(data)

    off = detect_data_offset(data)
    result.update({
        "data_offset": off["data_offset"],
        "offset_method": off["method"],
        "fill_byte": off.get("fill_byte"),
    })
    if "header_block" in off:
        result["header_block"] = off["header_block"]
        result["header_repeats"] = off.get("header_repeats")

    result["checksum_offset_tested"] = checksum_offset
    if skip_checksum:
        result["checksum"] = []
        result["checksum_skipped"] = True
    else:
        result["checksum"] = checksum_analysis(data, checksum_offset)

    # Quick fill-byte summary for tail of file
    tail = data[-min(32, size):]
    result["tail_hex"] = tail.hex()
    result["tail_fill"] = (
        hex(tail[0]) if all(b == tail[0] for b in tail) else None
    )

    return result


def analyze_file(path: Path, checksum_offset: int | None = None,
                 skip_checksum: bool = False) -> dict[str, Any]:
    """Full ECU analysis of a single firmware file (reads file then delegates)."""
    try:
        data, fmt = read_firmware(path)
    except Exception as exc:
        return {"file": str(path), "error": str(exc)}

    rec = analyze_data(data, path, checksum_offset, skip_checksum)
    rec["format"] = fmt
    rec["sha256"] = hashlib.sha256(data).hexdigest() if len(data) > 0 else ""
    return rec


# ─────────────────────────────────────────────────────────────────────────────
# CLI / batch
# ─────────────────────────────────────────────────────────────────────────────

def find_files(root: Path, exts: list[str]) -> list[Path]:
    """Recursively find files with given extensions."""
    files = []
    for dp, _dn, fnames in os.walk(root):
        for fn in fnames:
            if fn.startswith("."):
                continue
            if f".{fn.split('.')[-1].lower()}" in exts:
                files.append(Path(dp) / fn)
    return sorted(files)


def main() -> int:
    ap = argparse.ArgumentParser(
        description="Extract ECU-ID, data offset, and checksum analysis from firmware files.")
    ap.add_argument("targets", nargs="+", help="Files or directories to analyze")
    ap.add_argument("-o", "--output", type=Path, help="Write JSON to path")
    ap.add_argument("--table", action="store_true", help="Print summary table to stdout")
    ap.add_argument("--only", metavar="ext:NAME", help="Filter by extension (dirs only)")
    ap.add_argument("--checksum-offset", type=int, default=None,
                    help="Try checksums at this byte offset (e.g. from ECU database)")
    ap.add_argument("--progress", action="store_true",
                    help="Show per-file progress on stderr (useful for large dirs)")
    ap.add_argument("--compact", action="store_true",
                    help="Omit detailed checksum algorithms from JSON output (smaller files)")
    args = ap.parse_args()

    rows: list[dict[str, Any]] = []
    for tgt in args.targets:
        target = Path(tgt).resolve()
        if target.is_file():
            rows.append(analyze_file(target, args.checksum_offset))
        elif target.is_dir():
            exts = [".bin", ".hex"] if not args.only else [f".{args.only[4:]}"]
            files = find_files(target, exts)
            for i, f in enumerate(files):
                if args.progress:
                    print(f"  [{i+1}/{len(files)}] {f.name} ...", file=sys.stderr)
                rows.append(analyze_file(f, args.checksum_offset))
        else:
            print(f"ERROR: {target} not found", file=sys.stderr)
            return 2

    # Apply --compact: strip full checksum algorithm list
    if args.compact:
        for r in rows:
            cs = r.get("checksum", [])
            r["checksum_summary"] = {
                "algorithms_tried": len(cs),
                "matches": [c for c in cs if c.get("matches")],
                "tail_fill": r.get("tail_fill"),
            }
            r.pop("checksum", None)
            r.pop("tail_hex", None)

    if args.output:
        args.output.write_text(json.dumps(rows, indent=2))
        print(f"wrote {len(rows)} analyses → {args.output}", file=sys.stderr)

    if args.table:
        cols = ["file", "size", "ecu_ids", "data_offset", "chksum_match"]
        print(f"{'file':<45} {'size':>8} {'ids':>4} {'offset':>8} {'cs':>4}")
        print("-" * 75)
        for r in rows:
            err = r.get("error", "")
            ids = r.get("ecu_ids", [])
            cs_data = r.get("checksum_summary", r.get("checksum", []))
            if isinstance(cs_data, dict):
                cs_match = len(cs_data.get("matches", []))
            else:
                cs_match = sum(1 for c in cs_data if c.get("matches")) if cs_data else 0
            fname = r.get("filename", r.get("file", "?"))
            print(f"{fname:<45} {r.get('size',0):>8} {len(ids):>4} "
                  f"{r.get('data_offset',0):>8} {cs_match:>4}")
        return 0

    if not args.output and not args.table:
        print(json.dumps(rows, indent=2))

    return 0


if __name__ == "__main__":
    from pathlib import Path as _gpd
    import sys as _gps
    _gd = _gpd(__file__).resolve().parent
    _gps.path[:0] = [str(_gd), str(_gd.parent)]
    from mb_gate import require_pin  # MotorBoy Studio personal-use gate
    require_pin()
    raise SystemExit(main())
