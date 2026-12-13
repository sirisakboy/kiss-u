# ecu-file-intake

> Batch 1 (offline file work) · Parent skill: MotorBoy-ECU · Contract: `references/offline-workflow.md`

Detect the real type of each incoming file **from its content**, hash it,
record it in a manifest, and create a byte-identical working copy. Every later
sub-skill operates on the working copy; originals are never touched.

**Mode:** offline · **Inputs:** read-only · **Outputs:** workspace directory + `manifest.json`

## When to use

- First step for any new file (single file or recursive directory scan),
  before any analysis of any kind.

## Procedure

1. Enumerate sources. Record absolute path, size, claimed extension
   (stored as `claimed_ext` — evidence only).
2. Open read-only; detect format from content (rules in
   `subskills/ecu-format-triage.md`).
3. Hash the full content: MD5 + SHA-256; capture first 16 bytes
   (`first_16_hex`).
4. Copy into `<workspace>/<root-name>/<relative path>` (the source tree is
   mirrored, so equal file names in different subdirectories never collide;
   VCS internals `.git`/`.hg`/`.svn` are skipped):
   - destination exists, same hash → reuse (`copy_status: identical`);
   - destination exists, different hash → **collision: stop for that file**,
     report both hashes, never overwrite;
   - destination resolves to the source itself → `skipped-same-path`, warn.
5. Re-hash the copy; it must equal the source hash. On mismatch, delete the
   copy and report an error.
6. Write `manifest.json` (schema `motorboy-ecu/intake-manifest/1`) and print
   the summary table.

## Tool

```bash
python3 scripts/offline_intake.py SOURCE [SOURCE ...] \
    --workspace work/intake --manifest manifest.json [--report text|json] [--no-copy]
```

## Outputs

| Artifact | Content |
|----------|---------|
| `work/intake/<name>` | byte-identical working copies |
| `work/intake/manifest.json` | per-file type, detection basis, sizes, hashes, copy status, flags |

## Hard stop conditions

- source unreadable, or 0 bytes (flagged `empty-file`, no analysis);
- destination collision with a different hash;
- copy verification hash mismatch;
- any request to write, rename, or "clean up" a source path → refuse and report.

## Never

- Never modify, rename, move, or delete an original — including conversions
  and checksum fixes.
- Never trust the extension: mismatches are flagged, not "corrected" by renaming.

## Related

Next: `subskills/ecu-format-triage.md` (routing). Evidence rules: `subskills/ecu-profile-evidence.md`.
