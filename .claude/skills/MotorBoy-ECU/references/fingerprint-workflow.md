# Fingerprint → Correlation Workflow

Full reverse-engineering workflow that this skill supports. Use the 5-phase
protocol from `super-coding` alongside these steps.

## Phase 1 — Intake & Analysis

| Element | Detail |
|---------|--------|
| **Goal** | Identify unknown firmware maps by fingerprint, not filename |
| **Input** | `.bin`/`.hex` files + diagnostic PDF docs (Part Numbers / Cal IDs) |
| **Output** | `fingerprints.json` + correlation `matches.csv` |
| **Constraints** | Filenames are non-unique — must use size/alignment/hash |
| **Toolbox** | `scripts/fingerprint.py`, a PDF text extractor (`pdftotext` or `pdfminer`) |

## Phase 2 — Environment Check

```bash
python3 scripts/fingerprint.py --help     # verify script runs
python3 -c "import hashlib, json, csv"    # stdlib only — no deps
which pdftotext                           # for diagnostic docs
```

No pip installs required for fingerprinting. PDF extraction needs `poppler-utils`
or `pip install pdfminer.six`.

## Phase 3 — Pre-Execution Loop

1. Confirm repo path resolves and contains `.hex` / `.bin` files.
2. Verify at least one `.hex` decodes cleanly with `bytes.fromhex()`.

```bash
python3 scripts/fingerprint.py <repo> --table
```

## Phase 4 — Execution

### Step 1 — Extract fingerprints

```bash
python3 scripts/fingerprint.py /path/to/repo -o fingerprints.json
```

Produces one record per file:
```json
{
  "file": "/path/air.hex",
  "format": "hex(ascii)",
  "size": 8192,
  "binary_size": 4096,
  "alignment": 4096,
  "md5": "a1b2…",
  "sha256": "f9e8…",
  "first_16": "01feffffffffffff01fe02fd03fc04fb"
}
```

### Step 2 — Build known-fingerprint database

From diagnostic PDFs, extract:
- **ECU Part Numbers** (e.g. `ECU-1234-5678`)
- **Calibration IDs** (e.g. `CAL-A.01`)
- **File size** (bytes)
- **MD5** (recompute from the reference .bin provided in docs)

Save as `known.json`:
```json
[
  {"binary_size": 4096, "md5": "a1b2…", "part_number": "ECU-1234-5678", "cal_id": "CAL-A.01"},
  …
]
```

### Step 3 — Correlate

```bash
python3 scripts/fingerprint.py /path/to/repo --db known.json --report matches.csv
```

Matching key = `(binary_size, md5)` — both must agree. The CSV report is the
correlation output.

### Step 4 — K-Line protocol mapping

For each matched file, use **K-Line diagnostic Table 17** (ISO 14230-3) to
query the ECU's actual Part Number / Cal ID at runtime, then confirm it equals
the PDF-documented value. This closes the loop: fingerprint → static doc →
live ECU verification.

## Phase 5 — Post-Task Analysis

- **Coverage**: `% of repo files matched against known DB`
- **Collisions**: files sharing `(binary_size, md5)` — investigate divergence
- **Unknowns**: files with no PDF match — candidates for new fingerprint DB entries
- **Efficiency tip**: cache `known.json` and re-run `--db` on every new firmware
  drop; matches.csv diffs between versions.

## Decision tree

```
Unknown .hex file
  ↓
Extract fingerprint (size/alignment/md5/first_16)
  ↓
Size matches a known entry? ── No ─→ Add to DB (new map candidate)
  ↓ Yes
MD5 matches? ── No ─→ Size collision: same size, different content → 
                    compare first_16, flag divergence
  ↓ Yes
→ Correlated. Cross-check live ECU via K-Line Table 17.
```
