# ecu-profile-author

> Batch 1 (offline file work) · Parent skill: MotorBoy-ECU · Contract: `references/offline-workflow.md`

Author **partial** XML / CSV / profile structures when data is incomplete —
while marking every field that has no data, and never labeling a from-scratch
file as flash-ready.

**Mode:** offline · **Inputs:** existing evidence + working copies (read-only) · **Outputs:** NEW profile files with explicit missing-field markers

## When to use

- Building a new ECU/TCU profile skeleton, a definition stub, or a
  migration of existing data into XML/CSV — where some fields are known and
  others are not yet.

## Tool

```bash
python3 scripts/offline_profile.py scaffold --out profile.xml [--from SRC] \
    [--set field=value ...] [--csv] [--status draft|flash-ready] \
    [--checksum-report R] [--evidence-report R]
```

Missing fields get `TODO(no-data)` markers in the body plus a
`*.missing.json` sidecar; `--status flash-ready` is refused (exit 2) unless
`--from` is given, no required field is missing, and both reports prove
`valid` + `compatible`.

## Rules

1. **Missing fields are marked, not omitted and not invented.**
   - XML: `<rom_id><!-- TODO(no-data): not present in source image --></rom_id>`
     (or attribute `status="TODO(no-data)"` when the schema forbids comments)
   - CSV: value `TODO(no-data)` in the cell
   - sidecar JSON: `missing_fields: ["rom_id", "checksum_offset", …]`
2. **Provenance header required** in every file:
   `created_from: none-from-scratch | <path> sha256=<hex>`, tool + version + UTC date.
3. **Facts come from evidence records** (`subskills/ecu-profile-evidence.md`);
   each populated field cites its record ID in the sidecar.
4. **Partial ≠ verified.** A file authored here starts with status
   `draft`, regardless of how complete it looks.

## Flash-Ready Label — hard rule

`flash-ready` may be applied **only** when ALL of:

- checksum validated under `subskills/ecu-checksum-validate.md`
  (all four preconditions + test vector), **and**
- identity evidence reached verdict `compatible`
  (`subskills/ecu-profile-evidence.md`), **and**
- no `TODO(no-data)` markers remain in required fields.

Anything created from zero (no source image) is **never** flash-ready, no
matter how complete — state `status: draft-from-scratch` instead.

## Outputs

- New profile files (`profile.xml`, `profile.csv`) + sidecar
  `profile.missing.json` under `out/`, with provenance header.

## Hard stop conditions

- schema/required-field list unknown → author with markers anyway, flag the
  unknown schema, do not pretend completeness;
- request to drop markers "to make it look finished" → refuse;
- request to stamp `flash-ready` without the three conditions → refuse.

## Never

- Never copy values from memory/assumption into a profile field.
- Never overwrite an existing profile — author a new versioned file
  (`profile.v2.xml`) instead.

## Related

Evidence: `subskills/ecu-profile-evidence.md`. Definition review for XML
outputs: `subskills/ecu-xdf-convert-review.md`. Labeling gate:
`subskills/ecu-checksum-validate.md`.
