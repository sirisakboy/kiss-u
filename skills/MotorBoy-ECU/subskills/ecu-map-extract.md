# ecu-map-extract

> Batch 1 (offline file work) · Parent skill: MotorBoy-ECU · Contract: `references/offline-workflow.md`

Extract calibration tables **only** from verified definitions, and export CSV
with full provenance: address, dimensions, scale, unit, and where every value
came from.

**Mode:** offline · **Inputs:** read-only working copy + verified XDF/definition · **Outputs:** CSV/JSON under `out/`

## Preconditions (all required)

1. The definition passed `subskills/ecu-xdf-convert-review.md`
   (`pass` or `pass-with-warnings`; warnings are listed in the export header).
2. Working copy size matches the definition's declared ROM size.
3. Each table states address, rows, cell size, byte order, scale, offset,
   unit — anything absent is exported as `unknown`, never invented.

Without these: **stop**. Heuristic detections (`map_detector.py` fuel /
ignition / VE hits) are **candidates only** — they may be reported as
"candidate region at 0x…" but never as extracted maps.

## Tool

```bash
python3 scripts/offline_map_extract.py --xdf DEF.xdf --bin ROM.bin --out DIR \
    [--table SUBSTR] [--rom-id ID] [--force]
```

Enforces both preconditions itself (parse + review must not fail), extracts
every table to a long-format CSV (address, dims, raw+scaled values, scale,
offset, unit, axis labels, full provenance columns) plus an
`extract-manifest.json` sidecar.

## Procedure

1. Load the reviewed definition + the working copy (read-only).
2. Per table: read `rows × cols` cells at the stated address; apply the
   stated byte order; keep raw values alongside scaled values.
3. Sanity check: raw value ranges plausible for the type (u8/u16/s16); a
   table whose read overruns the file → `fail`, stop for that table.
4. Export CSV + JSON sidecar with the provenance stamp.

## CSV Columns (required)

| Column | Example |
|--------|---------|
| `table_name` | Fuel MAP |
| `rom_id` | (from evidence records, or `unknown`) |
| `address` | `0x1A2B0` (hex, definition-stated) |
| `rows` × `cols` | `16 × 16` |
| `cell_type` / `byte_order` | `u8` / `u16-be` |
| `raw_value` | `187` |
| `scaled_value` | `18.7` |
| `scale` / `offset` | `0.1` / `0` (or `unknown`) |
| `unit` | `ms` / `deg` / `unknown` |
| `source_file` + `source_sha256` | working copy identity |
| `definition_file` + `definition_sha256` | XDF identity |
| `tool` + `tool_version` + `extracted_utc` | stamp |

## Outputs

- `<table>.csv` and `<table>.json` under `out/` — new files only.
- Extraction summary listing per-table verdicts (`extracted` / `failed` /
  `skipped-unverified`).

## Hard stop conditions

- definition not reviewed or `fail` verdict → no extraction;
- missing scale/unit → export raw with `unknown` markers, or stop if the
  caller requires scaled values;
- address + size overruns the file → stop for that table;
- request to "guess a plausible scale/unit" → refuse.

## Never

- Never write into the source binary or the definition file.
- Never present heuristic candidates as extracted, verified maps.

## Related

Upstream: `subskills/ecu-xdf-convert-review.md`. Compare exports:
`subskills/ecu-diff-review.md`. Identity of the ROM: `subskills/ecu-profile-evidence.md`.
