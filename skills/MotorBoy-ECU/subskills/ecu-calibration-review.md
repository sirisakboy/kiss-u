# ecu-calibration-review

> Batch 1 (offline file work) · Parent skill: MotorBoy-ECU · Contract: `references/offline-workflow.md`

Review a tuning proposal against **the data available and the scope that was
stated** — never adjust values by guesswork, and never silently widen scope.

**Mode:** offline · **Inputs:** read-only proposal + evidence files · **Outputs:** review report with per-change verdicts

## Inputs

1. **Proposal:** a list of intended changes (table, cells/range, old → new,
   claimed effect) — CSV, diff report, or annotated list.
2. **Evidence:** logs, dyno/AFR readings, knock data, map exports
   (`subskills/ecu-map-extract.md`) — all with provenance stamps.
3. **Stated scope:** what the tune is allowed to touch (e.g. "fuel mid-range
   only, ±5%, no ignition, no limits").

Missing evidence or missing scope → review is capped at `unverifiable`;
do not proceed as if they existed.

## Per-Change Checklist

For every proposed cell/range change:

| Check | Pass requires |
|-------|---------------|
| Traceable | a specific evidence record (file + hash + offset/time) supports the direction and rough magnitude |
| In scope | change lies inside the stated scope (table + region + magnitude) |
| Units/scale correct | proposal's units match the definition's scale/unit (not the sender's shorthand) |
| Safe regions untouched | limiters, cold-start, rev/fuel-cut, security/immunity regions unchanged unless explicitly in scope |
| Consistency | no contradiction with other accepted changes in the same proposal |

## Verdicts (per change)

- `supported` — evidence + scope + units all pass → may be applied (by a
  separate, explicit step, writing to a NEW derived file);
- `unsupported` — no evidence or evidence points the other way → keep old value;
- `out-of-scope` — may be fine data-wise but outside the stated scope →
  report, do not apply;
- `unverifiable` — evidence/scope/units missing → report what is missing.

## Outputs

- `calibration-review.md` under `out/`: summary counts, per-change table
  (change, verdict, evidence record IDs, notes), provenance stamp.
- Nothing is applied automatically. Application is a separate user request
  producing a NEW derived image, followed by `ecu-diff-review`.

## Hard stop conditions

- proposal without evidence → all changes `unverifiable`, stop;
- changes touching out-of-scope regions → flag, do not apply;
- request to invent intermediate values, "smooth" a table, or extrapolate
  beyond data → refuse and say why.

## Never

- Never adjust a value because it "looks wrong" or "should be rounder".
- Never apply a proposal to the working copy in place.

## Related

Evidence records: `subskills/ecu-profile-evidence.md`. Applying + verifying
changes: `subskills/ecu-diff-review.md`. Precondition data: `subskills/ecu-map-extract.md`.
