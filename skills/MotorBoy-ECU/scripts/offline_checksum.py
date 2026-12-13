#!/usr/bin/env python3
"""
ecu-checksum-validate — verify (and only then repair) checksums, gated by
four hard preconditions:

  1. --algorithm named (sum8/16/32, xor8, crc8/16/32 with fixed params)
  2. --offset + --length (the covered range)
  3. --reference (citable source for algorithm + placement)
  4. --test-input / --test-expected (a test vector the implementation must
     reproduce BEFORE it is trusted)

Any missing precondition → verdict `unknown`, stop, exit 2. Repairs write a
NEW file; originals are never modified.

Usage:
  python3 offline_checksum.py FILE --algorithm ALG --offset 0x0 --length N
         --reference TEXT --test-input HEX --test-expected VAL
         (--expect VAL | --stored-offset 0xS --stored-order be|le)
         [--repair OUT.md-free-bin] [--out REPORT.md] [--force]

Exit codes: 0 = valid, 1 = invalid/test-vector failure, 2 = unknown (missing
preconditions) or usage error.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

TOOL = "offline_checksum.py"
VERSION = "1.0.0"

# Named algorithm parameters (documented — cited via --reference).
CRC_PARAMS = {
    # name: (width_bits, poly, init, xorout, refin, refout)
    "crc8":   (8, 0x07, 0x00, 0x00, False, False),   # CRC-8/SMBUS-ish
    "crc16":  (16, 0x1021, 0xFFFF, 0x0000, False, False),  # CRC-16/CCITT-FALSE
    "crc32":  (32, 0x04C11DB7, 0xFFFFFFFF, 0xFFFFFFFF, True, True),  # CRC-32/ISO-HDLC
}
SUM_WIDTHS = {"sum8": 8, "sum16": 16, "sum32": 32}


def _refl(v: int, bits: int) -> int:
    r = 0
    for _ in range(bits):
        r = (r << 1) | (v & 1)
        v >>= 1
    return r


def compute(algorithm: str, data: bytes) -> int:
    """Compute the checksum of `data` for a named algorithm."""
    if algorithm in SUM_WIDTHS:
        mask = (1 << SUM_WIDTHS[algorithm]) - 1
        if algorithm == "xor8":
            v = 0
            for b in data:
                v ^= b
            return v
        return sum(data) & mask
    if algorithm == "xor8":
        v = 0
        for b in data:
            v ^= b
        return v
    width, poly, init, xorout, refin, refout = CRC_PARAMS[algorithm]
    crc = init
    for b in data:
        if refin:
            b = _refl(b, 8)
        crc ^= (b << (width - 8)) & ((1 << width) - 1)
        for _ in range(8):
            if crc & (1 << (width - 1)):
                crc = ((crc << 1) ^ poly) & ((1 << width) - 1)
            else:
                crc = (crc << 1) & ((1 << width) - 1)
    if refout:
        crc = _refl(crc, width)
    return crc ^ xorout


def _parse_int(v: str) -> int:
    v = v.strip()
    return int(v, 16) if v.lower().startswith("0x") else int(v)


def _algorithm_missing_args(algorithm: str) -> list[str]:
    if algorithm in CRC_PARAMS:
        return []  # params fixed + documented; test vector must confirm
    if algorithm in SUM_WIDTHS or algorithm == "xor8":
        return []
    return [f"--algorithm {algorithm!r} not one of "
            f"{sorted(set(SUM_WIDTHS) | {'xor8'} | set(CRC_PARAMS))}"]


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description="Precondition-gated checksum validation (read-only inputs)")
    p.add_argument("file", type=Path, help="file to check (read-only)")
    p.add_argument("--algorithm", default=None)
    p.add_argument("--offset", default=None, help="covered range start (0x.. or dec)")
    p.add_argument("--length", default=None, help="covered range length in bytes")
    p.add_argument("--reference", default=None,
                   help="citable source for algorithm + checksum placement")
    p.add_argument("--test-input", default=None, help="test-vector input as hex bytes")
    p.add_argument("--test-expected", default=None, help="test-vector expected checksum")
    p.add_argument("--expect", default=None, help="expected checksum value (literal)")
    p.add_argument("--stored-offset", default=None, help="where the stored checksum lives")
    p.add_argument("--stored-order", choices=("be", "le"), default=None)
    p.add_argument("--repair", type=Path, default=None, help="write repaired copy to this NEW file")
    p.add_argument("--out", type=Path, default=None, help="write report to this NEW file")
    p.add_argument("--force", action="store_true")
    args = p.parse_args(argv)

    # ---- Preconditions (ALL required → else verdict unknown, stop) --------
    missing: list[str] = []
    if not args.algorithm:
        missing.append("--algorithm required (sum8/16/32, xor8, crc8/16/32)")
        args.algorithm = ""
    if args.reference is None:
        missing.append("--reference required (citable source)")
    if args.test_input is None or args.test_expected is None:
        missing.append("--test-input/--test-expected required (test vector)")
    bad = _algorithm_missing_args(args.algorithm)
    if bad:
        missing.extend(bad)
    try:
        offset = _parse_int(args.offset or "")
        length = _parse_int(args.length or "")
        if offset < 0 or length <= 0:
            raise ValueError
    except ValueError:
        missing.append("--offset/--length required (non-negative / positive integers)")
        offset = length = -1

    algo_ok = args.algorithm in CRC_PARAMS or args.algorithm in SUM_WIDTHS or args.algorithm == "xor8"
    if algo_ok and offset >= 0 and length > 0 and not args.file.is_file():
        missing.append(f"file not readable: {args.file}")

    has_expect = args.expect is not None
    has_stored = args.stored_offset is not None
    if not has_expect and not has_stored:
        missing.append("expected value: pass --expect VAL or --stored-offset + --stored-order")
    if has_stored and args.stored_order is None:
        missing.append("--stored-order (be|le) required with --stored-offset")

    if missing:
        print(f"VERDICT: unknown — not validated ({len(missing)} missing precondition(s)):")
        for m in missing:
            print(f"  ✗ {m}")
        print("  (checksum unknown → stop; no repair attempted)")
        return 2

    # ---- Test vector FIRST (never trust the implementation otherwise) ----
    try:
        vec_in = bytes.fromhex(args.test_input.replace(" ", ""))
    except ValueError:
        print("error: --test-input is not valid hex", file=sys.stderr)
        return 2
    vec_got = compute(args.algorithm, vec_in)
    vec_want = _parse_int(args.test_expected)
    if vec_got != vec_want:
        msg = (f"TEST VECTOR FAILED for {args.algorithm}: "
               f"got 0x{vec_got:X}, expected 0x{vec_want:X} — "
               "implementation not trusted, stopping")
        print(f"VERDICT: unknown — {msg}")
        return 1
    if offset + length > args.file.stat().st_size:
        print(f"VERDICT: unknown — range 0x{offset:X}+{length} exceeds file size "
              f"0x{args.file.stat().st_size:X}", file=sys.stderr)
        return 2

    # ---- Expected value ---------------------------------------------------
    data = args.file.read_bytes()
    if has_expect:
        expected = _parse_int(args.expect)
        expect_src = f"literal --expect {args.expect}"
    else:
        so = _parse_int(args.stored_offset)
        width = (SUM_WIDTHS.get(args.algorithm) or
                 (CRC_PARAMS[args.algorithm][0] if args.algorithm in CRC_PARAMS else 8))
        nbytes = max(1, (width + 7) // 8)
        chunk = data[so: so + nbytes]
        if len(chunk) < nbytes:
            print(f"VERDICT: unknown — stored checksum at 0x{so:X} overruns file", file=sys.stderr)
            return 2
        expected = int.from_bytes(chunk, "little" if args.stored_order == "le" else "big")
        expect_src = f"stored at 0x{so:X} ({args.stored_order})"

    computed = compute(args.algorithm, data[offset: offset + length])
    verdict = "valid" if computed == expected else "invalid"

    # ---- Repair (only ever to a NEW file) --------------------------------
    repair_note = None
    if verdict == "invalid":
        if args.repair is None:
            repair_note = "invalid — pass --repair OUT to write a corrected copy (new file)"
        elif args.repair.resolve() == args.file.resolve():
            print("error: refusing to repair in place (input is read-only)", file=sys.stderr)
            return 2
        elif has_stored and not has_expect:
            so = _parse_int(args.stored_offset)
            width = (SUM_WIDTHS.get(args.algorithm) or
                     (CRC_PARAMS[args.algorithm][0] if args.algorithm in CRC_PARAMS else 8))
            nbytes = max(1, (width + 7) // 8)
            order = "little" if args.stored_order == "le" else "big"
            fixed = bytearray(data)
            fixed[so: so + nbytes] = computed.to_bytes(nbytes, order)
            if args.repair.exists() and not args.force:
                print(f"error: exists: {args.repair} (use --force)", file=sys.stderr)
                return 2
            args.repair.parent.mkdir(parents=True, exist_ok=True)
            args.repair.write_bytes(bytes(fixed))
            re_check = compute(args.algorithm, bytes(fixed)[offset: offset + length])
            changed = [i for i in range(len(data)) if data[i] != fixed[i]]
            repair_note = (
                f"repaired → {args.repair} (re-verify: "
                f"{'OK' if re_check == computed else 'FAILED'}; "
                f"{len(changed)} byte(s) changed at {', '.join(hex(c) for c in changed[:8])}"
                f"{'…' if len(changed) > 8 else ''})"
            )
        else:
            repair_note = ("invalid — repair needs --stored-offset/--stored-order "
                           "(a literal --expect gives no location to write)")

    # ---- Report -----------------------------------------------------------
    now = datetime.now(timezone.utc).isoformat(timespec="seconds")
    lines = [
        "# Checksum Validation Report",
        "",
        f"- tool: `{TOOL}` v{VERSION}",
        f"- generated_utc: {now}",
        f"- file: `{args.file}` sha256={hashlib.sha256(data).hexdigest()}",
        f"- algorithm: {args.algorithm}"
        + (f" params={CRC_PARAMS[args.algorithm]}" if args.algorithm in CRC_PARAMS else ""),
        f"- range: offset=0x{offset:X} length={length}",
        f"- reference: {args.reference}",
        f"- test vector: {args.test_input} → 0x{vec_got:X} (PASSED)",
        f"- expected ({expect_src}): 0x{expected:X}",
        f"- computed: 0x{computed:X}",
        "",
        f"**VERDICT: {verdict.upper()}**",
        "",
    ]
    if repair_note:
        lines += [f"- repair: {repair_note}", ""]
    lines += ["---", "Inputs were read-only; any repaired file is a new file.", ""]

    if args.out is not None:
        if args.out.exists() and not args.force:
            print(f"error: report already exists: {args.out} (use --force)", file=sys.stderr)
            return 2
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text("\n".join(lines), encoding="utf-8")
        print(f"report → {args.out}")

    print(f"VERDICT: {verdict} — {args.algorithm} over 0x{offset:X}+{length}, "
          f"computed=0x{computed:X} expected=0x{expected:X} ({expect_src})")
    if repair_note:
        print(f"  {repair_note}")
    if verdict == "valid":
        return 0
    return 1


if __name__ == "__main__":
    from pathlib import Path as _gpd
    import sys as _gps
    _gd = _gpd(__file__).resolve().parent
    _gps.path[:0] = [str(_gd), str(_gd.parent)]
    from mb_gate import require_pin  # MotorBoy Studio personal-use gate
    require_pin()
    sys.exit(main())
