# ecu-checksum-validate

> Batch 1 (offline file work) · Parent skill: MotorBoy-ECU · Contract: `references/offline-workflow.md`

Verify — and only when fully specified, repair — checksums. **When the
algorithm is unknown, the correct action is to stop and say so.**

**Mode:** offline · **Inputs:** read-only working copies · **Outputs:** validation report; repaired files only as NEW files

## Preconditions (ALL required before any repair)

| # | Precondition | Acceptable evidence |
|---|--------------|---------------------|
| 1 | Algorithm identified | named variant (e.g. sum-16-mod, CRC-32/ISO-HDLC, XOR-8) with polynomial/init/xorout if CRC |
| 2 | Offset + length range known | absolute offset/length, or "range: 0x3FFF8–0x3FFFF" from a definition or datasheet |
| 3 | Reference source cited | datasheet app-note, known-good file, or vendor definition |
| 4 | Test vector passes | at least one known input→checksum pair reproduces with your implementation |

## Tool

```bash
python3 scripts/offline_checksum.py FILE --algorithm sum8|sum16|sum32|xor8|crc8|crc16|crc32 \
    --offset 0x0 --length N --reference "cited source" \
    --test-input HEXBYTES --test-expected VAL \
    (--expect VAL | --stored-offset 0xS --stored-order be|le) \
    [--repair OUT.bin] [--out report.md]
```

The tool **is** the gate: any missing precondition → verdict `unknown`,
exit 2, no repair. The test vector is verified before the implementation is
trusted; repairs write a new file and re-verify.

## Procedure

1. **Verify:** compute over the stated range on the working copy; compare
   against the stored checksum and the reference expectations.
2. **Report:** algorithm, range, expected vs computed, verdict
   `valid` / `invalid` / `unknown`, plus preconditions 1–4 as citations.
3. **Repair (only if verdict is `invalid` AND all four preconditions hold):**
   write the corrected image as a NEW file (e.g. `name.fixed.bin`), then
   re-verify the new file and diff it against the original with
   `subskills/ecu-diff-review.md` (expected: exactly the checksum field bytes
   changed).
4. If any precondition is missing → verdict `unknown`, **stop**. No repair.

## Interpreting the existing tool matrix

`ecu_analyzer.py` runs a 9-algorithm matrix (sum-mod-256/16/32, XOR-8,
CRC-8/16/32) at file tail and at `--checksum-offset`. Those hits are
**candidates for precondition 1** — a matrix hit alone is not validation and
never authorizes a repair until a reference + test vector confirm it.

## Outputs

- `checksum-report.md` under `out/` with the provenance stamp and the four
  precondition citations;
- optional `*.fixed.bin` (new file) + diff report when repaired.

## Hard stop conditions

- algorithm/offset/reference/test-vector any missing → verdict `unknown`,
  stop, report what is missing;
- multiple algorithms match with no way to disambiguate → stop, ask;
- request to "fix it with whatever matches" → refuse.

## Never

- Never write repaired bytes over the working copy or the original — repairs
  are new files, always diffed.
- Never claim `valid` based on a matrix hit or on the tail simply being fill
  bytes (`0xFF`/`0xAA`).

## Related

Evidence for precondition 3–4: `subskills/ecu-profile-evidence.md`.
Post-repair comparison: `subskills/ecu-diff-review.md`.
