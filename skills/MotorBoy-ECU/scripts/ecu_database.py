#!/usr/bin/env python3
"""
ecu_database.py — CLI for the embedded ECU database.

Loads `references/ecu-definitions.json` (adapted from
Tools/ecu_xdf_database.py) and provides lookup by part number, model, or
size-based auto-detection.  Can also parse table data from a .bin/.hex file
using the embedded XDF-style table definitions.

Stdlib only.

Usage
-----
    python3 ecu_database.py list                     # list all ECU defs
    python3 ecu_database.py find --part 38770-K1M-T01
    python3 ecu_database.py find --model "CBR150R"
    python3 ecu_database.py find --size 65536        # auto-detect by flash size (KB→bytes)
    python3 ecu_database.py parse <bin_file> --part 38770-K1M-T01 --table "Fuel MAP"
    python3 ecu_database.py parse <bin_file> --part 38770-K1M-T01 --table "Fuel MAP" --csv out.csv
"""
from __future__ import annotations

import argparse
import csv
import io
import json
import os
import sys
from pathlib import Path
from typing import Any

# Reuse .hex decoding from ecu_analyzer
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ecu_analyzer import read_firmware  # noqa: E402

_DB_PATH = Path(__file__).resolve().parent.parent / "references" / "ecu-definitions.json"


def load_db() -> list[dict[str, Any]]:
    """Load the ECU definitions database."""
    if not _DB_PATH.exists():
        print(f"ERROR: database not found at {_DB_PATH}", file=sys.stderr)
        sys.exit(2)
    return json.loads(_DB_PATH.read_text())


def find_by_part_number(db: list[dict], part: str) -> dict | None:
    """Exact part-number lookup."""
    for ecu in db:
        if ecu["part_number"].upper() == part.upper():
            return ecu
    # Fuzzy: strip dashes/spaces
    for ecu in db:
        clean_db = ecu["part_number"].upper().replace("-", "").replace(" ", "")
        clean_q = part.upper().replace("-", "").replace(" ", "")
        if clean_db == clean_q:
            return ecu
    return None


def find_by_model(db: list[dict], model: str) -> list[dict]:
    """Find all ECUs matching a model name (case-insensitive substring)."""
    ml = model.lower()
    return [ecu for ecu in db if ml in ecu["model"].lower()]


def find_by_size(db: list[dict], size_bytes: int) -> list[dict]:
    """
    Auto-detect ECU by flash size.

    *size_bytes* is converted to KB and compared against flash_size_kb.
    Falls back to binary_size comparison if flash_size_kb is absent.
    """
    matches: list[dict] = []
    size_kb = size_bytes / 1024
    for ecu in db:
        fs = ecu.get("flash_size_kb")
        if fs and abs(size_kb - fs) < 1:
            matches.append(ecu)
    return matches


def parse_table(bin_data: bytes, ecu: dict, table_name: str) -> dict | None:
    """
    Parse a table from binary data using embedded XDF-style definitions.

    Adapted from ECUXDFDatabase.parse_table() in ecu_xdf_database.py.
    """
    table_def = None
    for table in ecu.get("tables", []):
        if table["name"].lower() == table_name.lower():
            table_def = table
            break
    if not table_def:
        return None

    abs_addr = int(table_def["absolute_address"], 16) if isinstance(
        table_def.get("absolute_address"), str) else table_def.get("address", 0)
    if not isinstance(abs_addr, int):
        abs_addr = int(str(abs_addr), 16) if str(abs_addr).startswith("0x") else int(abs_addr)

    rows = table_def["rows"]
    cols = table_def["cols"]
    size = rows * cols

    if abs_addr + size > len(bin_data):
        return None

    raw = bin_data[abs_addr:abs_addr + size]
    factor = table_def.get("factor", 1)
    offset = table_def.get("offset", 0)

    values = []
    for i in range(rows):
        row = []
        for j in range(cols):
            raw_val = raw[i * cols + j]
            scaled = raw_val * factor + offset
            row.append(round(scaled, 2))
        values.append(row)

    axes = ecu.get("axes", {})
    axis_x = table_def.get("axis_x")
    axis_y = table_def.get("axis_y")

    return {
        "name": table_def["name"],
        "address": hex(abs_addr),
        "rows": rows,
        "cols": cols,
        "unit": table_def.get("unit", ""),
        "axis_x": axis_x,
        "axis_y": axis_y,
        "x_labels": axes.get(axis_x, {}).get("values", list(range(cols))),
        "y_labels": axes.get(axis_y, {}).get("values", list(range(rows))),
        "values": values,
        "description": table_def.get("description", ""),
    }


def table_to_csv(table: dict, output_path: str | None = None) -> str:
    """Format a parsed table as CSV."""
    buf = io.StringIO()
    writer = csv.writer(buf)

    y_label = table.get("axis_y", "Y\\X")
    x_labels = table["x_labels"]
    writer.writerow([y_label] + [str(x) for x in x_labels])

    for i, row in enumerate(table["values"]):
        y_label_val = table["y_labels"][i] if i < len(table["y_labels"]) else i
        writer.writerow([y_label_val] + [f"{v:.2f}" for v in row])

    csv_content = buf.getvalue()
    if output_path:
        with open(output_path, "w") as f:
            f.write(csv_content)
        print(f"✅ Exported → {output_path}")
    return csv_content


def main() -> int:
    ap = argparse.ArgumentParser(description="ECU database lookup and table parsing.")
    sub = ap.add_subparsers(dest="command", required=True)

    # list
    sub.add_parser("list", help="List all ECU definitions")

    # find
    find_p = sub.add_parser("find", help="Find ECU by part number, model, or size")
    find_p.add_argument("--part", help="Part number (e.g. 38770-K1M-T01)")
    find_p.add_argument("--model", help="Model name (e.g. CBR150R)")
    find_p.add_argument("--size", type=int, help="Flash size in bytes")

    # parse
    parse_p = sub.add_parser("parse", help="Parse a map table from a firmware file")
    parse_p.add_argument("file", help="Path to .bin or .hex file")
    parse_p.add_argument("--part", required=True, help="ECU part number")
    parse_p.add_argument("--table", required=True, help="Table name (e.g. 'Fuel MAP')")
    parse_p.add_argument("--csv", dest="csv_path", help="Export table to CSV at this path")

    args = ap.parse_args()
    db = load_db()

    if args.command == "list":
        print(f"{'ID':>3} {'Model':<16} {'Part#':<16} {'MCU':<8} {'Size':>6} {'Vendor':<12} TBLs  Verified")
        print("-" * 85)
        for ecu in db:
            print(f"{ecu['id']:>3} {ecu['model']:<16} {ecu['part_number']:<16} "
                  f"{ecu['mcu']:<8} {ecu['flash_size_kb']:>5}KB {ecu['vendor']:<12} "
                  f"{len(ecu.get('tables',[])):>4}  {ecu.get('verified','N')}")
        return 0

    if args.command == "find":
        results: list[dict] = []
        if args.part:
            ecu = find_by_part_number(db, args.part)
            results = [ecu] if ecu else []
        elif args.model:
            results = find_by_model(db, args.model)
        elif args.size:
            results = find_by_size(db, args.size)

        if not results:
            print(f"❌ No ECU found", file=sys.stderr)
            return 1

        for ecu in results:
            print(f"\n✅ {ecu['model']} ({ecu['year_start']}-{ecu['year_end']})")
            print(f"   Part #:   {ecu['part_number']}")
            print(f"   MCU:      {ecu['mcu']}")
            print(f"   Flash:    {ecu['flash_size_kb']} KB")
            print(f"   Vendor:   {ecu['vendor']}")
            print(f"   Protocol: {ecu['protocol']}")
            print(f"   Chk off:  {ecu['checksum_offset']}")
            print(f"   Tables:   {', '.join(t['name'] for t in ecu.get('tables', []))}")
        return 0

    if args.command == "parse":
        ecu = find_by_part_number(db, args.part)
        if not ecu:
            print(f"❌ ECU not found: {args.part}", file=sys.stderr)
            return 1

        data, fmt = read_firmware(Path(args.file))
        table = parse_table(data, ecu, args.table)
        if not table:
            print(f"❌ Table '{args.table}' not found in ECU definition or file too small", file=sys.stderr)
            return 1

        print(f"\n📋 {table['name']} @ {table['address']} ({table['rows']}×{table['cols']})")
        print(f"   Unit: {table['unit']}")
        print(f"   Axes: X={table['axis_x']}  Y={table['axis_y']}")
        print(f"   Desc: {table['description']}")
        print()

        # Print mini visualization (first 8×8)
        for i in range(min(8, table['rows'])):
            row = table['values'][i][:8]
            print(f"   Row {i}: " + " ".join(f"{v:6.1f}" for v in row))

        if args.csv_path:
            table_to_csv(table, args.csv_path)
        return 0

    return 0


if __name__ == "__main__":
    from pathlib import Path as _gpd
    import sys as _gps
    _gd = _gpd(__file__).resolve().parent
    _gps.path[:0] = [str(_gd), str(_gd.parent)]
    from mb_gate import require_pin  # MotorBoy Studio personal-use gate
    require_pin()
    raise SystemExit(main())
