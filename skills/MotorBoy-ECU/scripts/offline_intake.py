#!/usr/bin/env python3
"""
ecu-file-intake + ecu-format-triage — offline, non-destructive file intake.

Reads source files strictly read-only, detects the format from actual
content (never from the extension alone), hashes every file (MD5 + SHA-256),
copies each file into a working directory (mirroring the source tree), and
writes a JSON manifest. Source files are never modified, renamed, moved, or
deleted. VCS internals (.git/.hg/.svn) are skipped.

Usage:
  python3 offline_intake.py SOURCE [SOURCE ...] --workspace DIR
                         [--manifest NAME] [--no-copy] [--report text|json]

Exit codes: 0 = success (flags may still be present), 1 = hard errors.
"""

from __future__ import annotations

import argparse
import codecs
import csv
import hashlib
import io
import json
import re
import shutil
import sys
from datetime import datetime, timezone
from pathlib import Path

TOOL = "offline_intake.py"
VERSION = "1.1.0"
SCHEMA = "motorboy-ecu/intake-manifest/1"
CHUNK = 1 << 20
FIRST_N = 16
MIN_HEX_CHARS = 16
SKIP_DIRS = frozenset({".git", ".hg", ".svn", "__pycache__"})

HEX_CHARS = frozenset(b"0123456789abcdefABCDEF")
HEX_WS = HEX_CHARS | frozenset(b" \t\r\n")

INTEL_LINE = re.compile(r"^:[0-9A-Fa-f]{10,}$")
SREC_LINE = re.compile(r"^S[0-9][0-9A-Fa-f]{6,}$")
TIMESTAMP = re.compile(r"\d{4}-\d{2}-\d{2}[ T]\d{2}:\d{2}|\b\d{2}:\d{2}:\d{2}\b")
LEVEL = re.compile(r"\b(?:INFO|WARNING|WARN|ERROR|DEBUG|CRITICAL)\b")
XML_ROOT = re.compile(r"<([A-Za-z_][A-Za-z0-9_:.-]*)")
HTML_ROOTS = frozenset({"html", "htm", "head", "body"})

# What each claimed extension implies (evidence only; content wins).
EXT_EXPECT = {
    ".bin": {"bin-raw"},
    ".hex": {"motorboy-hex", "intel-hex", "s-record"},
    ".s19": {"s-record"},
    ".srec": {"s-record"},
    ".s": {"s-record"},
    ".xdf": {"xdf-xml", "xdf-binary"},
    ".xml": {"ecu-xml", "xdf-xml"},
    ".csv": {"csv"},
    ".log": {"log-text"},
    ".pdf": {"pdf"},
}


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def md5_bytes(data: bytes) -> str:
    return hashlib.md5(data).hexdigest()


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        while True:
            chunk = f.read(CHUNK)
            if not chunk:
                break
            h.update(chunk)
    return h.hexdigest()


def _looks_texty(sample: bytes) -> bool:
    if not sample or b"\x00" in sample:
        return False
    # Incremental decode: an incomplete multibyte sequence at the sample
    # boundary is fine (final=False buffers it); invalid bytes mid-sample raise.
    try:
        codecs.getincrementaldecoder("utf-8")().decode(sample, final=False)
        return True
    except UnicodeDecodeError:
        printable = sum(1 for b in sample if 32 <= b <= 126 or b in (9, 10, 13))
        if printable / len(sample) >= 0.95:
            return True
    # Legacy Thai text (TIS-620/CP874): strict decode succeeds; random
    # firmware almost always hits the undefined 0x80-0x9F slots.
    try:
        sample.decode("cp874")
        return True
    except UnicodeDecodeError:
        return False


def _markup_head(data: bytes) -> bytes | None:
    """Return the stripped markup head if the file starts like XML/HTML."""
    head = data[:512]
    if head.startswith(b"\xef\xbb\xbf"):
        head = head[3:]
    head = head.lstrip(b" \t\r\n")
    if head.startswith(b"<?xml") or head.startswith(b"<!"):
        return head
    if head.startswith(b"<") and len(head) > 1 and head[1:2].isalpha():
        return head
    return None


def _detect_markup(data: bytes) -> tuple[str, str]:
    """XML-family detection that works for any encoding (e.g. Thai CP874 XDF)."""
    try:
        text = data.decode("utf-8")
        enc = "utf-8"
    except UnicodeDecodeError:
        text = data.decode("utf-8", errors="replace")
        enc = "non-utf8 bytes decoded with replacement (structure only)"
    stripped = text.lstrip("\ufeff \t\r\n")
    m = XML_ROOT.search(stripped)
    if m is None:
        return "text-other", "markup-like head but no root element found"
    root = m.group(1)
    if root.lower() in HTML_ROOTS or stripped.lower().startswith("<!doctype html"):
        return "text-other", "HTML document (not ECU XML)"
    if root.upper().startswith("XDF"):
        return "xdf-xml", f"XML root <{root}> (TunerPro XDF, {enc})"
    return "ecu-xml", f"XML root <{root}> ({enc})"


def _detect_text(data: bytes) -> tuple[str, str]:
    try:
        text = data.decode("utf-8")
    except UnicodeDecodeError:
        text = data.decode("latin-1")

    lines = [ln.strip() for ln in text.splitlines() if ln.strip()]

    # Intel HEX: every line is a `:LLAAAATT…CC` record.
    if lines and all(INTEL_LINE.match(ln) for ln in lines):
        return "intel-hex", f"all {len(lines)} lines match Intel HEX records"

    # Motorola S-record: every line is an `S<digit><hex>` record.
    if lines and all(SREC_LINE.match(ln) for ln in lines):
        return "s-record", f"all {len(lines)} lines match S-records"

    # MotorBoy custom ASCII-hex dump (NOT Intel HEX): whole file is hex+ws.
    body = data[3:] if data.startswith(b"\xef\xbb\xbf") else data
    if (
        len(body) >= MIN_HEX_CHARS
        and len(set(body) - HEX_WS) == 0
        and len(body.translate(None, b" \t\r\n")) % 2 == 0
    ):
        return "motorboy-hex", "full content is even-length ASCII hex (bytes.fromhex decodable)"

    # Logs: timestamps or level tokens across multiple lines.
    if len(lines) >= 2:
        ts = sum(1 for ln in lines if TIMESTAMP.search(ln))
        lv = sum(1 for ln in lines if LEVEL.search(ln))
        if ts >= 2:
            return "log-text", f"timestamps in {ts}/{len(lines)} lines"
        if lv >= 3:
            return "log-text", f"log level tokens in {lv}/{len(lines)} lines"

    # CSV: parse with the csv module (handles quotes, embedded commas, BOM).
    if len(lines) >= 2:
        try:
            rows = [r for r in csv.reader(io.StringIO(text)) if r]
        except csv.Error:
            rows = []
        if len(rows) >= 2 and len(rows[0]) >= 2 and all(len(r) == len(rows[0]) for r in rows):
            return "csv", f"csv module: {len(rows)} uniform rows x {len(rows[0])} fields"

    return "text-other", "text content matching no known structure"


def detect(data: bytes, claimed_ext: str) -> tuple[str, str]:
    """Content-based format detection. Returns (detected_type, basis)."""
    if not data:
        return "empty", "0 bytes"

    # Magic checks that must run before text/binary splitting.
    if data[:5] == b"%PDF-":
        return "pdf", "starts with %PDF magic"
    if data[:12] == b"Edit Log for" or b"created by TunerPro" in data[:256]:
        return "log-text", "TunerPro edit-log header (binary-safe magic check)"

    # Markup (XML/XDF/HTML) is recognized by its head regardless of encoding.
    if _markup_head(data) is not None:
        return _detect_markup(data)

    if _looks_texty(data[:8192]):
        return _detect_text(data)

    if claimed_ext == ".xdf":
        return "xdf-binary", "binary content with claimed .xdf extension (binary definition)"
    return "bin-raw", "binary content, no text structure"


def detect_flags(detected: str, claimed_ext: str) -> list[str]:
    flags: list[str] = []
    if detected == "empty":
        flags.append("empty-file")
        return flags  # no extension expectation applies to 0-byte files
    expected = EXT_EXPECT.get(claimed_ext)
    if expected and detected not in expected:
        flags.append("extension-mismatch")
    return flags


def iter_sources(sources: list[str]) -> list[tuple[Path, Path]]:
    """Expand sources to (file, workspace-relative-destination) pairs.

    Directory roots keep their name in the destination path so equal file
    names in different subdirectories never collide. VCS dirs are skipped.
    """
    out: list[tuple[Path, Path]] = []
    for src in sources:
        p = Path(src)
        if p.is_dir():
            for q in sorted(p.rglob("*")):
                if not q.is_file():
                    continue
                rel = q.relative_to(p)
                if any(part in SKIP_DIRS for part in rel.parts):
                    continue
                out.append((q, Path(p.name) / rel))
        elif p.is_file():
            out.append((p, Path(p.name)))
        else:
            raise FileNotFoundError(f"source not found: {src}")
    return out


def process_file(src: Path, dest_rel: Path, workspace: Path | None, do_copy: bool) -> dict:
    rec: dict = {
        "source": str(src.resolve()),
        "name": src.name,
        "claimed_ext": src.suffix.lower(),
        "status": "ok",
        "errors": [],
        "flags": [],
    }
    try:
        data = src.read_bytes()
    except OSError as e:
        rec["status"] = "error"
        rec["errors"].append(f"unreadable: {e}")
        return rec

    detected, basis = detect(data, rec["claimed_ext"])
    rec.update(
        detected_type=detected,
        detection_basis=basis,
        size=len(data),
        md5=md5_bytes(data),
        sha256=sha256_bytes(data),
        first_16_hex=data[:FIRST_N].hex(),
    )
    rec["flags"] = detect_flags(detected, rec["claimed_ext"])

    if not do_copy or workspace is None:
        rec["working_copy"] = None
        rec["copy_status"] = "not-requested"
        return rec

    dest = workspace / dest_rel
    try:
        same_path = dest.resolve() == src.resolve()
    except OSError:
        same_path = False

    if same_path:
        rec["working_copy"] = str(dest)
        rec["copy_status"] = "skipped-same-path"
        rec["flags"].append("workspace-is-source")
        return rec

    if dest.exists():
        try:
            dest_hash = sha256_file(dest)
        except OSError as e:
            rec["status"] = "error"
            rec["errors"].append(f"destination unreadable: {e}")
            return rec
        if dest_hash == rec["sha256"]:
            rec["working_copy"] = str(dest)
            rec["copy_status"] = "identical"
        else:
            rec["status"] = "error"
            rec["errors"].append(
                f"collision: {dest} exists with different sha256 "
                f"({dest_hash[:12]}… != {rec['sha256'][:12]}…) — not overwriting"
            )
        return rec

    try:
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(src, dest)
        if sha256_file(dest) != rec["sha256"]:
            dest.unlink(missing_ok=True)
            rec["status"] = "error"
            rec["errors"].append("copy verification failed (hash mismatch), copy removed")
            return rec
    except OSError as e:
        rec["status"] = "error"
        rec["errors"].append(f"copy failed: {e}")
        return rec

    rec["working_copy"] = str(dest)
    rec["copy_status"] = "copied"
    return rec


def build_manifest(sources: list[str], records: list[dict]) -> dict:
    by_type: dict[str, int] = {}
    for r in records:
        t = r.get("detected_type", "error")
        by_type[t] = by_type.get(t, 0) + 1
    errors = [
        {"source": r.get("source"), "errors": r.get("errors", [])}
        for r in records
        if r.get("status") != "ok"
    ]
    return {
        "schema": SCHEMA,
        "tool": TOOL,
        "tool_version": VERSION,
        "created_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "sources": [str(Path(s).resolve()) for s in sources],
        "files": records,
        "summary": {
            "total": len(records),
            "ok": sum(1 for r in records if r.get("status") == "ok"),
            "errors": len(errors),
            "by_type": dict(sorted(by_type.items())),
            "flagged": sum(1 for r in records if r.get("flags")),
        },
        "error_details": errors,
    }


def print_text_report(manifest: dict) -> None:
    print(f"{TOOL} v{VERSION} — {manifest['created_utc']}")
    print(f"{'STATUS':<7} {'TYPE':<14} {'SIZE':>10}  {'SHA256':<14} {'FLAGS':<22} NAME")
    for r in manifest["files"]:
        flags = ",".join(r.get("flags", [])) or "-"
        print(
            f"{r.get('status', '?'):<7} {r.get('detected_type', '-'):<14} "
            f"{r.get('size', 0):>10}  {r.get('sha256', '-')[:12]:<14} {flags:<22} {r.get('name')}"
        )
        for err in r.get("errors", []):
            print(f"        ! {err}")
    s = manifest["summary"]
    print(
        f"\nsummary: {s['total']} file(s), {s['ok']} ok, {s['errors']} error(s), "
        f"{s['flagged']} flagged — types: {s['by_type']}"
    )


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description="Offline non-destructive file intake + format triage")
    p.add_argument("sources", nargs="+", help="files or directories to intake")
    p.add_argument("--workspace", help="working directory for copies (required unless --no-copy)")
    p.add_argument("--manifest", default="manifest.json", help="manifest file name inside workspace")
    p.add_argument("--no-copy", action="store_true", help="detect + hash only, no working copies")
    p.add_argument("--report", choices=("text", "json"), default="text", help="stdout report format")
    args = p.parse_args(argv)

    if not args.no_copy and not args.workspace:
        p.error("--workspace is required unless --no-copy is given")

    try:
        files = iter_sources(args.sources)
    except FileNotFoundError as e:
        print(f"error: {e}", file=sys.stderr)
        return 1
    if not files:
        print("error: no files found in sources", file=sys.stderr)
        return 1

    # ws_root: where the manifest goes (any --workspace). copy_root: where
    # working copies go (only when copying is enabled).
    ws_root: Path | None = None
    if args.workspace:
        ws_root = Path(args.workspace)
        if ws_root.exists() and not ws_root.is_dir():
            print(f"error: workspace is not a directory: {ws_root}", file=sys.stderr)
            return 1
        ws_root.mkdir(parents=True, exist_ok=True)
    copy_root: Path | None = ws_root if not args.no_copy else None

    # The manifest itself must never land on top of a source file.
    manifest_path = (ws_root / args.manifest) if ws_root else None
    if manifest_path is not None:
        src_resolved = {str(f.resolve()) for f, _ in files}
        if str(manifest_path.resolve()) in src_resolved:
            print(f"error: manifest path collides with a source file: {manifest_path}", file=sys.stderr)
            return 1

    records = [process_file(f, rel, copy_root, copy_root is not None) for f, rel in files]
    manifest = build_manifest(args.sources, records)

    if manifest_path is not None:
        manifest_path.parent.mkdir(parents=True, exist_ok=True)
        manifest_path.write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    if args.report == "json":
        print(json.dumps(manifest, indent=2, ensure_ascii=False))
    else:
        print_text_report(manifest)
        if manifest_path is not None:
            print(f"manifest: {manifest_path}")

    return 1 if manifest["summary"]["errors"] else 0


if __name__ == "__main__":
    from pathlib import Path as _gpd
    import sys as _gps
    _gd = _gpd(__file__).resolve().parent
    _gps.path[:0] = [str(_gd), str(_gd.parent)]
    from mb_gate import require_pin  # MotorBoy Studio personal-use gate
    require_pin()
    sys.exit(main())
