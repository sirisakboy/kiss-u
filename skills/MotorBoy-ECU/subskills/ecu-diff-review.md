# ecu-diff-review

> Batch 1 (offline file work) · Parent skill: MotorBoy-ECU · Contract: `references/offline-workflow.md`

Compare two files (before/after) or two CSV tables and produce a report —
**all inputs read-only, all outputs new files.**

**Mode:** offline · **Inputs:** read-only · **Outputs:** diff report (markdown) + optional derived files

## When to use

- Reviewing what changed between two firmware images, two XDF exports, or two
  table CSVs (e.g. before/after a tuning proposal or a conversion).
- Verifying that a tool's output differs from its input only where expected.

## Procedure

1. Hash both inputs (MD5 + SHA-256) and record sizes — the report is bound
   to these hashes, so it can be trusted later as evidence.
2. **Byte diff** (binary inputs):
   - identical? first differing offset;
   - common prefix / suffix lengths;
   - number of differing bytes and coalesced changed ranges (offset + length);
   - size delta (added/removed tail) when lengths differ;
   - hexdump of the first differing region (first 32 bytes each side).
3. **Table diff** (`--csv` inputs): shape comparison (rows × cols), then
   cell-level old → new → delta list, plus counts of changed/added/removed
   cells and rows.
4. Write the report to a NEW file (`--out`) or stdout; include the
   provenance stamp (tool, UTC time, both input hashes).

## Tool

```bash
python3 scripts/offline_diff.py OLD NEW [--out work/out/diff.md] [--force] [--csv]
```

## Outputs

- `diff-report.md` under `out/` (or stdout): verdict `identical` /
  `differs`, then byte or table sections.
- If the user asks to *apply* the changes: produce a **derived new file**
  (recorded in the manifest as derived-from both inputs) — never an
  in-place patch of either input.

## Hard stop conditions

- `--out` resolves to either input path → refuse (that would overwrite an
  original), even with `--force`;
- inputs unreadable or empty → stop with the error;
- CSV rows inconsistent beyond parsing (ragged rows) → report and stop the
  table-diff branch.

## Never

- Never modify, normalize, or "tidy" either input before comparing.
- Never overwrite an existing report without `--force` (reports are new
  files too; collisions are reported, not silently clobbered).

## Related

Upstream: `subskills/ecu-file-intake.md`. Typical inputs come from
`subskills/ecu-map-extract.md` (CSV exports) and `subskills/ecu-checksum-validate.md`
(repaired vs original).
