#!/usr/bin/env python3
"""
ecu-profile-evidence — separate evidence records for ROM-ID / part number /
ECM ID, and compatibility verdicts computed from independent observations.

A string match alone is always `candidate`, never `compatible`.
Filename hints never count as evidence.

Usage:
  offline_evidence.py add --store S.json --field FIELD --value VAL
                          --source FILE [--offset 0xE4] --method TEXT
                          [--excerpt TEXT] [--source-kind content|filename]
                          [--domain ecu|tcu] [--note TEXT]
  offline_evidence.py list --store S.json
  offline_evidence.py verdict --store S.json [--field FIELD] [--reference CITATION]

Exit codes (verdict): 0 = compatible, 3 = candidate, 1 = not-compatible/
undetermined, 2 = usage error.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

TOOL = "offline_evidence.py"
VERSION = "1.0.0"
SCHEMA = "motorboy-ecu/evidence-store/1"
REGION = 256  # byte region size used for independence grouping


def _load(store: Path) -> dict:
    if store.exists():
        data = json.loads(store.read_text(encoding="utf-8"))
        if data.get("schema") != SCHEMA:
            raise ValueError(f"unknown store schema: {data.get('schema')}")
        return data
    return {"schema": SCHEMA, "tool": TOOL, "tool_version": VERSION,
            "created_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "records": []}


def _save(store: Path, data: dict) -> None:
    store.parent.mkdir(parents=True, exist_ok=True)
    store.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n",
                     encoding="utf-8")


def _sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _parse_offset(v: str) -> int:
    return int(v, 16) if v.lower().startswith("0x") else int(v)


def cmd_add(args: argparse.Namespace) -> int:
    try:
        store = _load(args.store)
    except (ValueError, json.JSONDecodeError) as e:
        print(f"error: {e}", file=sys.stderr)
        return 2

    src = Path(args.source)
    kind = args.source_kind
    if kind == "content":
        if not src.is_file():
            print(f"error: not a file: {src}", file=sys.stderr)
            return 2
        sha = _sha256(src)
    else:
        sha = None  # filename hint: identity of the name only

    offset = _parse_offset(args.offset) if args.offset else None
    rec = {
        "id": len(store["records"]) + 1,
        "field": args.field,
        "value": args.value,
        "source": str(src),
        "source_sha256": sha,
        "source_kind": kind,
        "offset": offset,
        "offset_hex": hex(offset) if offset is not None else None,
        "method": args.method,
        "excerpt": args.excerpt,
        "domain": args.domain,
        "note": args.note,
        "observed_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
    }
    store["records"].append(rec)
    _save(args.store, store)
    counted = kind == "content"
    print(f"record #{rec['id']} added → {args.store} "
          f"({'counts as evidence' if counted else 'HINT ONLY — never counts'})")
    return 0


def cmd_list(args: argparse.Namespace) -> int:
    store = _load(args.store)
    if not store["records"]:
        print("(empty store)")
        return 0
    print(f"{'#':>3} {'FIELD':<14} {'VALUE':<22} {'KIND':<9} {'DOMAIN':<5} OFFSET   SOURCE")
    for r in store["records"]:
        off = r.get("offset_hex") or "—"
        src = Path(r["source"]).name
        print(f"{r['id']:>3} {r['field']:<14} {str(r['value'])[:22]:<22} "
              f"{r['source_kind']:<9} {r['domain']:<5} {off:<8} {src}")
    return 0


def _verdict_group(records: list[dict], reference: str | None) -> tuple[str, str]:
    content = [r for r in records if r["source_kind"] == "content"]
    hints = [r for r in records if r["source_kind"] == "filename"]
    if not content:
        return "undetermined", f"only {len(hints)} filename hint(s) — hints never count"

    # One observation per (source hash, 256-byte region).
    obs: dict[tuple, dict] = {}
    for r in content:
        key = (r.get("source_sha256"),
               (r.get("offset") or 0) // REGION if r.get("offset") is not None else None)
        obs.setdefault(key, {"values": set(), "records": []})
        obs[key]["values"].add(r["value"])
        obs[key]["records"].append(r)

    values = set()
    for o in obs.values():
        values |= o["values"]

    if len(values) > 1:
        return "not-compatible", (
            "independent observations disagree: "
            + "; ".join(f"{v!r}×{sum(1 for o in obs.values() if v in o['values'])}"
                        for v in sorted(values))
        )

    value = next(iter(values))
    if len(obs) < 2:
        return "candidate", (
            f"all {len(content)} record(s) come from one observation "
            f"(value {value!r}) — need ≥2 independent observations"
        )
    if not reference:
        return "candidate", (
            f"{len(obs)} independent observations agree on {value!r}, "
            "but no --reference citation given"
        )
    return "compatible", (
        f"{len(obs)} independent observations agree on {value!r}; reference: {reference}"
    )


def cmd_verdict(args: argparse.Namespace) -> int:
    store = _load(args.store)
    fields: list[str]
    if args.field:
        fields = [args.field]
    else:
        fields = sorted({r["field"] for r in store["records"]})
        if not fields:
            print("undetermined: store is empty")
            return 1

    results = {}
    worst = "compatible"
    order = {"compatible": 0, "candidate": 1, "undetermined": 1, "not-compatible": 2}
    print(f"{'FIELD':<14} {'VERDICT':<16} REASON")
    for f in fields:
        recs = [r for r in store["records"]
                if r["field"] == f and r["domain"] == args.domain]
        if not recs:
            verdict, reason = "undetermined", f"no records for domain={args.domain}"
        else:
            verdict, reason = _verdict_group(recs, args.reference)
        results[f] = {"verdict": verdict, "reason": reason}
        print(f"{f:<14} {verdict:<16} {reason}")
        if order[verdict] > order[worst]:
            worst = verdict

    if args.out:
        out = Path(args.out)
        if out.exists() and not args.force:
            print(f"error: exists: {out} (use --force)", file=sys.stderr)
            return 2
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps({
            "tool": TOOL, "tool_version": VERSION,
            "generated_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "domain": args.domain,
            "reference": args.reference,
            "overall": worst,
            "fields": results,
            "store": str(args.store.resolve()),
        }, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        print(f"verdict report → {args.out}")

    return {"compatible": 0, "candidate": 3, "undetermined": 1, "not-compatible": 1}[worst]


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description="Evidence records + compatibility verdicts (read-only sources)")
    sub = p.add_subparsers(dest="cmd", required=True)

    a = sub.add_parser("add", help="append one evidence record")
    a.add_argument("--store", type=Path, required=True)
    a.add_argument("--field", required=True, help="rom-id | part-number | ecm-id | other")
    a.add_argument("--value", required=True)
    a.add_argument("--source", required=True, help="file the value was extracted from")
    a.add_argument("--offset", default=None, help="byte offset (hex 0x.. or dec)")
    a.add_argument("--method", required=True, help="how it was extracted")
    a.add_argument("--excerpt", default=None, help="raw surrounding bytes/text")
    a.add_argument("--source-kind", choices=("content", "filename"), default="content")
    a.add_argument("--domain", choices=("ecu", "tcu"), default="ecu")
    a.add_argument("--note", default=None)
    a.set_defaults(func=cmd_add)

    l = sub.add_parser("list", help="list records")
    l.add_argument("--store", type=Path, required=True)
    l.set_defaults(func=cmd_list)

    v = sub.add_parser("verdict", help="compute compatibility verdicts")
    v.add_argument("--store", type=Path, required=True)
    v.add_argument("--field", default=None)
    v.add_argument("--reference", default=None,
                   help="citable reference required for a 'compatible' verdict")
    v.add_argument("--domain", choices=("ecu", "tcu"), default="ecu")
    v.add_argument("--out", type=Path, default=None)
    v.add_argument("--force", action="store_true")
    v.set_defaults(func=cmd_verdict)

    args = p.parse_args(argv)
    try:
        return args.func(args)
    except FileNotFoundError as e:
        print(f"error: {e}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    from pathlib import Path as _gpd
    import sys as _gps
    _gd = _gpd(__file__).resolve().parent
    _gps.path[:0] = [str(_gd), str(_gd.parent)]
    from mb_gate import require_pin  # MotorBoy Studio personal-use gate
    require_pin()
    sys.exit(main())
