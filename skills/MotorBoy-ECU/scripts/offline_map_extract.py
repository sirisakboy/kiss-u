#!/usr/bin/env python3
"""
ecu-map-extract — extract calibration tables from a VERIFIED XDF + binary.

Precondition: the definition must parse and pass review (no `fail` verdicts;
see offline_xdf_review.py). Heuristic/candidate regions are NOT accepted here.

Exports per table (long-format CSV + JSON sidecar) with full provenance:
address, dimensions, scale, unit, source hashes, tool stamp.

Usage:
  python3 offline_map_extract.py --xdf DEF.xdf --bin ROM.bin --out DIR
                        [--table SUBSTR] [--rom-id ID] [--force]

Exit codes: 0 = all extracted, 1 = precondition/extract failure, 2 = refused.
"""

from __future__ import annotations

import argparse
import csv
import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from offline_xdf_review import (  # noqa: E402
    XdfError,
    parse_linear,
    parse_xdf,
    review,
)

TOOL = "offline_map_extract.py"
VERSION = "1.0.0"

CSV_COLUMNS = [
    "table_name", "rom_id", "address", "rows", "cols", "cell_type", "byte_order",
    "row_index", "col_index", "axis_y", "axis_x",
    "raw_value", "scaled_value", "scale", "offset", "unit", "equation",
    "source_file", "source_sha256", "definition_file", "definition_sha256",
    "tool", "tool_version", "extracted_utc",
]


def _safe_name(title: str) -> str:
    name = re.sub(r"[^\w\-]+", "_", title, flags=re.UNICODE).strip("_")
    return name[:80] or "table"


def _cell_type(bits: int, signed: int) -> str:
    base = {8: "i8" if signed else "u8",
            16: "i16" if signed else "u16",
            32: "i32" if signed else "u32"}.get(bits, f"raw{bits}")
    return base


def _read_cells(data: bytes, addr: int, rows: int, cols: int,
                bits: int, byte_order: str, signed: bool) -> list[list[int]]:
    step = bits // 8
    little = byte_order == "le"
    out: list[list[int]] = []
    pos = addr
    for _ in range(rows):
        row: list[int] = []
        for _ in range(cols):
            chunk = data[pos: pos + step]
            if len(chunk) < step:
                raise ValueError(f"read overruns binary at 0x{pos:X}")
            val = int.from_bytes(chunk, byteorder="little" if little else "big",
                                 signed=signed)
            row.append(val)
            pos += step
        out.append(row)
    return out


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description="Extract tables from a verified XDF (read-only inputs)")
    p.add_argument("--xdf", type=Path, required=True, help="verified XDF definition (XML)")
    p.add_argument("--bin", type=Path, required=True, help="ROM binary (read-only)")
    p.add_argument("--out", type=Path, required=True, help="output directory for NEW files")
    p.add_argument("--table", default=None, help="only tables whose title contains this substring")
    p.add_argument("--rom-id", default="unknown", help="ROM ID to stamp (else 'unknown')")
    p.add_argument("--force", action="store_true", help="allow overwriting existing outputs")
    args = p.parse_args(argv)

    for path in (args.xdf, args.bin):
        if not path.is_file():
            print(f"error: not a file: {path}", file=sys.stderr)
            return 2

    # --- Precondition 1: definition must parse ----------------------------
    try:
        xdf = parse_xdf(args.xdf)
    except XdfError as e:
        print(f"REFUSED: definition not usable: {e}", file=sys.stderr)
        print("  → run offline_xdf_review.py first; export binary definitions via TunerPro RT.",
              file=sys.stderr)
        return 2

    # --- Precondition 2: definition must review without fail --------------
    rev = review(xdf, args.bin)
    if rev["verdict"] == "fail":
        print("REFUSED: definition review FAILED — fix/export the definition first:",
              file=sys.stderr)
        for i in rev["issues"]:
            if i["level"] == "fail":
                print(f"  FAIL {i['where']}: {i['msg']}", file=sys.stderr)
        return 1

    rom = args.bin.read_bytes()
    import hashlib
    rom_sha = hashlib.sha256(rom).hexdigest()

    selected = [
        t for t in xdf.tables
        if args.table is None or args.table.lower() in t.title.lower()
    ]
    if not selected:
        print(f"error: no tables match --table {args.table!r}", file=sys.stderr)
        return 1

    args.out.mkdir(parents=True, exist_ok=True)
    now = datetime.now(timezone.utc).isoformat(timespec="seconds")
    per_table: list[dict] = []
    failed = 0

    for t in selected:
        entry: dict = {"title": t.title, "address": hex(t.address), "rows": t.rows,
                       "cols": t.cols, "equation": t.equation, "unit": t.unit}
        if t.address < 0 or t.rows <= 0 or t.cols <= 0:
            entry["status"] = "skipped-unverified"
            entry["reason"] = "missing address/dimensions"
            per_table.append(entry)
            failed += 1
            continue
        if t.address + t.byte_length > len(rom):
            entry["status"] = "failed"
            entry["reason"] = (f"0x{t.address:X}+{t.byte_length}B overruns binary "
                               f"({len(rom)} bytes)")
            per_table.append(entry)
            failed += 1
            continue

        linear = parse_linear(t.equation)
        if t.equation and linear is None:
            entry["warning"] = (f"non-linear equation {t.equation!r} — scaled_value "
                                "left empty (raw only)")
        k, b = linear if linear else (None, None)

        try:
            cells = _read_cells(rom, t.address, t.rows, t.cols, t.elem_bits,
                                t.byte_order, bool(t.signed))
        except ValueError as e:
            entry["status"] = "failed"
            entry["reason"] = str(e)
            per_table.append(entry)
            failed += 1
            continue

        csv_path = args.out / f"{_safe_name(t.title)}.csv"
        if csv_path.exists() and not args.force:
            print(f"error: exists: {csv_path} (use --force)", file=sys.stderr)
            return 2

        cell_type = _cell_type(t.elem_bits, t.signed)
        with csv_path.open("w", encoding="utf-8", newline="") as f:
            w = csv.DictWriter(f, fieldnames=CSV_COLUMNS)
            w.writeheader()
            for r, row in enumerate(cells):
                axis_y = (t.labels_y[r] if r < len(t.labels_y) else str(r))
                for c, raw in enumerate(row):
                    axis_x = (t.labels_x[c] if c < len(t.labels_x) else str(c))
                    scaled = "" if k is None else repr(round(k * raw + b, 6))
                    w.writerow({
                        "table_name": t.title,
                        "rom_id": args.rom_id,
                        "address": hex(t.address),
                        "rows": t.rows,
                        "cols": t.cols,
                        "cell_type": cell_type,
                        "byte_order": t.byte_order,
                        "row_index": r,
                        "col_index": c,
                        "axis_y": axis_y,
                        "axis_x": axis_x,
                        "raw_value": raw,
                        "scaled_value": scaled,
                        "scale": "" if k is None else repr(k),
                        "offset": "" if b is None else repr(b),
                        "unit": t.unit,
                        "equation": t.equation,
                        "source_file": str(args.bin.resolve()),
                        "source_sha256": rom_sha,
                        "definition_file": xdf.path,
                        "definition_sha256": xdf.sha256,
                        "tool": TOOL,
                        "tool_version": VERSION,
                        "extracted_utc": now,
                    })

        entry["status"] = "extracted"
        entry["csv"] = str(csv_path)
        entry["cell_type"] = cell_type
        entry["scale"] = k
        entry["offset"] = b
        entry["axis_source"] = "labels" if t.labels_x and t.labels_y else "index"
        per_table.append(entry)

    sidecar = {
        "tool": TOOL,
        "tool_version": VERSION,
        "generated_utc": now,
        "rom_id": args.rom_id,
        "definition": {"path": xdf.path, "sha256": xdf.sha256, "version": xdf.version},
        "source": {"path": str(args.bin.resolve()), "sha256": rom_sha, "size": len(rom)},
        "review_verdict": rev["verdict"],
        "review_warnings": [i["msg"] for i in rev["issues"]],
        "tables": per_table,
        "status": "complete" if failed == 0 else f"{failed} table(s) not extracted",
    }
    side_path = args.out / "extract-manifest.json"
    if side_path.exists() and not args.force:
        print(f"error: exists: {side_path} (use --force)", file=sys.stderr)
        return 2
    side_path.write_text(json.dumps(sidecar, indent=2, ensure_ascii=False) + "\n",
                         encoding="utf-8")

    ok = sum(1 for e in per_table if e.get("status") == "extracted")
    print(f"extracted {ok}/{len(per_table)} table(s) → {args.out}")
    for e in per_table:
        mark = "✓" if e.get("status") == "extracted" else "✗"
        extra = e.get("reason") or e.get("warning") or ""
        print(f"  {mark} {e['title']} [{e.get('status')}] {extra}")
    print(f"manifest: {side_path}")
    return 0 if failed == 0 else 1




if __name__ == "__main__":
    from pathlib import Path as _gpd
    import sys as _gps
    _gd = _gpd(__file__).resolve().parent
    _gps.path[:0] = [str(_gd), str(_gd.parent)]
    from mb_gate import require_pin  # MotorBoy Studio personal-use gate
    require_pin()
    sys.exit(main())
