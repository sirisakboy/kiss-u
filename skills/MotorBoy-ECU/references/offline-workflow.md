# Offline File Workflow — Non-Destructive Contract

Shared rules for all Batch-1 sub-skills (`subskills/*.md`) in MotorBoy-ECU.
Everything in this batch is **offline**: no hardware, no network, no ECU/K-Line access.

## Golden Rules

1. **Source files are read-only.** Never modify, rename, move, or delete an
   original — including "temporary" edits, in-place checksum fixes, and
   format conversions.
2. **All analysis runs on a working copy** inside a workspace directory
   created by `scripts/offline_intake.py`.
3. **Every produced artifact** (report, CSV export, repaired file, profile)
   is a NEW file, recorded in the manifest with its own hash.
4. **Detection comes from content, not from the file name.** The claimed
   extension is stored as evidence (`claimed_ext`) and may be flagged
   `extension-mismatch`; it never drives the analysis path by itself.
5. **Missing precondition → stop and report.** Unknown checksum algorithm,
   unverified XDF, unclear format, single-string identity match — all are
   stop conditions, not invitations to guess.

## Workspace Layout

```
work/<batch>/
├── manifest.json          — created by scripts/offline_intake.py
├── <root-name>/…          — byte-identical working copies mirroring the
│                            source tree (equal file names in different
│                            subdirectories never collide)
└── out/                   — reports, CSV exports, derived files (NEW files only)
```

Tool suite (all stdlib-only, offline, non-destructive):

| Tool | Implements |
|------|-----------|
| `scripts/offline_intake.py` | ecu-file-intake + ecu-format-triage |
| `scripts/offline_diff.py` | ecu-diff-review |
| `scripts/offline_xdf_review.py` | ecu-xdf-convert-review |
| `scripts/offline_map_extract.py` | ecu-map-extract |
| `scripts/offline_evidence.py` | ecu-profile-evidence |
| `scripts/offline_checksum.py` | ecu-checksum-validate |
| `scripts/offline_profile.py` | ecu-profile-author |

- Reports and exports go under `out/` (or an explicit `--out` path).
- A derived file that replaces an input's content (e.g. a checksum-repaired
  image) is a **new** file — never written over the working copy either,
  unless the sub-skill explicitly says so.

## Manifest Schema (`motorboy-ecu/intake-manifest/1`)

Per file record:

| Field | Meaning |
|-------|---------|
| `source` | Absolute path of the original |
| `claimed_ext` | Extension as received (evidence only) |
| `detected_type` / `detection_basis` | Content-based type + why |
| `size`, `md5`, `sha256`, `first_16_hex` | Identity evidence |
| `working_copy` / `copy_status` | Path + `copied` / `identical` / `skipped-same-path` |
| `flags` | `extension-mismatch`, `empty-file`, … |

Top level: `schema`, `tool`, `tool_version`, `created_utc`, `sources`, `files[]`, `summary`.

## Provenance Stamp (required on every report/export)

```
tool: <name> v<version>   generated_utc: <ISO-8601>
input: <path> sha256=<hex>
definition/xdf: <path> sha256=<hex>   (when a definition was used)
```

**Every report must answer three questions** (MotorBoy discipline #3):
*What is it? Why is it like this? How was it built?* — the stamp covers
what/where, verdict reasons cover why, tool+version cover how. A report that
cannot answer all three is not finished.

## Stop Conditions (apply to every Batch-1 sub-skill)

- format `unknown` / `text-other` that cannot be routed safely, unreadable file, empty file;
- checksum algorithm or offset unknown, or no reference/test vector available;
- XDF/definition not verified by `ecu-xdf-convert-review`;
- compatibility claim resting on a single string match;
- any instruction that would write to a source path → refuse and report.

## Related Sub-skills

`ecu-file-intake` → `ecu-format-triage` → (review/extract/diff/validate sub-skills) → `tcu-file-analysis` boundary.
