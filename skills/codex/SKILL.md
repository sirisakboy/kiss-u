---
name: codex
description: Codex skill for ECU XDF map parsing and merging. Integrates xdf_merge.py from xdf-parser project. Parses TunerPro XDF definition files, extracts maps from BIN firmware images, exports to Excel/JSON, detects missing maps and auto-adds them. Also provides access to Pollinations AI API for text/image/audio/video/embedding generation.
metadata:
  version: "1.0.0"
  language: en
  icon: "🧬"
  tags:
    - xdf
    - ecu
    - honda
    - tunerpro
    - firmware
    - map-extraction
    - merge
    - pollinations
    - ai-api
  github: "https://github.com/sirisakboy/sell/tree/main/.claude/skills/codex/"
  import-mode: read-only
  sync: auto-from-source
  author: MotorBoy_TH
  email: sirisakkhacha@gmail.com
---

# Codex — ECU XDF Map Parser + Pollinations AI (v1.0.0)

Skill code name: **Codex** — combines ECU reverse-engineering (XDF map parsing) with AI-powered generation via the Pollinations API.

---

## 🚀 Quick Start

### Import this skill into poolside

```
https://github.com/sirisakboy/sell/tree/main/.claude/skills/codex/
```

Skills imported from GitHub are read-only; updates sync from the original source.

### ECU XDF Map Parsing

```bash
# Parse XDF + BIN + map file → Excel + JSON output
python3 scripts/xdf_merge.py input.xdf input.map firmware.bin

# Output files:
#   output/<name>/*.parsed.xlsx      — Tables exported for editing
#   output/<name>/*.json.xlsx        — Metadata/labels/formulas
#   output/<name>/*.embedded.json    — Raw extracted map structures
#   output/<name>/*.all_maps.json    — All extracted data from BIN maps
#   output_xdf/<name>/*.merged.xdf   — Final XDF (with missing tables restored)
```

### Pollinations AI Generation

```bash
# Text generation (OpenAI-compatible)
curl https://gen.pollinations.ai/v1/chat/completions \
  -H "Authorization: Bearer $API_KEY" \
  -H "Content-Type: application/json" \
  -d '{"model":"openai","messages":[{"role":"user","content":"Hello!"}]}'

# Image generation
curl "https://gen.pollinations.ai/image/a%20cat%20in%20space?model=flux"

# Audio generation
curl "https://gen.pollinations.ai/audio/Hello%20world?voice=nova" -o speech.mp3
```

---

## 📚 XDF Parser Features

| Capability | Status |
|-----------|--------|
| Parse `.xdf` files (XML) | ✅ |
| Extract maps from `.bin` firmware | ✅ |
| Export tables to Excel (`.xlsx`) | ✅ |
| Export metadata to JSON | ✅ |
| Detect & add missing maps | ✅ |
| Generate merged XDF | ✅ |
| OpenAI-compatible formula evaluation | ✅ |

### XDF Parser Functions (35 functions)

| Function | Purpose |
|----------|---------|
| `XDFParser` | Main class — XML parsing, Excel/JSON export |
| `eval_formula` | Safe formula evaluation (restricted builtins) |
| `find_size` | Find table size from XDF axes |
| `find_val` / `find_hdr` | Look up values in map definitions |
| `find_result` / `find_result_table` | Compute formula results |
| `merge_data` | Merge BIN data into map definitions |
| `merge_map_into_xdf` | Integrate map data into XDF structure |
| `create_embedded` | Create embedded data section |
| `json_to_xdf` | Convert JSON back to XDF format |
| `to_excel` | Export to Excel workbook |
| `to_json_excel` | Export JSON breakdown |
| `to_embedded_json` | Export embedded data as JSON |

### Bug Fixes Applied

| Bug | Fix |
|-----|-----|
| `find_result_table()`: `==` instead of `=` | Changed `res["result"]==eval_formula()` → `res["result"]=eval_formula()` |
| `find_size()`: `Rowcount * Rowcount` | Changed to `Rowcount * Colcount` (correct dimension) |
| `eval_formula()`: unrestricted `__builtins__` | Restricted to `{"abs", "round", "min", "max"}` |

---

## 🎨 Pollinations AI Integration

### Base URLs
- **Text/Chat**: `https://gen.pollinations.ai/v1`
- **Image**: `https://gen.pollinations.ai/image/{prompt}`
- **Audio**: `https://gen.pollinations.ai/audio/{text}`
- **Video**: `https://gen.pollinations.ai/video/{prompt}`
- **3D**: `https://gen.pollinations.ai/3d/{prompt}`
- **Embeddings**: `https://gen.pollinations.ai/v1/embeddings`

### Authentication
- **Secret keys**: `sk_...` (server-side, no rate limits)
- **Publishable keys**: `pk_...` (client-side, rate-limited)
- **Get keys**: https://enter.pollinations.ai/keys

### Available Text Models
| Model | Best For |
|-------|----------|
| `openai` | General purpose, full OpenAI compatibility |
| `gpt-5.4` | Latest GPT |
| `gemini` | Multimodal, search |
| `claude` | Reasoning, writing |
| `qwen-coder` | Code generation |
| `deepseek` | Coding, math |
| `grok` | Reasoning, real-time |

### Available Image Models
| Model | Type |
|-------|------|
| `flux` | High-quality text-to-image |
| `krea` | Creative, detailed |
| `gptimage` | Photorealistic |
| `nanobanana` | Anime/manga style |
| `seedream` | Asian aesthetic |

### Available Audio Voices
`alloy`, `echo`, `fable`, `onyx`, `nova`, `shimmer`, `ash`, `ballad`, `coral`, `sage`, `verse`, `rachel`, `domi`, `bella`, `elli`, `charlotte`, `dorothy`, `sarah`, `emily`, `lily`, `matilda`, `adam`, `antoni`, `arnold`, `josh`, `sam`, `daniel`, `charlie`, `james`, `fin`, `callum`, `liam`, `george`, `brian`, `bill`

---

## 🧪 CLI Usage (Agent-Friendly)

All commands support `--json` for structured output (human messages to stderr):

```bash
# Text generation
echo "Hello" | python3 scripts/cli.py --json gen text "Summarize this"

# Image generation
python3 scripts/cli.py gen image "cyberpunk city" --model flux --output city.png

# Audio generation
python3 scripts/cli.py gen audio "Hello world" --voice nova --output speech.mp3

# Video generation
python3 scripts/cli.py gen video "waterfall slow motion" --duration 5

# Embeddings
python3 scripts/cli.py gen embeddings "Hello world" --model openai-3-small

# Model discovery
python3 scripts/cli.py models --type image
python3 scripts/cli.py models --stats

# Account
python3 scripts/cli.py auth status --json
python3 scripts/cli.py usage
```

---

## 📁 Directory Structure

```
codex/
├── LICENSE.txt                    — MIT License (MotorBoy_TH)
├── SKILL.md                       — This file (v1.0.0)
└── scripts/
    ├── xdf_merge.py               — XDF map parser (1031 lines, bug-fixed)
    └── input/                     — Sample input files
        ├── *.map                  — Map lookup metadata
        └── README_INPUTS          — Test file info
```

---

## 🛠️ Optimizations Applied (v1.0.0)

| Optimization | Impact |
|-------------|--------|
| **Bug fix: `==` → `=`** in `find_result_table()` | Formula results now stored correctly |
| **Bug fix: `Rowcount * Rowcount`** → `Rowcount * Colcount` | Correct table size calculation |
| **Bug fix: restricted `eval` builtins** | Security: only `abs`, `round`, `min`, `max` available |
| **Dual API integration** | ECU firmware + AI generation in one skill |
| **Read-only mode** | Skills sync from GitHub source, never modified in-place |
| **Agent-friendly CLI** | `--json` output, structured exit codes, stderr for human messages |

---

## 🏷️ Metadata

- **Author**: MotorBoy_TH
- **Email**: [sirisakkhacha@gmail.com](mailto:sirisakkhacha@gmail.com)
- **Source**: xdf-parser project + Pollinations AI API
- **Language**: Python 3
- **License**: MIT
- **GitHub**: https://github.com/sirisakboy/sell/tree/main/.claude/skills/codex/
