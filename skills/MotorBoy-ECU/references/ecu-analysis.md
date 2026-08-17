# ECU Analysis Reference

Observed structure of the SMARTTOOL2 / NHO SMT2 firmware repository.

## Size buckets → standard ECU sizes

Clustered from `.bin` file counts (`build_ecu_db.py --table`):

| Size (bytes) | Size (human) | File count | Standard? | Notes |
|-------------|-------------|-----------|----------|-------|
| 1 048 576 | 1 MB | 103 | YES | Largest bucket — full ECU firmware image |
| 786 432 | 768 KB | 90 | YES | Full ECU firmware variant |
| 1 792 | 2 KB | 57 | YES | Small config / map |
| 114 688 | 112 KB | 40 | YES | Map data block |
| 262 144 | 256 KB | 30 | YES | Map data block |
| 393 216 | 384 KB | 27 | YES | Edacg firmware family |
| 4 096 | 4 KB | 9 | no | |
| 32 768 | 32 KB | 5 | no | |
| 2 097 152 | 2 MB | 4 | no | Larger firmware image |
| 2 048 | 2 KB | 4 | no | |
| 256 | 0 KB | 3 | no | ECU-ID / serial blocks (scums, scumy, …) |
| 65 536 | 64 KB | 3 | no | |
| 512 | 0 KB | 3 | no | |
| 8 192 | 8 KB | 2 | no | |
| (singletons) | various | 1 each | no | 24576, 11520, 122880, 16128, 217088, 401408, 376832, 4000, 768 |

**Standard threshold** (default `--min-bucket 5`): ≥5 files AND ≥3% of total.

---

## ECU-ID string patterns

### Type 1 — Embedded ASCII part numbers

| File | Size | String | Interpretation |
|------|------|--------|----------------|
| `scums.bin` | 256 B | `3718023K0071` | Honda ECU part number |
| `scumy.bin` | 256 B | `B74H626501` | ECU serial / ID |
| `air.bin` (top-level) | 4096 B | `ABCDLABCDL` | Calibration label marker |

Detection regex in `ecu_analyzer.py`:
```
\b[0-9]{5,}[A-Z]?\d{3,}\b   # numeric-heavy (part numbers)
\b[A-Z0-9]{6,16}\b           # alphanumeric (serials)
```

### Type 2 — Repeating 8-byte header blocks

| File | Pattern | Repeats | Data offset |
|------|---------|---------|-------------|
| `scums.bin` | `1a46210a6a010000` | 3× | 24 |
| `scumy.bin` | `3864115b6f650000` | 3× | 24 |

Structure: `HEADER(8) × 3` → `data` → `0x00` padding → `0xFF` tail.

---

## Marker offsets (consistent anchors)

### Edacg 393 216-byte firmware family

| Marker | Offset | Meaning |
|--------|--------|---------|
| `1-PARFW` | 6621 | Table / calibration section start |
| `PARFW` | 6623 | (same + 2 bytes) |
| `xAzF` | 7675 / 13561 | Secondary table / axis label |
| `PN` | 109041 / 109067 | Pointer or table name |

These offsets are **identical** across edacg files (`a0303.bin`, `a0321.bin`,
`a0326.bin` all share offsets 6621/7675/13561). Use as anchor points for
table extraction.

### 1 MB firmware (readp/sa11x)

| Marker | Offset | Notes |
|--------|--------|-------|
| `PN` | 292223 / 695391 | Possible table-pointer labels |
| Header | 0–63 | `133031713333…` — identical first 64 bytes across all 1 MB files |

---

## Checksum analysis matrix

The analyzer tries these algorithms at the file's last 1/2/4 bytes:

| Algorithm | Position | Data range | Valid? (observed) |
|-----------|----------|-----------|-------------------|
| sum mod 256 | last 1 byte | `data[:-1]` | ❌ (stored = 0xFF, computed varies) |
| XOR fold | last 1 byte | `data[:-1]` | ❌ |
| sum mod 16-bit | last 2 bytes | `data[:-2]` | ❌ (stored = 0xFFFF) |
| CRC-16 CCITT (init 0x1D0F) | last 2 bytes | `data[:-2]` | ❌ |
| CRC-16 CCITT (init 0x0000) | last 2 bytes | `data[:-2]` | ❌ |
| CRC-8 (poly 0x07) | last 1 byte | `data[:-1]` | ❌ |
| CRC-32 (IEEE) | last 4 bytes | `data[:-4]` | ❌ |

**Finding**: No standard checksum algorithm validates at the file tail for any
sampled file. File tails are uniform fill bytes:

| File | Tail fill | Length |
|------|-----------|--------|
| `scums.bin` | `0xFF` | 232 bytes (offset 24 → end) |
| `scumy.bin` | `0xFF` | 232 bytes |
| `sa111.bin` (1 MB) | `0xAA` | 32+ bytes |
| `edacg/a0303.bin` (393 KB) | mixed | no uniform tail |

**Implication**: Checksums (if present) are located at **specific internal
offsets**, not file-tail, or use a proprietary algorithm. Diagnostic PDF
documentation is required to identify the checksum location and algorithm.

---

## Fill / sentinel bytes

| Byte value | Hex | Typical use |
|-----------|-----|-------------|
| `0xFF` | `\xff` | Erased flash / pad to end-of-file |
| `0xAA` | `\xaa` | Alternate erased-flash fill (1 MB files) |
| `0x00` | `\x00` | Zero-fill padding (after scums/scumy header) |
| `0x55` | `\x55` | Inverse of 0xAA — alternating bit pattern |

---

## Variant groups (directory → size mapping)

| Dir | Typical size | Role |
|-----|-------------|------|
| `readp/` | 1 MB | Read-only ECU firmware images |
| `remap/` | 768 KB / 256 KB | Remapped tuning tables |
| `edacg/` | 393 KB / 256 KB / 1.8 KB | Edelbrock-style calibration data (393KB has PARFW/xAzF markers) |
| `rycan/` | 768 KB | Riche/rican ECU variants |
| `rme10/` | — | (no .bin files found in scan) |
| `keihin/` | — | (no .bin files found in scan) |
| `fods6/` | 112 KB | FODS6 ECU family (no ASCII strings — compressed/encrypted?) |
| `odo/` | — | Odometer calibration |
| `r10kh/` | — | 10KHz map variants |
| `maps/` | various | Individual map files (`103m0.hex`, `105m0.hex`…) |
| `update/` | various | Firmware update images (`a01j1.hex`, …) |

---

## Tool command reference

```bash
# Standard ECU sizes (clustered by frequency)
python3 build_ecu_db.py <repo> -o ecu-database.json --table

# Per-file ECU-ID + offset + checksum (with progress bar)
python3 ecu_analyzer.py <repo> --table --progress

# Compact output (skip 9-algorithm checksum matrix — proven not to match)
python3 ecu_analyzer.py <repo> --compact -o analysis.json

# Single file deep-dive
python3 ecu_analyzer.py <repo>/scums.bin

# Per-subdirectory database (run one at a time)
python3 build_ecu_db.py <repo>/edacg -o <repo>/edacg/ecu-database.json --only ext:bin
python3 build_ecu_db.py <repo>/keihin -o <repo>/keihin/ecu-database.json --only ext:hex
```

---

## Generated ecu-database.json files (per subdirectory)

Built from the SMARTTOOL2 firmware repository (3298 total ECU entries, 0 errors):

| Directory | Files | Format | ECU entries | Errors | JSON size |
|-----------|-------|--------|-------------|--------|-----------|
| `maps/` | 252 | 8 .bin + 244 .hex | 252 | 0 | 84 MB |
| `keihin/` | 718 | .hex | 718 | 0 | 1.3 MB |
| `update/` | 1293 | .hex | 1293 | 0 | 2.0 MB |
| `rme10/` | 238 | .hex | 238 | 0 | 379 KB |
| `readp/` | 100 | .bin | 100 | 0 | 189 KB |
| `reyam/` | 153 | .hex | 153 | 0 | 238 KB |
| `edacg/` | 114 | .bin | 114 | 0 | 166 KB |
| `odo/` | 179 | .hex | 179 | 0 | 209 KB |
| `remap/` | 98 | .bin | 98 | 0 | 125 KB |
| `rycan/` | 54 | .hex | 54 | 0 | 97 KB |
| `fods6/` | 40 | .bin | 40 | 0 | 45 KB |
| `r10kh/` | 30 | .hex | 30 | 0 | 46 KB |
| `root/` | 29 | .bin | 29 | 0 | 36 KB |

**Optimization**: `build_ecu_db.py` skips the 9-algorithm checksum matrix
(`skip_checksum=True`) since no algorithm matched any tested ECU tail.
`analyze_file` refactored to reuse pre-loaded data via `analyze_data()`.
Runtime reduced from >4 min (40 files @ 114 KB) to ~18s (98 files @ 2 MB).
**Verified 100% consistent** across 3 methods × 3 files × 3 rounds.
