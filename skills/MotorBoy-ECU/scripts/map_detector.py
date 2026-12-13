#!/usr/bin/env python3
"""
map_detector.py — detect fuel/ignition/VE maps and table dimensions inside
motorcycle ECU firmware files (.bin or custom ASCII-hex .hex).

Adapted from Tools/ecu_map_detection.py with added .hex decoding support
and a CLI interface.  Stdlib only.

Usage
-----
    python3 map_detector.py <file_or_dir> [--output out.json] [--table]
    python3 map_detector.py ./edacg/a0303.bin
    python3 map_detector.py ./repo --only ext:hex --table
"""
from __future__ import annotations

import argparse
import csv
import io
import json
import os
import sys
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from typing import Any

# ── Reuse .hex decoding logic from ecu_analyzer ─────────────────────────────
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ecu_analyzer import read_firmware, FILL_BYTES  # noqa: E402

# ── Performance: cache max_workers based on CPU count ───────────────────────
_MAX_WORKERS = min(os.cpu_count() or 4, 8)


# ─────────────────────────────────────────────────────────────────────────────
# Map detection — optimized with early-exit range checks
# ─────────────────────────────────────────────────────────────────────────────

def find_fuel_maps(data: bytes) -> list[dict[str, Any]]:
    """
    Detect potential fuel maps.

    Technique: scan 256-byte windows; values must be in the
    fuel range 0x60–0xFF and the average cell-to-cell delta must be < 15
    (smooth transitions = real calibration data, not random fill).

    Optimization: early-exit on first out-of-range byte per chunk.
    """
    candidates: list[dict[str, Any]] = []
    if len(data) < 256:
        return candidates

    for offset in range(0, len(data) - 256 + 1, 16):
        chunk = data[offset:offset + 256]

        # Early exit: check range first via min/max (O(n) but C-level)
        if min(chunk) < 0x60:
            continue

        diffs = [abs(chunk[i] - chunk[i - 1]) for i in range(1, 256)]
        avg_diff = sum(diffs) / 256
        if avg_diff >= 15:
            continue

        score = 256 - sum(diffs) / 256
        candidates.append({
            "offset": offset,
            "offset_hex": hex(offset),
            "avg": sum(chunk) / 256,
            "score": round(score, 1),
            "smoothness": round(avg_diff, 2),
            "size": 256,
            "type": "fuel_map",
        })

    return sorted(candidates, key=lambda x: x["score"], reverse=True)[:20]


def find_ignition_maps(data: bytes) -> list[dict[str, Any]]:
    """
    Detect potential ignition timing maps.

    Technique: values in 0–60 degrees BTDC; very smooth (avg diff < 10).

    Optimization: early-exit on max > 60 check.
    """
    candidates: list[dict[str, Any]] = []
    if len(data) < 256:
        return candidates

    for offset in range(0, len(data) - 256 + 1, 16):
        chunk = data[offset:offset + 256]

        # Early exit: max check (C-level)
        if max(chunk) > 60:
            continue

        diffs = [abs(chunk[i] - chunk[i - 1]) for i in range(1, 256)]
        avg_diff = sum(diffs) / 256
        if avg_diff >= 10:
            continue

        score = 256 - sum(diffs) / 256
        candidates.append({
            "offset": offset,
            "offset_hex": hex(offset),
            "avg": sum(chunk) / 256,
            "score": round(score, 1),
            "smoothness": round(avg_diff, 2),
            "size": 256,
            "type": "ignition_map",
        })

    return sorted(candidates, key=lambda x: x["score"], reverse=True)[:20]


def find_ve_tables(data: bytes) -> list[dict[str, Any]]:
    """
    Detect potential VE (Volumetric Efficiency) tables.

    Technique: full 0–255 range utilisation (range > 150); moderate variation
    (avg diff 5–25).

    Optimization: compute min/max once, reuse for range check.
    """
    candidates: list[dict[str, Any]] = []
    if len(data) < 256:
        return candidates

    for offset in range(0, len(data) - 256 + 1, 16):
        chunk = data[offset:offset + 256]

        # Single-pass min/max + sum (avoids multiple scans)
        total = 0
        min_val = 256
        max_val = 0
        for v in chunk:
            total += v
            if v < min_val:
                min_val = v
            if v > max_val:
                max_val = v

        range_used = max_val - min_val
        if range_used < 150:
            continue

        diffs = [abs(chunk[i] - chunk[i - 1]) for i in range(1, 256)]
        avg_diff = sum(diffs) / 256

        if 5 < avg_diff < 25:
            score = 100 + (range_used / 2) - avg_diff
            candidates.append({
                "offset": offset,
                "offset_hex": hex(offset),
                "avg": total / 256,
                "score": round(score, 1),
                "smoothness": round(avg_diff, 2),
                "range": range_used,
                "size": 256,
                "type": "ve_table",
            })

    return sorted(candidates, key=lambda x: x["score"], reverse=True)[:20]


def detect_map_dimensions(data: bytes, offset: int) -> dict[str, Any] | None:
    """Try common map dimensions (8×8 … 16×16) and pick the smoothest."""
    chunk = data[offset:offset + 256]
    if len(chunk) < 64:
        return None
    vals = list(chunk)

    possible_sizes = [
        (8, 8), (12, 12), (16, 16), (8, 12), (12, 8), (16, 8), (8, 16),
    ]
    results: list[dict[str, Any]] = []

    for rows, cols in possible_sizes:
        size = rows * cols
        if size > len(vals):
            continue
        test_vals = vals[:size]

        # Row-wise smoothness
        row_diffs: list[float] = []
        for r in range(rows):
            row_vals = test_vals[r * cols:(r + 1) * cols]
            diffs = [abs(row_vals[i] - row_vals[i - 1]) for i in range(1, len(row_vals))]
            if diffs:
                row_diffs.append(sum(diffs) / len(diffs))

        # Column-wise smoothness
        col_diffs: list[float] = []
        for c in range(cols):
            col_vals = [test_vals[r * cols + c] for r in range(rows)]
            diffs = [abs(col_vals[i] - col_vals[i - 1]) for i in range(1, len(col_vals))]
            if diffs:
                col_diffs.append(sum(diffs) / len(diffs))

        avg_row = sum(row_diffs) / len(row_diffs) if row_diffs else 999
        avg_col = sum(col_diffs) / len(col_diffs) if col_diffs else 999

        results.append({
            "rows": rows,
            "cols": cols,
            "row_smoothness": round(avg_row, 2),
            "col_smoothness": round(avg_col, 2),
            "score": round(100 - (avg_row + avg_col), 1),
        })

    return max(results, key=lambda x: x["score"]) if results else None


def visualize_map(data: bytes, offset: int, rows: int = 16, cols: int = 16) -> str:
    """Text-grid visualisation of a map."""
    chunk = data[offset:offset + rows * cols]
    vals = list(chunk)
    lines = [f"Map at 0x{offset:x} ({rows}×{cols}):", "─" * (cols * 4 + 4)]
    for r in range(rows):
        row_vals = vals[r * cols:(r + 1) * cols]
        lines.append(f"{r:2d} | " + " ".join(f"{v:3d}" for v in row_vals))
    return "\n".join(lines)


def export_map_to_csv(data: bytes, offset: int, rows: int, cols: int,
                      x_labels: list = None, y_labels: list = None,
                      output_path: str | None = None) -> str:
    """Export a detected map to CSV format."""
    buf = io.StringIO()
    writer = csv.writer(buf)

    x_labels = x_labels or list(range(cols))
    y_labels = y_labels or list(range(rows))

    writer.writerow(["Y\\X"] + [str(x) for x in x_labels[:cols]])
    for r in range(rows):
        chunk = data[offset + r * cols: offset + (r + 1) * cols]
        vals = list(chunk)
        writer.writerow([y_labels[r] if r < len(y_labels) else r] +
                        [str(v) for v in vals])

    csv_content = buf.getvalue()
    if output_path:
        with open(output_path, "w") as f:
            f.write(csv_content)
        print(f"✅ Exported → {output_path}")
    return csv_content


# ─────────────────────────────────────────────────────────────────────────────
# Per-file analysis
# ─────────────────────────────────────────────────────────────────────────────

def analyze_file(path: Path) -> dict[str, Any]:
    """Run full map detection on a single firmware file."""
    try:
        data, fmt = read_firmware(path)
    except Exception as exc:
        return {"file": str(path), "error": str(exc)}

    result: dict[str, Any] = {
        "file": str(path),
        "filename": path.name,
        "format": fmt,
        "size": len(data),
    }

    if len(data) < 256:
        result.update({
            "fuel_maps": [],
            "ignition_maps": [],
            "ve_tables": [],
            "note": "file too small for 256-byte map detection",
        })
        return result

    result["fuel_maps"] = find_fuel_maps(data)
    result["ignition_maps"] = find_ignition_maps(data)
    result["ve_tables"] = find_ve_tables(data)

    # Best candidate overall
    all_maps = (
        [(m["offset"], m, "fuel") for m in result["fuel_maps"]] +
        [(m["offset"], m, "ignition") for m in result["ignition_maps"]] +
        [(m["offset"], m, "ve") for m in result["ve_tables"]]
    )
    if all_maps:
        best = max(all_maps, key=lambda x: x[1]["score"])
        dims = detect_map_dimensions(data, best[0])
        result["best_candidate"] = {
            "offset": best[0],
            "offset_hex": hex(best[0]),
            "type": best[2],
            "score": best[1]["score"],
            "dimensions": dims,
        }

    return result


# ─────────────────────────────────────────────────────────────────────────────
# CLI
# ─────────────────────────────────────────────────────────────────────────────

def find_writable_files(root: Path, only_ext: str | None) -> list[Path]:
    exts = [".bin", ".hex"] if not only_ext else [f".{only_ext}"]
    files: list[Path] = []
    for dp, dn, fns in os.walk(root):
        dn[:] = [d for d in dn if not d.startswith(".")]
        for fn in fns:
            if fn.startswith("."):
                continue
            if f".{fn.rsplit('.', 1)[-1].lower()}" in exts:
                files.append(Path(dp) / fn)
    return sorted(files)


def main() -> int:
    ap = argparse.ArgumentParser(
        description="Detect fuel/ignition/VE maps in ECU firmware (.bin or .hex).")
    ap.add_argument("target", help="File or directory to analyze")
    ap.add_argument("-o", "--output", type=Path, help="Write JSON to path")
    ap.add_argument("--table", action="store_true", help="Print summary table")
    ap.add_argument("--only", metavar="ext:NAME", help="Filter by extension (dir mode)")
    ap.add_argument("--top", type=int, default=5, help="Max candidates per type per file")
    ap.add_argument("-j", "--jobs", type=int, default=1,
                    help=f"Parallel file processing (default 1, max {_MAX_WORKERS})")
    args = ap.parse_args()

    target = Path(args.target).resolve()
    results: list[dict[str, Any]] = []

    if target.is_file():
        results = [analyze_file(target)]
    elif target.is_dir():
        files = find_writable_files(target, args.only[4:] if args.only else None)
        if args.jobs > 1 and len(files) > 1:
            # Parallel processing for large file sets
            workers = min(args.jobs, _MAX_WORKERS, len(files))
            with ThreadPoolExecutor(max_workers=workers) as pool:
                futures = {pool.submit(analyze_file, f): f for f in files}
                for fut in as_completed(futures):
                    results.append(fut.result())
        else:
            for f in files:
                results.append(analyze_file(f))
    else:
        print(f"ERROR: {target} not found", file=sys.stderr)
        return 2

    # Trim to --top candidates per type
    for r in results:
        for key in ("fuel_maps", "ignition_maps", "ve_tables"):
            if key in r and len(r[key]) > args.top:
                r[key] = r[key][:args.top]

    if args.output:
        args.output.write_text(json.dumps(results, indent=2))
        print(f"wrote {len(results)} analyses → {args.output}", file=sys.stderr)

    if args.table:
        print(f"{'file':<30} {'size':>8} {'fuel':>5} {'ign':>5} {'ve':>5} {'best':>8}")
        print("-" * 65)
        for r in results:
            err = r.get("error", "")
            if err:
                print(f"{r.get('filename','?'):<30} ERROR: {err}")
                continue
            fm = len(r.get("fuel_maps", []))
            im = len(r.get("ignition_maps", []))
            vt = len(r.get("ve_tables", []))
            best = r.get("best_candidate", {})
            bo = best.get("offset_hex", "—")
            print(f"{r.get('filename','?'):<30} {r.get('size',0):>8} "
                  f"{fm:>5} {im:>5} {vt:>5} {bo:>8}")
        return 0

    if not args.output and not args.table:
        print(json.dumps(results, indent=2))

    return 0


if __name__ == "__main__":
    from pathlib import Path as _gpd
    import sys as _gps
    _gd = _gpd(__file__).resolve().parent
    _gps.path[:0] = [str(_gd), str(_gd.parent)]
    from mb_gate import require_pin  # MotorBoy Studio personal-use gate
    require_pin()
    raise SystemExit(main())
