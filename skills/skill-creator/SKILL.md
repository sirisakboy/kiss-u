---
name: skill-creator
description: Guide for creating skills. Use when the user wants to create (or update) a skill to extend the agent's capabilities with specialized knowledge, workflows, or tool integrations.
license: Complete terms in LICENSE.txt
metadata:
  version: "0.3.0"
  language: en
  optimized: true
  context-efficient: true
  icon: "🛠️"
  tags:
    - skill
    - creation
    - template
    - workflow
    - knowledge
  github: "https://github.com/sirisakboy/sell/tree/main/skills/skill-creator/"
  import-mode: read-only
  sync: auto-from-source
---
    - skill
    - creation
    - template
    - workflow
    - knowledge
---
# Skill Creator (Optimized v0.3.0)
Guidance for creating effective, context-efficient skills that extend agent capabilities.
---
## 📋 About Skills
A skill is a **self-contained directory** containing markdown files, assets, and scripts that describe how to perform a specific task.
### What Skills Provide
1. **Specialized workflows** — Multi-step procedures for specific domains
2. **Tool integrations** — Instructions for working with specific file formats or APIs
3. **Domain expertise** — Company-specific knowledge, schemas, business logic
---
## 🎯 Core Principles
### 1. Concise is Key
The context window is a shared resource. Skills compete for context with:
- System prompt
- Conversation history
- Other Skills' metadata
- The actual user request
**Prefer concise examples over verbose explanations.**
### 2. Set Appropriate Degrees of Freedom
| Freedom Level | When to Use | Format |
|--------------|-------------|--------|
| **High** (text-based instructions) | Multiple valid approaches; decisions depend on context; heuristics guide the approach | Narrative instructions |
| **Medium** (pseudocode/scripts with parameters) | Preferred pattern exists; some variation acceptable; config affects behavior | Pseudocode, parameterized scripts |
| **Low** (specific scripts, few parameters) | Operations fragile and error-prone; consistency critical; specific sequence required | Executable scripts |
> **Analogy**: A narrow bridge with cliffs needs specific guardrails (low freedom); an open field allows many routes (high freedom).
---
## 🧱 Skill Anatomy
```
skill-name/
├── SKILL.md              (required) — Frontmatter + instructions
│   ├── Frontmatter       (required) — name, description (read to trigger skill)
│   └── Body              (required) — Markdown instructions (loaded after trigger)
└── Bundled resources (optional)
    ├── scripts/           — Executable code (Python/Bash/etc.)
    ├── references/        — Documentation loaded into context as needed
    └── assets/            — Files used in output (templates, icons, fonts, etc.)
```
### SKILL.md (Required)
- **Frontmatter** (YAML): `name` and `description` fields — these are the **only** fields the agent reads to decide when to trigger the skill. Be clear and comprehensive.
- **Body** (Markdown): Instructions and guidance. Only loaded **after** the skill triggers (if at all).
### Bundled Resources (Optional)
| Type | Directory | When to Use | Benefits |
|------|----------|-------------|----------|
| **Scripts** | `scripts/` | Same code rewritten repeatedly; deterministic reliability needed | Token-efficient, deterministic, may execute without loading into context |
| **References** | `references/` | Documentation the agent should reference while working | Keeps SKILL.md lean; loaded only when needed |
| **Assets** | `assets/` | Files used in final output (not loaded into context) | Separates output resources from documentation |
#### Scripts (`scripts/`)
- **Use when**: The same code is being rewritten repeatedly or deterministic reliability is needed
- **Example**: e.g., `scripts/rotate_pdf.py` for PDF rotation tasks
- **Note**: Scripts may still need to be read for patching or environment-specific adjustments
#### References (`references/`)
- **Use when**: Documentation that informs the agent's process and thinking
- **Examples**: `finance.md` (schemas), `policies.md` (company policies), `api_docs.md` (API specs)
- **Best practice**: For files >10k words, include grep search patterns in SKILL.md
- **Avoid duplication**: Keep detail in one place — SKILL.md **or** a reference file, never both
#### Assets (`assets/`)
- **Use when**: The skill needs files that will be used in the final output
- **Examples**: `logo.png`, `slides.pptx`, `frontend-template/`, `font.ttf`
- **Use cases**: Templates, images, icons, boilerplate code, fonts, sample documents
### What NOT to Include
A skill should only contain essential files that directly support its functionality. **Do NOT** create:
- `README.md`
- `INSTALLATION_GUIDE.md`
- `QUICK_REFERENCE.md`
- `CHANGELOG.md`
- Any auxiliary context about the creation process, setup procedures, testing procedures, or user-facing docs
---
## 🔄 Progressive Disclosure
Skills use a three-level loading system to manage context efficiently:
1. **Metadata** (name + description) — Always in context (~100 words)
2. **SKILL.md body** — When skill triggers (< 5k words)
3. **Bundled resources** — As needed by the agent (scripts can execute without reading into context)
### Disclosure Patterns
**Keep SKILL.md body under 500 lines.** Split content into separate files when approaching this limit. Always reference split files from SKILL.md and describe when to read them.
**Key principle**: When a skill supports multiple variations, frameworks, or options, keep only the core workflow and selection guidance in SKILL.md. Move variant-specific details into separate reference files.
### Pattern 1: High-level guide with references
```markdown
# PDF Processing
## Quick start
Extract text with pdfplumber:
[code example]
## Advanced features
- **Form filling**: See [FORMS.md](FORMS.md) for complete guide
- **API reference**: See [REFERENCE.md](REFERENCE.md) for all methods
- **Examples**: See [EXAMPLES.md](EXAMPLES.md) for common patterns
```
### Pattern 2: Domain-specific organization
For skills spanning multiple domains, organize by domain to avoid loading irrelevant context:
```
bigquery-skill/
├── SKILL.md (overview and navigation)
└── references/
    ├── finance.md   (revenue, billing metrics)
    ├── sales.md     (opportunities, pipeline)
    ├── product.md   (API usage, features)
    └── marketing.md (campaigns, attribution)
```
### Pattern 3: Conditional details
Show basic content, link to advanced content:
```markdown
# DOCX Processing
## Creating documents
Use docx-js for new documents. See [DOCX-JS.md](DOCX-JS.md).
## Editing documents
For simple edits, modify the XML directly.
**For tracked changes**: See [REDLINING.md](REDLINING.md)
**For OOXML details**: See [OOXML.md](OOXML.md)
```
### Guidelines
- ✅ Keep references **one level deep** — all files should link directly from SKILL.md
- ✅ For reference files over 100 lines, add a table of contents at the top
- ✅ When splitting content, SKILL.md must name each file and describe **when** to read it
- ❌ Don't duplicate detail between SKILL.md and reference files
- ❌ Don't include files the agent won't actively use
---
## 🚀 Optimizations Applied (v0.3.0)
| Enhancement | Impact |
|------------|--------|
| **Freedom-level table** | Instant decision matrix for choosing instruction format |
| **Anatomy diagram** | Visual reference for skill structure + resource types |
| **Resource comparison table** | Clear use cases and benefits for scripts/references/assets |
| **Quick-answer tables** | Fast lookup without scanning paragraphs |
| **Pattern catalog** | 3 proven patterns with copy-ready templates |
| **Checklist-style guidelines** | ✅/❌ format for scannability |
| **Version bump** | v0.2.0 → v0.3.0 (optimization milestone) |
---
## 📁 Additional Resources
- `references/workflows.md` — Sequential and conditional workflow patterns
- `references/output-patterns.md` — Template and example patterns for consistent output
- `LICENSE.txt` — License terms for this skill