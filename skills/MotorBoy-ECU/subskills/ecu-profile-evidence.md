# ecu-profile-evidence

> Batch 1 (offline file work) · Parent skill: MotorBoy-ECU · Contract: `references/offline-workflow.md`

Link **ROM-ID**, **part number**, and **ECM ID** as separate evidence records.
Compatibility is a conclusion drawn from multiple independent records — never
from text strings matching each other.

**Mode:** offline · **Inputs:** read-only working copies · **Outputs:** evidence records (JSON/markdown), compatibility verdict with citations

## Evidence Record (one per fact)

```json
{
  "field": "rom-id | part-number | ecm-id | other",
  "value": "raw extracted string or bytes",
  "source_file": "/abs/path",
  "source_sha256": "<hex>",
  "offset_or_field": "0x00E4 or xml:path",
  "extraction_method": "ecu_analyzer.py --compact | manual hexdump | xml xpath",
  "observed_utc": "ISO-8601",
  "raw_excerpt": "surrounding bytes/line as found"
}
```

Rules:

1. **One record per fact per source.** Never merge ROM-ID + part number +
   ECM ID into a single combined claim.
2. **Keep the raw excerpt.** A value without its excerpt and offset is not
   evidence.
3. **Independent sources count, repeated strings do not.** Two values from
   the same byte region (or a filename) are one observation, not two.

## Tool

```bash
python3 scripts/offline_evidence.py add --store evidence.json --field rom-id \
    --value VAL --source FILE --offset 0xE4 --method "extract description"
python3 scripts/offline_evidence.py list --store evidence.json
python3 scripts/offline_evidence.py verdict --store evidence.json \
    --reference "citable source" [--out verdict.json]
```

Independence is computed automatically: one observation per
(source sha256, 256-byte region); `--source-kind filename` records are
stored as hints and never counted. Exit codes: `0` compatible · `3`
candidate · `1` not-compatible/undetermined.

## Compatibility Verdicts

| Verdict | Requirement |
|---------|-------------|
| `compatible` | ≥2 **independent** evidence classes agree (e.g. ROM-ID from image content + part number from a different region/file) **and** a citable reference source |
| `candidate` | strings match but all matches come from one region/filename, or only one evidence class exists |
| `not-compatible` | independent evidence classes disagree |
| `undetermined` | evidence missing → stays missing, no verdict |

**A string match alone is always `candidate`, never `compatible`.**
Filenames, directory names, and chat text are hints, not evidence.

## Outputs

- Evidence table (JSON + human-readable markdown) under `out/`, with the
  provenance stamp; verdicts reference record IDs, not vibes.
- Unknown fields stay unknown: record them as `missing`, do not fill.

## Hard stop conditions

- only one evidence class available → verdict capped at `candidate`;
- extraction method unclear (can't say where a value came from) → discard the
  value, re-extract or stop;
- request to "just mark it compatible" without independent evidence → refuse.

## Never

- Never write compatibility into a profile as fact unless the verdict is
  `compatible` under the table above.
- Never delete contradictory evidence to make records agree.

## Related

Feeds: `subskills/ecu-profile-author.md` (profile fields + missing markers),
`subskills/ecu-map-extract.md` (provenance stamps).
