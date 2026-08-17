# HEX File Format Specification

## Overview

The SMARTTOOL2 / NHO SMT2 firmware repository uses two file types for map data:

| Extension | Description | Size relationship |
|-----------|-------------|-------------------|
| `.bin` | Raw binary firmware map data | N bytes |
| `.hex` | ASCII hex string dump of the `.bin` | 2N bytes (one `\x41`-range char per nibble) |

## `.hex` is NOT Intel HEX

Standard Intel HEX files use `:` record markers and line-terminated
`TTAAAARRDDDD...CC` records. The `.hex` files in this repo do **none** of that:

- **No `:01FE...` record prefix** — the first bytes are raw hex chars (`01FE...`).
- **No line terminators** — `file` reports "with no line terminators";
  `wc -l` reports 0.
- **Plain hex stream** — the entire file is `[0-9a-fA-F]+` with even length.

### Confirmed evidence

```
$ file air.hex
air.hex: ASCII text, with very long lines (8192), with no line terminators
$ ls -l air.bin air.hex
air.bin → 4096 bytes
air.hex → 8192 bytes  (= 2 × 4096)
$ head -c 60 air.hex | cat -A
01FEFFFFFFFFFFFF01FE02FD03FC04FB05FA06F907F808F7
```

The byte ratio is exactly 2:1, confirming ASCII-hex encoding of the binary.

## Decoding

```python
text = Path("air.hex").read_text(encoding="ascii").strip()
binary = bytes.fromhex(text)
assert len(binary) == len(text) // 2   # 4096 == 8192 / 2
```

The `bytes.fromhex()` builtin tolerates whitespace but this repo has none,
so `.strip()` handles only the theoretical trailing newline.

## Edge cases

1. **Empty `.hex` files (0 bytes)** — observed for `scumy.hex` and `v21.hex`.
   These must be skipped during alignment analysis but still recorded with
   `binary_size = 0`, `alignment = 0`, and empty hash prefix.

2. **`.bin` vs `.hex` content divergence** — when both exist, the `.hex`
   is expected to be the hex dump of the `.bin`. Verify:
   `bytes.fromhex(hex_content) == bin_content`. If they disagree, the `.hex`
   is the canonical firmware (decode it); record the divergence.

3. **Whitespace / mixed case** — `bytes.fromhex()` accepts `ABCDEF` and
   `abcdef` equivalently. No normalization needed.

4. **Large files** — `scums.hex` (65536 bytes, 32 KB binary) and
   `op1.hex`/`op2.hex` (802 KB / 753 KB ASCII → 401 KB / 376 KB binary) are
   the largest. Use streaming or mmap if memory is constrained, but the
   extractor loads fully for simplicity.

## Content structure (observed)

The decoded binary for `air.hex` shows a repeated pattern `01FE` followed by
descending `FF, FD, FC, FB...` — this is a lookup-table / map structure used
by Keihin/ECU calibration. The first 16 bytes of decoded content provide an
alignment-sensitive prefix useful for distinguishing table variants:

```
first_16 (air.hex decoded): 01feffffffffffff01fe02fd03fc04fb...
```
