#!/usr/bin/env python3
"""
ecu-profile-author — author PARTIAL XML/CSV ECU profiles with every missing
field explicitly marked `TODO(no-data)`, plus a machine-readable sidecar.

Flash-ready rule (enforced, not advisory):
  `--status flash-ready` is refused unless ALL of:
    * --from SOURCE (profile is derived from a real file, never from scratch)
    * no missing required fields
    * --checksum-report FILE whose verdict is VALID
    * --evidence-report FILE whose overall verdict is compatible

Usage:
  python3 offline_profile.py scaffold --out profile.xml [--from SRC]
         [--set field=value ...] [--csv] [--checksum-report R.json]
         [--evidence-report R.json] [--status draft|flash-ready] [--force]

Exit codes: 0 = written, 2 = refused/usage error.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

TOOL = "offline_profile.py"
VERSION = "1.0.0"
SCHEMA = "motorboy-ecu/profile-draft/1"
TODO = "TODO(no-data)"

REQUIRED_FIELDS = [
    "rom_id",
    "part_number",
    "ecu_model",
    "ecm_id",
    "flash_size",
    "checksum_algorithm",
    "checksum_offset",
]


def _sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _parse_set(pairs: list[str]) -> dict[str, str]:
    out: dict[str, str] = {}
    for pair in pairs:
        if "=" not in pair:
            raise ValueError(f"--set expects field=value, got {pair!r}")
        k, v = pair.split("=", 1)
        out[k.strip()] = v.strip()
    return out


def _report_verdict(path: Path, kind: str) -> str | None:
    """Extract a verdict from a checksum/evidence report (md or json)."""
    try:
        text = path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return None
    if path.suffix == ".json":
        try:
            data = json.loads(text)
        except json.JSONDecodeError:
            return None
        if kind == "checksum":
            v = str(data.get("verdict", "")).lower()
            return v or None
        v = str(data.get("overall", "")).lower()
        return v or None
    upper = text.upper()
    if kind == "checksum":
        if "VERDICT: VALID" in upper:
            return "valid"
        if "VERDICT: INVALID" in upper:
            return "invalid"
        return None
    for v in ("compatible", "candidate", "not-compatible", "undetermined"):
        if f"OVERALL: {v.upper()}" in upper or f'"overall": "{v}"' in text:
            return v
    # evidence verdict report JSON-ish fallback
    if '"overall": "compatible"' in text:
        return "compatible"
    return None


def _render_xml(fields: dict[str, str], provenance: dict, status: str) -> str:
    now = provenance["generated_utc"]
    lines = [
        '<?xml version="1.0" encoding="utf-8"?>',
        f"<!-- {SCHEMA}",
        f"  tool: {TOOL} v{VERSION}",
        f"  generated_utc: {now}",
        f"  created_from: {provenance['created_from']}",
        f"  status: {status}"
        + (" — NOT flash-ready" if status != "flash-ready" else ""),
        "  Missing values are marked TODO(no-data) — never invented. -->",
        "<ECUProfile>",
        f'  <provenance tool="{TOOL}" version="{VERSION}" '
        f'generated_utc="{now}" created_from="{provenance["created_from"]}" '
        f'status="{status}" />',
    ]
    for name in REQUIRED_FIELDS + sorted(set(fields) - set(REQUIRED_FIELDS)):
        if name in fields:
            lines.append(f"  <{name}>{fields[name]}</{name}>")
        else:
            lines.append(f"  <{name}><!-- {TODO}: no data supplied --></{name}>")
    lines.append("</ECUProfile>")
    lines.append("")
    return "\n".join(lines)


def _render_csv(fields: dict[str, str], provenance: dict, status: str) -> str:
    rows = ["field,value,status"]
    for name in REQUIRED_FIELDS + sorted(set(fields) - set(REQUIRED_FIELDS)):
        if name in fields:
            rows.append(f"{name},{fields[name]},provided")
        else:
            rows.append(f"{name},{TODO},missing")
    rows.append(f"_tool,{TOOL} v{VERSION},meta")
    rows.append(f"_generated_utc,{provenance['generated_utc']},meta")
    rows.append(f"_created_from,{provenance['created_from']},meta")
    rows.append(f"_status,{status},meta")
    return "\n".join(rows) + "\n"


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description="Author partial ECU profiles with TODO(no-data) markers")
    sub = p.add_subparsers(dest="cmd", required=True)

    s = sub.add_parser("scaffold", help="create a new (partial) profile")
    s.add_argument("--out", type=Path, required=True, help="NEW profile file (.xml or .csv)")
    s.add_argument("--from", dest="src", type=Path, default=None,
                   help="source file this profile is derived from")
    s.add_argument("--set", action="append", default=[], metavar="FIELD=VALUE",
                   help="provide a field value (repeatable)")
    s.add_argument("--csv", action="store_true", help="force CSV format (else by extension)")
    s.add_argument("--checksum-report", type=Path, default=None,
                   help="checksum report proving VALID (required for flash-ready)")
    s.add_argument("--evidence-report", type=Path, default=None,
                   help="evidence verdict report proving compatible (required for flash-ready)")
    s.add_argument("--status", choices=("draft", "flash-ready"), default="draft")
    s.add_argument("--force", action="store_true")
    args = p.parse_args(argv)

    if args.out.exists() and not args.force:
        print(f"error: profile already exists: {args.out} (use --force to version it)",
              file=sys.stderr)
        return 2

    try:
        provided = _parse_set(args.set)
    except ValueError as e:
        print(f"error: {e}", file=sys.stderr)
        return 2

    # ---- Provenance -------------------------------------------------------
    if args.src is not None:
        if not args.src.is_file():
            print(f"error: not a file: {args.src}", file=sys.stderr)
            return 2
        created_from = f"{args.src.resolve()} sha256={_sha256(args.src)}"
        derived = True
    else:
        created_from = "none-from-scratch"
        derived = False

    known = set(REQUIRED_FIELDS) | set(provided)
    unknown = sorted(set(provided) - known)
    fields = {k: v for k, v in provided.items() if k in known or True}
    missing = [f for f in REQUIRED_FIELDS if f not in provided]

    # ---- Flash-ready gate (hard rules) ------------------------------------
    if args.status == "flash-ready":
        refusals: list[str] = []
        if not derived:
            refusals.append("from-scratch profiles are never flash-ready (pass --from SRC)")
        if missing:
            refusals.append(f"missing required fields: {', '.join(missing)}")
        cs_verdict = None
        if args.checksum_report is None:
            refusals.append("--checksum-report required (verdict VALID)")
        else:
            cs_verdict = _report_verdict(args.checksum_report, "checksum")
            if cs_verdict != "valid":
                refusals.append(
                    f"checksum report verdict is {cs_verdict!r}, not 'valid'"
                )
        ev_verdict = None
        if args.evidence_report is None:
            refusals.append("--evidence-report required (overall compatible)")
        else:
            ev_verdict = _report_verdict(args.evidence_report, "evidence")
            if ev_verdict != "compatible":
                refusals.append(
                    f"evidence report verdict is {ev_verdict!r}, not 'compatible'"
                )
        if refusals:
            print("REFUSED: cannot stamp flash-ready:")
            for r in refusals:
                print(f"  ✗ {r}")
            print("  (status stays draft — rerun with a draft output if you want a file)")
            return 2

    provenance = {
        "created_from": created_from,
        "generated_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
    }
    use_csv = args.csv or args.out.suffix.lower() == ".csv"
    body = (_render_csv(fields, provenance, args.status) if use_csv
            else _render_xml(fields, provenance, args.status))

    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(body, encoding="utf-8")

    sidecar = {
        "schema": SCHEMA,
        "tool": TOOL,
        "tool_version": VERSION,
        "generated_utc": provenance["generated_utc"],
        "created_from": created_from,
        "status": args.status,
        "missing_fields": missing,
        "provided_fields": sorted(fields),
        "unknown_set_fields": unknown,
        "profile_file": str(args.out),
        "notes": ("Missing fields carry TODO(no-data) markers in the profile; "
                  "fill them from evidence, never by guess."),
    }
    side_path = args.out.with_suffix(args.out.suffix + ".missing.json")
    if side_path.exists() and not args.force:
        print(f"error: sidecar exists: {side_path} (use --force)", file=sys.stderr)
        return 2
    side_path.write_text(json.dumps(sidecar, indent=2, ensure_ascii=False) + "\n",
                         encoding="utf-8")

    print(f"profile written: {args.out} (status: {args.status})")
    print(f"  provided: {len(fields)} field(s); missing: {len(missing)} → {missing or '—'}")
    print(f"  sidecar:  {side_path}")
    if args.status == "draft":
        print("  NOTE: draft is NOT flash-ready (default; enforced by the gate).")
    return 0


if __name__ == "__main__":
    from pathlib import Path as _gpd
    import sys as _gps
    _gd = _gpd(__file__).resolve().parent
    _gps.path[:0] = [str(_gd), str(_gd.parent)]
    from mb_gate import require_pin  # MotorBoy Studio personal-use gate
    require_pin()
    sys.exit(main())
