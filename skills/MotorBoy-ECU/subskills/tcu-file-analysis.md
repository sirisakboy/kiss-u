# tcu-file-analysis

> Batch 1 (offline file work) · Parent skill: MotorBoy-ECU · Contract: `references/offline-workflow.md`

**TCU work is a separate track from ECU work.** Formats, tables, address
maps, markers, checksums, and protocols may differ — ECU knowledge is not
transferred to TCU files without TCU-specific verification.

**Mode:** offline · **Inputs:** read-only TCU files · **Outputs:** TCU-labeled intake records; analysis only with TCU definitions

## Shared vs TCU-specific

| Step | Shared with ECU? | Note |
|------|------------------|------|
| `ecu-file-intake` (hash, manifest, working copy) | yes | identical rules; originals untouched |
| `ecu-format-triage` (content detection) | yes | detection classes are format-level, domain-neutral |
| identity / evidence records | yes | but `field` records get `"domain": "tcu"` |
| map extraction, markers, checksum offsets, XDF assumptions | **no** | require TCU-specific definitions/protocol docs |
| `ecu-map-extract` / `ecu-checksum-validate` procedure | shape only | run with **TCU** definitions and TCU references, never ECU ones |

## Procedure

1. Intake + triage as usual; tag every manifest record and evidence record
   with `"domain": "tcu"`.
2. Search for TCU-specific material: definition files (TCU XDF/CSV),
   protocol notes, checksum references, known-good TCU images.
3. **Definitions found** → run the normal review → extract → validate chain,
   using only TCU definitions and TCU test vectors.
4. **Definitions missing** → stop at intake. Deliverable is the manifest +
   an explicit gap list ("no TCU definition for this ROM"), not guessed maps.

## Hard stop conditions

- applying ECU marker offsets (e.g. `PARFW`, `xAzF`), ECU size clusters, or
  ECU checksum offsets to a TCU file → forbidden without TCU verification;
- running `map_detector.py` heuristics on TCU data and presenting hits as
  TCU maps → forbidden (candidates at most, labeled TCU-candidates);
- request to "assume it's like the ECU" → refuse, list what TCU evidence is
  missing.

## Outputs

- intake manifest with `domain: tcu` records;
- when definitions exist: review/extraction/diff reports under `out/tcu/`,
  provenance stamps citing TCU sources only;
- when definitions do not exist: gap report (what is needed to proceed).

## Never

- Never mix TCU and ECU files in one analysis batch without separate
  manifest sections.
- Never reuse an ECU compatibility verdict for a TCU file
  (`subskills/ecu-profile-evidence.md` verdicts are domain-scoped).

## Related

Upstream: `subskills/ecu-file-intake.md`, `subskills/ecu-format-triage.md`.
Chain reused with TCU data: `ecu-xdf-convert-review` → `ecu-map-extract` →
`ecu-checksum-validate`.
