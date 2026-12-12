# ecu-format-triage

> Batch 1 (offline file work) · Parent skill: MotorBoy-ECU · Contract: `references/offline-workflow.md`

Classify each intake file by **content structure** and route it to the right
handler. This is a decision step, not an analysis step — triage never edits,
converts, or renames anything.

**Mode:** offline · **Inputs:** read-only working copies · **Outputs:** `detected_type` + `detection_basis` in the manifest, routing decision

## Detection Rules (content first, extension only as evidence)

| `detected_type` | Content signature | Route to |
|-----------------|-------------------|----------|
| `empty` | 0 bytes | flag `empty-file`; no analysis |
| `intel-hex` | text lines all matching `:LLAAAATT…CC` records | convert with a real tool, record conversion; do not hand-parse |
| `s-record` | text lines all matching `S0`–`S9` hex records | same as Intel HEX |
| `motorboy-hex` | full text is `[0-9a-fA-F\s]+`, even length, decodes with `bytes.fromhex()` (custom dump, NOT Intel HEX — see `references/hex-format.md`) | decode → treat as `bin-raw` |
| `xdf-xml` | XML, root tag starts with `XDF` | `subskills/ecu-xdf-convert-review.md` |
| `xdf-binary` | binary content with claimed `.xdf` extension | **stop** → export definition via TunerPro RT, then review (see `ecu-xdf-convert-review`) |
| `ecu-xml` | other XML | inspect root tag; identity fields → `subskills/ecu-profile-evidence.md` |
| `csv` | ≥2 non-empty lines with uniform delimiter counts (`,` `;` tab) | `subskills/ecu-diff-review.md` / `ecu-profile-author.md` |
| `log-text` | timestamps or `INFO/WARN/ERROR/DEBUG` levels in multiple lines | evidence input for `subskills/ecu-calibration-review.md` |
| `bin-raw` | binary, no text structure | `fingerprint.py`, `ecu_analyzer.py`, `map_detector.py` |
| `text-other` | text that matches nothing above | **stop** — escalate to user with first 64 bytes hexdump |

Ambiguity rule: when both timestamp and delimiter signals are present,
timestamps win (`log-text`); the reviewer confirms routing from
`detection_basis`.

## Procedure

1. Run per file after `ecu-file-intake` (or use `scripts/offline_intake.py`,
   which performs intake + triage in one pass).
2. Record `detected_type`, `detection_basis`, `claimed_ext`.
3. Flag `extension-mismatch` when `claimed_ext` implies a different type
   (e.g. `.bin` that is actually `motorboy-hex`, `.xdf` that is not XML).
4. Route per the table. Anything in the **stop** rows goes back to the user
   with evidence (size, hashes, hexdump head) — no speculative parsing.

## Hard stop conditions

- `unknown` / unroutable content → stop, show hexdump head, ask the user;
- `xdf-binary` → never guess the binary layout; export through TunerPro RT;
- any impulse to rename a file so its extension "matches" → refuse.

## Never

- Never convert formats during triage (conversion is a separate, reported step).
- Never let the extension override content-based detection.

## Related

Upstream: `subskills/ecu-file-intake.md`. Review of converted XDF sets:
`subskills/ecu-xdf-convert-review.md`.
