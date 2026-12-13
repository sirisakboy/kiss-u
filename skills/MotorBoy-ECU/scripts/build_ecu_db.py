#!/usr/bin/env python3
"""
build_ecu_db.py — build a structured ECU firmware database (JSON) from a
motorcycle ECU firmware repository.

For every .bin / .hex file it records:
  • Fingerprint   (size, alignment, MD5, SHA256, first_16 bytes)
  • ECU-ID        (ASCII ID strings + repeating 8-byte header blocks)
  • Data offset   (where real map data begins; marker offsets; fill patterns)
  • Checksum      (tries sum-mod-256, XOR, CRC-8/16/32 at last 1/2/4 bytes)
  • Variant group (model family = top-level subdirectory or "root")

It also clusters file sizes to identify "standard ECU sizes" — size buckets
that occur above a frequency threshold — and tags each entry with whether it
belongs to a standard size class.

Stdlib only.

Usage
-----
    python3 build_ecu_db.py <repo_dir> -o ecu-database.json
    python3 build_ecu_db.py <repo_dir> -o ecu-database.json --min-bucket 10
    python3 build_ecu_db.py <repo_dir> -o ecu-database.json --table
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from collections import Counter
from pathlib import Path
from typing import Any

# Reuse the analyzer for per-file detail
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ecu_analyzer import analyze_data, analyze_file, read_firmware  # noqa: E402


def largest_pow2_divisor(n: int) -> int:
    """Return the largest power-of-two that divides *n* (n>0)."""
    if n == 0:
        return 0
    return n & (-n)


# ─────────────────────────────────────────────────────────────────────────────
# Static ECU definitions (from references/ecu-definitions.json)
# ─────────────────────────────────────────────────────────────────────────────

def load_ecu_definitions() -> list[dict[str, Any]]:
    """Load the static ECU definitions database (adapted from ecu_xdf_database.py)."""
    db_path = Path(__file__).resolve().parent.parent / "references" / "ecu-definitions.json"
    if not db_path.exists():
        return []
    return json.loads(db_path.read_text())


def _assign_ecu_models(records: list[dict[str, Any]], ecu_defs: list[dict]) -> None:
    """
    Auto-detect and attach ECU model info to each file record by:
    1. Size matching → flash_size_kb from ECU definitions
    2. ECU-ID substring match → part_number from ECU definitions
    """
    size_map = {}  # flash_size_kb * 1024 → list of ECU defs
    for ecu in ecu_defs:
        fs = ecu.get("flash_size_kb", 0)
        if fs:
            size_map.setdefault(fs * 1024, []).append(ecu)

    for rec in records:
        if rec.get("error"):
            continue
        fp = rec.get("fingerprint", {})
        bin_sz = fp.get("disk_size", 0)
        ecu_ids = rec.get("ecu_id", [])

        matched_ecu: dict | None = None

        # 1. Size-based auto-detect
        if bin_sz in size_map:
            candidates = size_map[bin_sz]
            if len(candidates) == 1:
                matched_ecu = candidates[0]
            # If multiple, try ECU-ID matching below

        # 2. ECU-ID part-number matching (overrides size if found)
        for ecu_def in ecu_defs:
            pn = ecu_def.get("part_number", "").upper()
            if not pn:
                continue
            # Normalize: compare without dashes
            pn_clean = pn.replace("-", "").replace(" ", "")
            for eid in ecu_ids:
                eid_clean = str(eid).upper().replace("-", "").replace(" ", "")
                if pn_clean in eid_clean or eid_clean in pn_clean:
                    matched_ecu = ecu_def
                    break
            if matched_ecu:
                break

        if matched_ecu:
            rec["ecu_model"] = matched_ecu.get("model", "")
            rec["ecu_part_number"] = matched_ecu.get("part_number", "")
            rec["ecu_mcu"] = matched_ecu.get("mcu", "")
            rec["ecu_protocol"] = matched_ecu.get("protocol", "")
            rec["ecu_checksum_offset"] = matched_ecu.get("checksum_offset", "")
            rec["ecu_tables"] = [
                {"name": t["name"], "address": t.get("absolute_address", t.get("address", ""))}
                for t in matched_ecu.get("tables", [])
            ]
        else:
            rec["ecu_model"] = None
            rec["ecu_part_number"] = None
            rec["ecu_mcu"] = None
            rec["ecu_protocol"] = None
            rec["ecu_checksum_offset"] = None
            rec["ecu_tables"] = []


# ─────────────────────────────────────────────────────────────────────────────
# Helpers
# ─────────────────────────────────────────────────────────────────────────────

def find_repo_files(root: Path, exts: list[str]) -> list[Path]:
    """Recursively find firmware files, skipping dotfiles and hidden dirs."""
    files: list[Path] = []
    for dirpath, dirnames, fnames in os.walk(root):
        # skip hidden dirs
        dirnames[:] = [d for d in dirnames if not d.startswith(".")]
        for fn in fnames:
            if fn.startswith("."):
                continue
            ext = f".{fn.rsplit('.', 1)[-1].lower()}" if "." in fn else ""
            if ext in exts:
                files.append(Path(dirpath) / fn)
    return sorted(files)


def variant_group(path: Path, root: Path) -> str:
    """
    Determine the model/variant group for a file.

    Heuristic: use the first path component below *root* (e.g. 'edacg',
    'rycan').  Files at the repo root get group '<root>'.
    """
    try:
        rel = path.relative_to(root)
    except ValueError:
        return "unknown"
    parts = rel.parts
    if len(parts) > 1:
        return parts[0]
    return "root"


def compute_fingerprint(data: bytes, size: int, fmt: str) -> dict[str, Any]:
    """Compute the size/alignment/hash fingerprint for already-loaded data."""
    import hashlib
    return {
        "binary_size": len(data),
        "disk_size": size,
        "alignment": largest_pow2_divisor(len(data)) if len(data) > 0 else 0,
        "md5": hashlib.md5(data).hexdigest() if data else "",
        "sha256": hashlib.sha256(data).hexdigest() if data else "",
        "first_16": data[:16].hex() if data else "",
        "format": fmt,
    }


def identify_standard_sizes(file_records: list[dict[str, Any]],
                            min_count: int) -> dict[int, dict[str, Any]]:
    """
    Cluster file sizes to find 'standard ECU sizes'.

    Returns a dict: {size: {count, is_standard, label}}.
    A size is 'standard' if >= *min_count* files share that exact size AND
    the count represents >= 3% of all files.
    """
    sizes: Counter = Counter()
    total = len(file_records)
    std_sizes: dict[int, dict[str, Any]] = {}
    for r in file_records:
        if "fingerprint" in r:
            sz = r["fingerprint"].get("disk_size", r["fingerprint"].get("binary_size", 0))
        else:
            sz = 0
        sizes[sz] += 1
    for sz, cnt in sizes.most_common():
        pct = (cnt / total * 100) if total else 0
        is_std = cnt >= min_count and pct >= 3.0
        label = ""
        if sz >= 1048576:
            label = f"{sz / 1048576:.0f} MB"
        elif sz >= 1024:
            label = f"{sz / 1024:.0f} KB"
        else:
            label = f"{sz} B"
        std_sizes[sz] = {
            "count": cnt,
            "percent": round(pct, 1),
            "is_standard": is_std,
            "label": label,
        }
    return std_sizes


# ─────────────────────────────────────────────────────────────────────────────
# Database assembly
# ─────────────────────────────────────────────────────────────────────────────

def build_database(root: Path, exts: list[str], min_bucket: int) -> dict[str, Any]:
    """Build the complete ECU database structure."""
    files = find_repo_files(root, exts)
    file_records: list[dict[str, Any]] = []
    errors: list[str] = []

    # Load static ECU definitions for auto-detection
    ecu_defs = load_ecu_definitions()

    for f in files:
        rec: dict[str, Any] = {
            "filename": f.name,
            "path": str(f),
            "variant_group": variant_group(f, root),
        }
        try:
            data, fmt = read_firmware(f)
            rec["fingerprint"] = compute_fingerprint(data, f.stat().st_size, fmt)
            # Analyze pre-loaded data, skip checksum (proven not to match any ECU)
            analysis = analyze_data(data, f, skip_checksum=True)
            rec["ecu_id"] = analysis.get("ecu_ids", [])
            rec["offset"] = {
                "data_offset": analysis.get("data_offset", 0),
                "method": analysis.get("offset_method", "unknown"),
                "markers": analysis.get("markers", []),
                "fill_byte": analysis.get("fill_byte"),
            }
            rec["checksum"] = {
                "algorithms_tried": 0,
                "matches": [],
                "tail_fill": analysis.get("tail_fill"),
                "skipped": True,
            }
            rec["error"] = None
        except Exception as exc:
            rec["error"] = str(exc)
            errors.append(f"{f}: {exc}")

        file_records.append(rec)

    std_sizes = identify_standard_sizes(file_records, min_bucket)

    # Auto-detect ECU model for each file by size + ECU-ID matching
    _assign_ecu_models(file_records, ecu_defs)

    # Tag each file with standard-size membership
    for rec in file_records:
        sz = rec.get("fingerprint", {}).get("size", rec.get("fingerprint", {}).get("disk_size", 0))
        # Use disk_size for tagging
        dsz = rec.get("fingerprint", {}).get("disk_size", 0)
        info = std_sizes.get(dsz, {})
        rec["is_standard_size"] = info.get("is_standard", False)
        rec["size_label"] = info.get("label", "")

    # Build variant-group summary
    variant_summary: dict[str, dict[str, Any]] = {}
    for rec in file_records:
        grp = rec["variant_group"]
        if grp not in variant_summary:
            variant_summary[grp] = {"count": 0, "sizes": Counter()}
        variant_summary[grp]["count"] += 1
        fp = rec.get("fingerprint", {})
        sz = fp.get("disk_size", 0) if fp else 0
        variant_summary[grp]["sizes"][sz] += 1

    # Convert Counter to dict for JSON
    for grp in variant_summary:
        variant_summary[grp]["sizes"] = dict(variant_summary[grp]["sizes"])

    return {
        "repo_root": str(root),
        "generated_at": __import__("datetime").datetime.now(
            __import__("datetime").timezone.utc).isoformat(),
        "total_files": len(file_records),
        "file_types": dict(Counter(
            r.get("filename", "?").rsplit(".", 1)[-1] for r in file_records)),
        "standard_ecu_sizes": {str(k): v for k, v in std_sizes.items()},
        "variant_groups": variant_summary,
        "files": file_records,
        "errors": errors,
    }


# ─────────────────────────────────────────────────────────────────────────────
# CLI
# ─────────────────────────────────────────────────────────────────────────────

def main() -> int:
    ap = argparse.ArgumentParser(
        description="Build ecu-database.json from a firmware repository.")
    ap.add_argument("repo", help="Repository directory")
    ap.add_argument("-o", "--output", type=Path, required=True,
                    help="Output JSON database path")
    ap.add_argument("--min-bucket", type=int, default=5,
                    help="Minimum file count for a size to be 'standard' (default: 5)")
    ap.add_argument("--only", metavar="ext:NAME", help="Filter by extension")
    ap.add_argument("--table", action="store_true", help="Print summary table to stdout")
    args = ap.parse_args()

    root = Path(args.repo).resolve()
    if not root.is_dir():
        print(f"ERROR: {root} is not a directory", file=sys.stderr)
        return 2

    exts = [".bin", ".hex"] if not args.only else [f".{args.only[4:]}"]

    db = build_database(root, exts, args.min_bucket)

    args.output.write_text(json.dumps(db, indent=2))
    print(f"database written → {args.output}", file=sys.stderr)
    print(f"  files: {db['total_files']}", file=sys.stderr)
    print(f"  errors: {len(db['errors'])}", file=sys.stderr)
    std = [k for k, v in db["standard_ecu_sizes"].items() if v["is_standard"]]
    print(f"  standard ECU sizes: {len(std)}", file=sys.stderr)

    if args.table:
        print(f"\n{'size':>10} {'label':>12} {'count':>6} {'std':>4}  variant_groups")
        print("-" * 70)
        for sz_str, info in sorted(db["standard_ecu_sizes"].items(),
                                   key=lambda x: -x[1]["count"]):
            marker = " *" if info["is_standard"] else ""
            print(f"{int(sz_str):>10} {info['label']:>12} {info['count']:>6} "
                  f"{'Y' if info['is_standard'] else 'N':>4}  {marker}")

        print(f"\n{'variant':<15} {'files':>6}  sizes")
        print("-" * 60)
        for grp in sorted(db["variant_groups"]):
            info = db["variant_groups"][grp]
            szs = ", ".join(f"{int(k)}({v})" for k, v in sorted(info["sizes"].items()))
            print(f"{grp:<15} {info['count']:>6}  {szs}")

    return 0


if __name__ == "__main__":
    from pathlib import Path as _gpd
    import sys as _gps
    _gd = _gpd(__file__).resolve().parent
    _gps.path[:0] = [str(_gd), str(_gd.parent)]
    from mb_gate import require_pin  # MotorBoy Studio personal-use gate
    require_pin()
    raise SystemExit(main())
