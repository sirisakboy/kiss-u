# ecu-xdf-convert-review

> Batch 1 (offline file work) · Parent skill: MotorBoy-ECU · Contract: `references/offline-workflow.md`

Review XDF definition sets that were converted or exported by **TunerPro RT**.
The review validates the conversion result; it never edits the definition in
place and never reverse-engineers unknown binary formats by guessing.

**Mode:** offline · **Inputs:** read-only working copies · **Outputs:** review report + reviewed copy (new file)

## When to use

- After a definition file was produced/converted by TunerPro RT (XML export,
  round-trip save, merge output from `scripts/xdf/xdf_merge.py`).
- When a `.xdf`-claimed file turns out to be binary (`xdf-binary` triage).

## Tool

```bash
python3 scripts/offline_xdf_review.py DEF.xdf [--bin ROM.bin] \
    [--inventory inv.json] [--baseline prev.json] [--out report.md] [--json]
```

Verdicts map to exit codes: `0` pass · `3` pass-with-warnings · `1` fail ·
`2` refused (binary/non-XML definition). `--inventory` writes a table
inventory; `--baseline` diffs against a previous one (added/removed/changed).

## Review Checklist (XML sets)

1. **Well-formed XML**, root tag `XDF`; header fields present (description,
   version if the tool emits them).
2. **Per table:** address is a valid offset; `rows × cols × cell size` fits
   the ROM size; no unintended overlap with other tables; byte order stated
   or inferable from the definition (record which).
3. **Scale / offset / unit present** per table — missing ones are listed as
   warnings (`TODO(no-data)`), never filled in by guess.
4. **Table inventory diff** vs a previous set, when supplied: added / removed /
   renamed tables, changed addresses or dimensions.
5. **ROM-size consistency:** definition's declared file size matches the
   working copy's size (mismatch → fail).

## Verdicts

| Verdict | Meaning |
|---------|---------|
| `pass` | structure + addresses + dimensions all verified |
| `pass-with-warnings` | usable, but listed fields missing (scale/unit/…) |
| `fail` | malformed XML, out-of-range address, size mismatch |

## Binary / unknown definitions — hard rule

`xdf-binary` or any unknown binary definition format:
**do not write a programmatic converter and do not guess the layout.**
Export the definition from TunerPro RT (definition → XML export), then run
this review on the exported XML. The export itself is recorded as evidence
(tool, version, date) in the report.

## Outputs

- Review report (markdown) under `out/`, with provenance stamp
  (input path + sha256, XDF path + sha256, tool versions).
- Optional reviewed copy: a NEW file; the source XDF is never modified.

## Hard stop conditions

- XML not well-formed or root is not `XDF` → stop, report parser error location;
- address/dimension out of ROM range → `fail`, do not proceed to extraction;
- binary definition without a TunerPro RT export available → stop and ask.

## Never

- Never edit the original/working XDF in place to "fix" it.
- Never infer scale, unit, or byte order that the definition does not state.

## Related

Feeds: `subskills/ecu-map-extract.md` (extraction requires a passing review),
`subskills/ecu-profile-author.md` (marking missing fields).
