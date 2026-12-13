#!/usr/bin/env python3
"""
ecu-diff-review — read-only before/after comparison of files or CSV tables.

Both inputs are opened read-only and never modified. The report is always a
NEW file (or stdout) — it is refused if it would land on either input.

Usage:
  python3 offline_diff.py OLD NEW [--out REPORT.md] [--force] [--csv]

Exit codes: 0 = comparison done, 1 = error/refusal.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import sys
from datetime import datetime, timezone
from pathlib import Path

TOOL = "offline_diff.py"
VERSION = "1.0.0"
CHUNK = 1 << 20
MAX_RANGES = 64
MAX_CELL_DIFFS = 200
DUMP_BYTES = 32


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        while True:
            chunk = f.read(CHUNK)
            if not chunk:
                break
            h.update(chunk)
    return h.hexdigest()


def md5_file(path: Path) -> str:
    h = hashlib.md5()
    with path.open("rb") as f:
        while True:
            chunk = f.read(CHUNK)
            if not chunk:
                break
            h.update(chunk)
    return h.hexdigest()


def _hexdump(data: bytes) -> str:
    return data[:DUMP_BYTES].hex(" ")


def byte_diff(old: bytes, new: bytes) -> dict:
    if old == new:
        return {"identical": True, "differing_bytes": 0, "ranges": []}

    n = min(len(old), len(new))
    pre = 0
    while pre < n and old[pre] == new[pre]:
        pre += 1
    suf = 0
    while suf < n - pre and old[len(old) - 1 - suf] == new[len(new) - 1 - suf]:
        suf += 1

    old_mid = old[pre: len(old) - suf]
    new_mid = new[pre: len(new) - suf]

    differing = 0
    ranges: list[dict] = []
    overlap = min(len(old_mid), len(new_mid))
    start: int | None = None
    for k in range(overlap):
        if old_mid[k] != new_mid[k]:
            differing += 1
            if start is None:
                start = k
        elif start is not None:
            ranges.append({"offset": hex(pre + start), "length": k - start})
            start = None
    if start is not None:
        ranges.append({"offset": hex(pre + start), "length": overlap - start})

    first_dump = None
    if ranges:
        first_off = int(ranges[0]["offset"], 16)
        first_dump = {
            "offset": ranges[0]["offset"],
            "old": _hexdump(old[first_off: first_off + DUMP_BYTES]),
            "new": _hexdump(new[first_off: first_off + DUMP_BYTES]),
        }

    return {
        "identical": False,
        "common_prefix": pre,
        "common_suffix": suf,
        "differing_bytes": differing,
        "ranges_total": len(ranges),
        "ranges": ranges[:MAX_RANGES],
        "ranges_truncated": len(ranges) > MAX_RANGES,
        "old_tail_only": len(old) - len(new) if len(old) > len(new) else 0,
        "new_tail_only": len(new) - len(old) if len(new) > len(old) else 0,
        "first_diff": first_dump,
    }


def _read_csv(path: Path) -> list[list[str]]:
    with path.open("r", encoding="utf-8", newline="") as f:
        return [row for row in csv.reader(f)]


def csv_diff(old_path: Path, new_path: Path) -> dict:
    old_rows = _read_csv(old_path)
    new_rows = _read_csv(new_path)
    old_shape = (len(old_rows), max((len(r) for r in old_rows), default=0))
    new_shape = (len(new_rows), max((len(r) for r in new_rows), default=0))

    cell_diffs: list[dict] = []
    changed = 0
    rows = min(old_shape[0], new_shape[0])
    cols = min(old_shape[1], new_shape[1])
    for r in range(rows):
        old_row = old_rows[r] + [""] * (cols - len(old_rows[r]))
        new_row = new_rows[r] + [""] * (cols - len(new_rows[r]))
        for c in range(cols):
            if old_row[c] != new_row[c]:
                changed += 1
                if len(cell_diffs) < MAX_CELL_DIFFS:
                    cell_diffs.append(
                        {"row": r, "col": c, "old": old_row[c], "new": new_row[c]}
                    )

    return {
        "identical": old_rows == new_rows,
        "old_shape": {"rows": old_shape[0], "cols": old_shape[1]},
        "new_shape": {"rows": new_shape[0], "cols": new_shape[1]},
        "shape_changed": old_shape != new_shape,
        "changed_cells": changed,
        "cell_diffs": cell_diffs,
        "cell_diffs_truncated": changed > MAX_CELL_DIFFS,
        "added_rows": max(0, new_shape[0] - old_shape[0]),
        "removed_rows": max(0, old_shape[0] - new_shape[0]),
    }


def provenance(path: Path) -> dict:
    return {
        "path": str(path.resolve()),
        "size": path.stat().st_size,
        "md5": md5_file(path),
        "sha256": sha256_file(path),
    }


def render_markdown(old: dict, new: dict, mode: str, result: dict) -> str:
    now = datetime.now(timezone.utc).isoformat(timespec="seconds")
    lines = [
        "# ECU Diff Review Report",
        "",
        f"- tool: `{TOOL}` v{VERSION}",
        f"- generated_utc: {now}",
        f"- mode: {'CSV table diff' if mode == 'csv' else 'byte diff'}",
        f"- input A: `{old['path']}` size={old['size']} md5={old['md5']} sha256={old['sha256']}",
        f"- input B: `{new['path']}` size={new['size']} md5={new['md5']} sha256={new['sha256']}",
        "",
        f"**Result: {'IDENTICAL' if result['identical'] else 'DIFFERS'}**",
        "",
    ]
    if mode != "csv":
        if result["identical"]:
            lines += ["Both inputs are byte-identical.", ""]
        else:
            lines += [
                f"- common prefix: {result['common_prefix']} bytes",
                f"- common suffix: {result['common_suffix']} bytes",
                f"- differing bytes: {result['differing_bytes']}",
                f"- changed ranges: {result['ranges_total']}"
                + (" (list truncated)" if result.get("ranges_truncated") else ""),
            ]
            if result.get("old_tail_only"):
                lines.append(f"- bytes only in A (removed tail): {result['old_tail_only']}")
            if result.get("new_tail_only"):
                lines.append(f"- bytes only in B (added tail): {result['new_tail_only']}")
            lines.append("")
            lines.append("## Changed ranges (offset, length)")
            lines.append("")
            lines.append("| # | offset | length |")
            lines.append("|---|--------|--------|")
            for i, rg in enumerate(result["ranges"], 1):
                lines.append(f"| {i} | `{rg['offset']}` | {rg['length']} |")
            if result.get("first_diff"):
                fd = result["first_diff"]
                lines += [
                    "",
                    f"First difference at `{fd['offset']}`:",
                    "",
                    "```",
                    f"A: {fd['old']}",
                    f"B: {fd['new']}",
                    "```",
                    "",
                ]
    else:
        if result["identical"]:
            lines += ["Both CSV tables are identical.", ""]
        else:
            lines += [
                f"- shape A: {result['old_shape']['rows']} × {result['old_shape']['cols']}",
                f"- shape B: {result['new_shape']['rows']} × {result['new_shape']['cols']}",
                f"- shape changed: {result['shape_changed']}",
                f"- changed cells: {result['changed_cells']}",
                f"- rows added: {result['added_rows']} · rows removed: {result['removed_rows']}",
                "",
                "## Cell changes (old → new)",
                "",
                "| row | col | old | new |",
                "|-----|-----|-----|-----|",
            ]
            for cd in result["cell_diffs"]:
                lines.append(f"| {cd['row']} | {cd['col']} | {cd['old']} | {cd['new']} |")
            if result.get("cell_diffs_truncated"):
                lines.append("")
                lines.append(f"_List truncated at {MAX_CELL_DIFFS} of {result['changed_cells']} changed cells._")
            lines.append("")
    lines.append("---")
    lines.append("Inputs were read-only; this report is a new file.")
    lines.append("")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description="Read-only before/after diff (bytes or CSV tables)")
    p.add_argument("old", help="original file (read-only)")
    p.add_argument("new", help="comparison file (read-only)")
    p.add_argument("--out", help="write the report to this NEW file instead of stdout")
    p.add_argument("--force", action="store_true", help="allow overwriting an existing report file")
    p.add_argument("--csv", action="store_true", help="treat both inputs as CSV tables")
    args = p.parse_args(argv)

    old_path, new_path = Path(args.old), Path(args.new)
    for path in (old_path, new_path):
        if not path.is_file():
            print(f"error: not a readable file: {path}", file=sys.stderr)
            return 1

    mode = "csv" if args.csv else "byte"

    if args.out:
        out_path = Path(args.out)
        resolved_out = out_path.resolve()
        for path in (old_path, new_path):
            if resolved_out == path.resolve():
                print(
                    f"error: refusing to write report over an input file: {path}",
                    file=sys.stderr,
                )
                return 1
        if out_path.exists() and not args.force:
            print(
                f"error: report already exists: {out_path} (use --force to overwrite a report, never an input)",
                file=sys.stderr,
            )
            return 1

    try:
        old_meta, new_meta = provenance(old_path), provenance(new_path)
        if mode == "csv":
            result = csv_diff(old_path, new_path)
        else:
            result = byte_diff(old_path.read_bytes(), new_path.read_bytes())
    except OSError as e:
        print(f"error: {e}", file=sys.stderr)
        return 1

    report = render_markdown(old_meta, new_meta, mode, result)

    if args.out:
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(report, encoding="utf-8")
        status = "identical" if result["identical"] else "differs"
        print(f"report written: {out_path} (result: {status})")
    else:
        print(report)

    return 0


if __name__ == "__main__":
    from pathlib import Path as _gpd
    import sys as _gps
    _gd = _gpd(__file__).resolve().parent
    _gps.path[:0] = [str(_gd), str(_gd.parent)]
    from mb_gate import require_pin  # MotorBoy Studio personal-use gate
    require_pin()
    sys.exit(main())
