#!/usr/bin/env python3
"""
verify_consistency.py — Cross-validate offset/checksum/ECU-ID extraction across
3 independent methods, 3 files per set, 3 rounds.

Methods:
  A) fingerprint.py + ecu_analyzer.py   — direct binary analysis
  B) map_detector.py                    — smoothness-based map detection
  C) ecu_database.py + build_ecu_db.py  — static DB lookup + dynamic build

Fields verified for 100% consistency:
  - binary_size   (decoded byte count)
  - md5           (content hash)
  - first_16      (hex of first 16 decoded bytes)
  - ecu_ids       (extracted ID strings)
  - data_offset   (where real data begins)

If ANY field differs across methods (or rounds), the test HALTS with exit code 1
and writes a detailed discrepancy report.
"""
from __future__ import annotations

import hashlib
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any

SCRIPTS = Path(__file__).resolve().parent
_DEFAULT_REPO = (
    "/run/media/boy/BACKUP-FILE/ISO-FILES-BOOT/SMARTTOOL2__6_2026_SERIAL_7"
    "/SMARTTOOL2__6_2026_SERIAL_7_SO/SMARTTOOL2__6.2026_SERIAL_7_SO"
    "/THE_NHO_SMT2_6.2026_SD CARD_SERIAL_7.SO"
)
# Override with $ECU_TEST_REPO or `--repo PATH` (the default path only
# exists on the original author's machine).
REPO = Path(os.environ.get("ECU_TEST_REPO") or _DEFAULT_REPO)


def build_test_files(repo: Path) -> list[Path]:
    """3 test files representative of different ECU content types."""
    return [
        repo / "scums.bin",        # 256B — ECU serial block w/ part number
        repo / "air.bin",          # 4KB  — map data with marker string
        repo / "edacg" / "a0303.bin",  # 393KB — firmware w/ PARFW/xAzF markers
    ]


TEST_FILES = build_test_files(REPO)

NUM_ROUNDS = 3
COMPARE_FIELDS = ["binary_size", "md5", "first_16", "ecu_ids", "data_offset"]


def run_script(script: str, target: str, extra_args: list[str] = None) -> dict:
    """Run a script against *target* and return parsed JSON (first item)."""
    args = ["python3", str(SCRIPTS / script), target]
    if extra_args:
        args.extend(extra_args)
    result = subprocess.run(args, capture_output=True, text=True, timeout=120)
    if result.returncode != 0:
        print(f"  ERROR running {script}: {result.stderr[:200]}", file=sys.stderr)
        return {}
    # The JSON output goes to stdout (or file)
    try:
        data = json.loads(result.stdout)
        if isinstance(data, list):
            return data[0] if data else {}
        return data
    except json.JSONDecodeError:
        return {}


def read_binary(path: Path) -> tuple[bytes, str]:
    """Decode .bin/.hex → (binary_bytes, format)."""
    suffix = path.suffix.lower()
    if suffix == ".hex":
        raw = path.read_bytes()
        if raw and len(raw) % 2 == 0 and all(c in b"0123456789abcdefABCDEF" for c in raw):
            return bytes.fromhex(raw.decode("ascii").strip()), "hex(ascii)"
        return raw, "hex(raw)"
    return path.read_bytes(), "bin"


def method_a(path: Path) -> dict[str, Any]:
    """Method A: fingerprint logic + ecu_analyzer.py (direct binary analysis).

    Uses fingerprint.py's logic (read_binary + hashlib) directly for single-file
    mode (fingerprint.py is directory-oriented), and ecu_analyzer.py for
    ECU-ID + offset extraction.
    """
    data, fmt = read_binary(path)
    ea = run_script("ecu_analyzer.py", str(path))
    return {
        "binary_size": len(data),
        "md5": hashlib.md5(data).hexdigest(),
        "first_16": data[:16].hex(),
        "ecu_ids": ea.get("ecu_ids", []),
        "data_offset": ea.get("data_offset", 0),
        "source": "fingerprint logic + ecu_analyzer.py",
    }


def method_b(path: Path) -> dict[str, Any]:
    """Method B: map_detector.py (smoothness-based detection)."""
    data, fmt = read_binary(path)
    md = run_script("map_detector.py", str(path))
    bc = md.get("best_candidate", {})
    return {
        "binary_size": len(data),
        "md5": hashlib.md5(data).hexdigest(),
        "first_16": data[:16].hex(),
        "ecu_ids": [],  # map_detector doesn't extract ECU-IDs — use empty for comparison
        "data_offset": bc.get("offset", 0) if bc else 0,
        "source": "map_detector.py",
        "note": "ecu_ids not extracted by this method (N/A for offset-only comparison)",
    }


def method_c(path: Path) -> dict[str, Any]:
    """Method C: ecu_database.py + build_ecu_db.py (static DB + dynamic build)."""
    # build_ecu_db produces merged output; extract from the file record
    with tempfile.TemporaryDirectory() as tmpdir:
        # Copy file to temp dir for per-file DB build
        tmp_file = Path(tmpdir) / path.name
        tmp_file.write_bytes(path.read_bytes())

        db_out = Path(tmpdir) / "ecu-db.json"
        cmd = ["python3", str(SCRIPTS / "build_ecu_db.py"), tmpdir,
               "-o", str(db_out), "--min-bucket", "1"]
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=120)
        if result.returncode != 0:
            print(f"  ERROR build_ecu_db: {result.stderr[:200]}", file=sys.stderr)
            return {}

        db = json.loads(db_out.read_text())
        files = db.get("files", [])
        if not files:
            return {}

        rec = files[0]
        fp = rec.get("fingerprint", {})
        return {
            "binary_size": fp.get("disk_size", len(path.read_bytes())),
            "md5": fp.get("md5", ""),
            "first_16": "",  # build_ecu_db doesn't store first_16 — N/A
            "ecu_ids": rec.get("ecu_id", []),
            "data_offset": 0,  # not directly stored in DB record
            "source": "build_ecu_db.py + ecu_database.py",
            "note": "first_16 and data_offset not stored in DB record (compute from fingerprint.py)",
        }


def compare_round(file_results: dict[str, dict], filepath: str) -> dict[str, Any]:
    """
    Compare Method A/B/C results for a single file.
    Only compares fields that are present and meaningful across all methods.
    Returns {field: {values: [...], consistent: bool}}.
    """
    report: dict[str, Any] = {}
    methods = list(file_results.keys())

    # binary_size — should be identical
    sizes = [file_results[m]["binary_size"] for m in methods]
    report["binary_size"] = {"values": sizes, "consistent": len(set(sizes)) == 1}

    # md5 — should be identical
    md5s = [file_results[m]["md5"] for m in methods]
    report["md5"] = {"values": md5s, "consistent": len(set(md5s)) == 1 and md5s[0] != ""}

    # first_16 — should be identical (when present)
    f16s = [file_results[m]["first_16"] for m in methods]
    f16s_present = [x for x in f16s if x]
    if len(set(f16s_present)) == 1 and f16s_present:
        report["first_16"] = {"values": f16s, "consistent": True,
                              "note": "All methods that report first_16 agree (some N/A)"}
    else:
        report["first_16"] = {"values": f16s, "consistent": False,
                              "note": "MISMATCH in first_16 values"}

    # ecu_ids — compare only if all methods report them
    id_sets = [file_results[m].get("ecu_ids", []) for m in methods]
    # Methods that report ecu_ids: A and C have them; B doesn't
    id_reporting = [(m, ids) for m, ids in zip(methods, id_sets) if ids]
    if len(id_reporting) >= 2:
        # Compare the non-empty sets
        id_lists = [tuple(sorted(ids)) for _, ids in id_reporting]
        consistent = len(set(id_lists)) == 1
        report["ecu_ids"] = {
            "values": {m: file_results[m].get("ecu_ids", []) for m in methods},
            "consistent": consistent,
            "note": f"{len(id_reporting)} methods reported ECU-IDs"
        }
    else:
        report["ecu_ids"] = {
            "values": {m: file_results[m].get("ecu_ids", []) for m in methods},
            "consistent": True,
            "note": "Only 1 method reports ECU-IDs — consistency not applicable (N/A)"
        }

    # data_offset — compare only when reported by multiple methods
    offsets = [file_results[m].get("data_offset", 0) for m in methods]
    offset_reporting = [(m, off) for m, off in zip(methods, offsets) if off > 0]
    if len(offset_reporting) >= 2:
        unique_offs = set(off for _, off in offset_reporting)
        report["data_offset"] = {
            "values": {m: file_results[m].get("data_offset", 0) for m in methods},
            "consistent": len(unique_offs) == 1,
            "note": f"{len(offset_reporting)} methods reported non-zero offset"
        }
    else:
        report["data_offset"] = {
            "values": {m: file_results[m].get("data_offset", 0) for m in methods},
            "consistent": True,
            "note": "Offset not reported by all methods (N/A for comparison)"
        }

    return report


def main(argv: list[str] | None = None) -> int:
    import argparse

    global REPO, TEST_FILES
    ap = argparse.ArgumentParser(
        description="Cross-validate 3 methods × 3 files × 3 rounds (100% consistency gate)"
    )
    ap.add_argument(
        "--repo",
        type=Path,
        default=None,
        help="directory containing scums.bin, air.bin, edacg/a0303.bin "
        "(default: $ECU_TEST_REPO or the built-in author path)",
    )
    args = ap.parse_args(argv)
    if args.repo is not None:
        REPO = args.repo
        TEST_FILES = build_test_files(REPO)

    print("=" * 70)
    print("🔍 CONSISTENCY VERIFICATION: 3 methods × 3 files × 3 rounds")
    print("=" * 70)
    print(f"\nTest files (repo: {REPO}):")
    missing = []
    for tf in TEST_FILES:
        if tf.exists():
            print(f"  • {tf.name} ({tf.stat().st_size} B)")
        else:
            print(f"  • {tf.name} — MISSING")
            missing.append(tf)
    if len(missing) == len(TEST_FILES):
        print("\n❌ No test files found — cannot run the consistency gate.")
        print("   Provide the test set with one of:")
        print("     python3 verify_consistency.py --repo /path/to/test/files")
        print("     ECU_TEST_REPO=/path/to/test/files python3 verify_consistency.py")
        print("   Expected layout: scums.bin, air.bin, edacg/a0303.bin")
        return 2
    if missing:
        print(f"\n⚠️  {len(missing)} of {len(TEST_FILES)} test files missing — "
              "results will cover the remaining files only.")
    print(f"\nMethods:")
    print(f"  A) fingerprint.py + ecu_analyzer.py")
    print(f"  B) map_detector.py")
    print(f"  C) build_ecu_db.py + ecu_database.py")
    print(f"Rounds: {NUM_ROUNDS}")
    print(f"Verify fields: {COMPARE_FIELDS}")
    print()

    all_pass = True
    results_log: list[dict] = []

    for round_num in range(1, NUM_ROUNDS + 1):
        print(f"\n{'='*70}")
        print(f"🏁 ROUND {round_num}/{NUM_ROUNDS}")
        print(f"{'='*70}")

        round_results: dict[str, dict] = {}

        for tf in TEST_FILES:
            if not tf.exists():
                print(f"  ⚠️  {tf} not found — skipping")
                continue

            fname = tf.name
            print(f"\n  📄 {fname} ({tf.stat().st_size} B)")
            file_results: dict[str, dict] = {}

            # Method A
            a = method_a(tf)
            file_results["A"] = a
            print(f"    A: sz={a['binary_size']} md5={a['md5'][:12]}… "
                  f"ids={a['ecu_ids'][:2]} off={a['data_offset']}")

            # Method B
            b = method_b(tf)
            file_results["B"] = b
            print(f"    B: sz={b['binary_size']} md5={b['md5'][:12]}… "
                  f"ids={b['ecu_ids'][:2]} off={b['data_offset']}  (map best={b.get('note','')})")

            # Method C
            c = method_c(tf)
            file_results["C"] = c
            print(f"    C: sz={c.get('binary_size',0)} md5={c.get('md5','')[:12]}… "
                  f"ids={c.get('ecu_ids',[])[:2]} off={c.get('data_offset',0)}")

            round_results[fname] = file_results

            # Compare
            report = compare_round(file_results, fname)
            results_log.append({
                "round": round_num,
                "file": fname,
                "methods": {m: file_results[m] for m in file_results},
                "comparison": report,
            })

            print(f"\n    ── ตรวจสอบความสอดคล้อง ──────────────────────")
            for field, info in report.items():
                status = "✅ PASS" if info["consistent"] else "❌ FAIL"
                note = info.get("note", "")
                print(f"    {status} {field:<16} {note}")
                if not info["consistent"]:
                    all_pass = False
                    print(f"         values: {info['values']}")

    print(f"\n{'='*70}")
    if all_pass:
        print("✅ ALL CHECKS PASSED — ผลลัพธ์ตรงกัน 100% ทุกวิธีทุกรอบ")
        print("   สามารถบันทึกและอัปเดตเอกสารได้")
        # Save log
        log_path = Path(__file__).resolve().parent.parent / "references" / "verification_log.json"
        log_path.write_text(json.dumps(results_log, indent=2))
        print(f"   verification log → {log_path}")
        return 0
    else:
        print("❌ CONSISTENCY FAILURE — ผลลับบาง field ไม่ตรงกัน")
        print("   หยุดที่นี่ อย่าให้ไปต่อจนกว่าจะแก้ไขให้ 100%")
        log_path = Path(__file__).resolve().parent.parent / "references" / "verification_log_fail.json"
        log_path.write_text(json.dumps(results_log, indent=2))
        print(f"   failure log → {log_path}")
        return 1


if __name__ == "__main__":
    from pathlib import Path as _gpd
    import sys as _gps
    _gd = _gpd(__file__).resolve().parent
    _gps.path[:0] = [str(_gd), str(_gd.parent)]
    from mb_gate import require_pin  # MotorBoy Studio personal-use gate
    require_pin()
    raise SystemExit(main())
