#!/usr/bin/env python3
"""
firmware-fingerprinting — fingerprint extractor for motorcycle ECU map files.

Extracts size, power-of-two alignment, and content hashes (MD5 + SHA256)
from .bin (raw binary) and .hex (custom ASCII-hex dump) files.

The .hex files in SMARTTOOL2 / NHO SMT2 repositories are plain ASCII hex
strings with no Intel-HEX record markers and no line terminators. They are
decoded with bytes.fromhex() before content hashing.

Usage:
    python3 fingerprint.py <repo_dir> [-o out.json] [--only ext:bin]
                           [--table] [--db known.json] [--report out.csv]
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
from concurrent.futures import ThreadPoolExecutor, as_completed
from typing import Any
from pathlib import Path


# ---------------------------------------------------------------------------
# Core helpers
# ---------------------------------------------------------------------------

def largest_pow2_divisor(n: int) -> int:
    """Return the largest power-of-two that divides *n* (n>0)."""
    if n == 0:
        return 0
    return n & (-n)


def is_ascii_hex_text(path: Path) -> bool:
    """Heuristic: file content is all ASCII hex characters."""
    try:
        raw = path.read_bytes()
    except OSError:
        return False
    if not raw:
        return False
    # Must be even number of hex chars to decode cleanly later
    if len(raw) % 2 != 0:
        return False
    try:
        raw.decode("ascii")
    except UnicodeDecodeError:
        return False
    return all(c in b"0123456789abcdefABCDEF" for c in raw)


def decode_hex_file(path: Path) -> bytes:
    """Read a custom ASCII-.hex file and return decoded binary bytes."""
    text = path.read_text(encoding="ascii").strip()
    return bytes.fromhex(text)


def read_content(path: Path) -> tuple[bytes, str]:
    """Return (binary_content, source_format) for a map file."""
    if path.suffix == ".bin":
        return path.read_bytes(), "bin"
    if path.suffix == ".hex":
        # The repo .hex files are ASCII hex dumps, not Intel HEX records.
        if is_ascii_hex_text(path):
            return decode_hex_file(path), "hex(ascii)"
        # Fallback: treat as raw binary (unlikely for this repo)
        return path.read_bytes(), "hex(raw)"
    return path.read_bytes(), "bin"


def fingerprint_file(path: Path) -> dict[str, Any]:
    """Build a fingerprint dict for a single file."""
    try:
        content, fmt = read_content(path)
    except Exception as exc:
        return {
            "file": str(path),
            "error": str(exc),
        }

    size = path.stat().st_size
    binary_size = len(content)
    alignment = largest_pow2_divisor(binary_size) if binary_size > 0 else 0

    if binary_size > 0:
        # Single-pass hashing: feed content to both hashers simultaneously
        md5_h = hashlib.md5()
        sha256_h = hashlib.sha256()
        # Process in chunks to avoid memory spikes on large files
        for i in range(0, binary_size, 65536):
            chunk = content[i:i + 65536]
            md5_h.update(chunk)
            sha256_h.update(chunk)
        md5 = md5_h.hexdigest()
        sha256 = sha256_h.hexdigest()
        first_16 = content[:16].hex()
    else:
        md5 = hashlib.md5(b"").hexdigest()
        sha256 = hashlib.sha256(b"").hexdigest()
        first_16 = ""

    return {
        "file": str(path),
        "format": fmt,
        "size": size,
        "binary_size": binary_size,
        "alignment": alignment,
        "md5": md5,
        "sha256": sha256,
        "first_16": first_16,
    }


def scan_repo(root: Path, only_ext: str | None = None, jobs: int = 1) -> list[dict[str, Any]]:
    """Walk *root* recursively, fingerprinting every .bin/.hex file."""
    files: list[Path] = []
    for dirpath, _dirs, filenames in os.walk(root):
        for fname in sorted(filenames):
            fpath = Path(dirpath) / fname
            if only_ext and not fname.endswith(f".{only_ext}"):
                continue
            if fname.startswith("."):  # skip dotfiles
                continue
            files.append(fpath)

    if jobs > 1 and len(files) > 1:
        results: list[dict[str, Any]] = []
        workers = min(jobs, min(os.cpu_count() or 4, 8), len(files))
        with ThreadPoolExecutor(max_workers=workers) as pool:
            futures = {pool.submit(fingerprint_file, f): f for f in files}
            for fut in as_completed(futures):
                results.append(fut.result())
        return results
    else:
        return [fingerprint_file(f) for f in files]


# ---------------------------------------------------------------------------
# Output formatters
# ---------------------------------------------------------------------------

def emit_table(rows: list[dict[str, Any]]) -> None:
    """Print a fixed-width table to stdout."""
    headers = ["file", "fmt", "size", "bin_sz", "align", "md5"]
    widths = [40, 9, 8, 8, 8, 32]
    print("  ".join(h.ljust(w) for h, w in zip(headers, widths)))
    print("  ".join("-" * w for w in widths))
    for r in rows:
        vals = [
            r.get("file", "?")[:40],
            r.get("format", "?")[:9],
            str(r.get("size", "?")),
            str(r.get("binary_size", "?")),
            str(r.get("alignment", "?")),
            r.get("md5", "?")[:32],
        ]
        print("  ".join(str(v).ljust(w) for v, w in zip(vals, widths)))


def match_against_db(rows: list[dict[str, Any]], db: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Return rows that match a known fingerprint by (binary_size, md5)."""
    keyset = {(d["binary_size"], d["md5"]) for d in db if "binary_size" in d and "md5" in d}
    matched: list[dict[str, Any]] = []
    for r in rows:
        if r.get("error"):
            continue
        if (r.get("binary_size"), r.get("md5")) in keyset:
            matched.append(r)
    return matched


def write_report_csv(matched: list[dict[str, Any]], known: dict[tuple[int, str], dict], out: Path) -> None:
    """Write a CSV correlation report."""
    import csv
    with out.open("w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["file", "binary_size", "md5", "sha256", "known_part_number", "known_cal_id"])
        for m in sorted(matched, key=lambda r: r["file"]):
            info = known.get((m["binary_size"], m["md5"]), {})
            w.writerow([m["file"], m["binary_size"], m["md5"], m["sha256"],
                        info.get("part_number", ""), info.get("cal_id", "")])


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def main() -> int:
    ap = argparse.ArgumentParser(
        description="Fingerprint motorcycle ECU .bin/.hex map files (size/alignment/hash).")
    ap.add_argument("repo", help="Repository directory to scan recursively")
    ap.add_argument("-o", "--output", type=Path,
                    help="Write JSON results to this path")
    ap.add_argument("--only", metavar="ext:NAME",
                    help="Filter by extension, e.g. ext:bin or ext:hex")
    ap.add_argument("--table", action="store_true", help="Print a human table to stdout")
    ap.add_argument("--db", type=Path,
                    help="Known-fingerprint JSON file for correlation matching")
    ap.add_argument("--report", type=Path,
                    help="Write CSV correlation report (requires --db)")
    ap.add_argument("-j", "--jobs", type=int, default=1,
                    help="Parallel file processing (default 1, max 8)")
    args = ap.parse_args()

    root = Path(args.repo).resolve()
    if not root.is_dir():
        print(f"ERROR: {root} is not a directory", file=sys.stderr)
        return 2

    only_ext = None
    if args.only and args.only.startswith("ext:"):
        only_ext = args.only[4:]

    rows = scan_repo(root, only_ext, args.jobs)

    if args.output:
        args.output.write_text(json.dumps(rows, indent=2))
        print(f"wrote {len(rows)} fingerprints → {args.output}", file=sys.stderr)

    if args.table:
        emit_table(rows)

    # Default: JSON to stdout only when not doing a correlation-only run
    if not args.output and not args.table and not args.db:
        print(json.dumps(rows, indent=2))

    # Correlation pass
    if args.db:
        db = json.loads(args.db.read_text())
        known = {(d["binary_size"], d["md5"]): d for d in db if "binary_size" in d and "md5" in d}
        matched = match_against_db(rows, db)
        print(f"\nmatched {len(matched)} / {len(rows)} files against DB", file=sys.stderr)
        if args.report:
            write_report_csv(matched, known, args.report)
            print(f"correlation report → {args.report}", file=sys.stderr)
        for m in matched:
            info = known[(m["binary_size"], m["md5"])]
            print(f"  {m['file']}\n    → PN: {info.get('part_number','?')}  "
                  f"CalID: {info.get('cal_id','?')}\n", file=sys.stderr)

    return 0


if __name__ == "__main__":
    from pathlib import Path as _gpd
    import sys as _gps
    _gd = _gpd(__file__).resolve().parent
    _gps.path[:0] = [str(_gd), str(_gd.parent)]
    from mb_gate import require_pin  # MotorBoy Studio personal-use gate
    require_pin()
    raise SystemExit(main())
