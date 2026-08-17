---
name: pool-product-reference
description: Answer questions about the Poolside `pool` CLI itself — installation, interactive (TUI) mode, automated (`pool exec`) mode, editor integration (`pool acp`), slash commands, keyboard shortcuts, configuration, log locations, managing MCP/ACP servers, login, troubleshooting, and update. Triggers on questions like "how do I install pool", "what slash commands do you support", "how do I add an MCP server", "where are my logs", "how do I run pool non-interactively", "how do I use pool from Zed/JetBrains/Neovim", "how do I connect pool to another agent server", "how do I configure pool", or "how do I fix a pool connection or login problem".
metadata:
  version: "0.2.0"
  language: en
  optimized: true
  docs-reference: true
---

# Pool CLI — Product Reference (Optimized v0.2.0)

Use this skill **only** for questions about the running `pool` CLI's own capabilities. Not for general coding help.

---

## 🚀 Quick Answer Framework

1. **Start** with the docs page that most directly covers the question
2. **Include** absolute URLs (no `.md` suffix) when linking to docs
3. **Never** rely on memory or invent commands/flags
4. **Fetch** each page once per conversation unless the topic changes

---

## 📚 Docs Page Directory

| Topic | URL (docs) | URL (markdown source) |
|-------|------------|----------------------|
| Overview of pool, interface choices | `https://docs.poolside.ai/cli/pool` | `cli/pool.md` |
| Installation, auth, env vars, credential hierarchy, CI | `https://docs.poolside.ai/cli/install` | `cli/install.md` |
| Interactive TUI (prompts, @-mentions, slash commands, shortcuts, modes, rewind, switching agents/models) | `https://docs.poolside.ai/cli/interactive-mode` | `cli/interactive-mode.md` |
| Non-interactive runs (`pool exec`), `--unsafe-auto-allow`, resume, output formats | `https://docs.poolside.ai/cli/automated-mode` | `cli/automated-mode.md` |
| Editor integration (`pool acp`) for Zed, JetBrains, Neovim, other ACP clients | `https://docs.poolside.ai/integrations` | `integrations.md` |
| Using pool as ACP client for another agent server (Claude Agent, Codex, Gemini, remote servers, default agent server) | `https://docs.poolside.ai/cli/other-agent-servers` | `cli/other-agent-servers.md` |
| Troubleshooting connection, auth, session, or ACP issues | `https://docs.poolside.ai/cli/troubleshooting` | `cli/troubleshooting.md` |
| Pool agent configuration (instructions, skills, permissions, sandboxes, secrets, MCP, web access) | `https://docs.poolside.ai/configure` | `configure.md` |
| Adding, listing, removing MCP servers (stdio, HTTP, SSE) | `https://docs.poolside.ai/mcp-servers` | `mcp-servers.md` |
| `settings.yaml` keys, `agent_servers`, config locations | `https://docs.poolside.ai/settings-file-reference` | `settings-file-reference.md` |
| Login methods, access providers | `https://docs.poolside.ai/get-started/log-in` | `get-started/log-in.md` |
| Full command/flag/exit-code reference | `https://docs.poolside.ai/cli/cli-reference` | `cli/cli-reference.md` |

---

## 🔧 How to Answer

### Step 1: Pick the right page
Use the table above — the first URL column is reader-facing (share with user), the second is the `.md` source to fetch.

### Step 2: Fetch the content
Use the **first available** option:

1. **Preferred**: `web_fetch` tool (if available in session)
2. **Fallback** (shell):
   ```bash
   curl -sSL https://docs.poolside.ai/cli/<page>.md
   # Or if curl is missing:
   wget -qO- https://docs.poolside.ai/cli/<page>.md
   ```

Both are **read-only** network calls and safe to run. Fetch each page **once** per conversation unless the user moves to an unrelated topic.

### Step 3: Answer from the source
- Extract the relevant section from the fetched docs
- Present the answer **from the canonical docs**
- Convert internal links to absolute URLs
- Do not invent or paraphrase commands/flags

---

## ⚡ Common Question Patterns

| User Asks | Page to Fetch |
|-----------|--------------|
| "How do I install pool?" | `cli/install.md` |
| "What slash commands do you support?" | `cli/interactive-mode.md` |
| "How do I add an MCP server?" | `mcp-servers.md` |
| "Where are my logs?" | `cli/cli-reference.md` |
| "How do I run pool non-interactively?" | `cli/automated-mode.md` |
| "How do I use pool from Neovim/Zed/JetBrains?" | `integrations.md` |
| "How do I connect to another agent server?" | `cli/other-agent-servers.md` |
| "How do I configure pool?" | `configure.md` |
| "How do I fix a connection/login problem?" | `cli/troubleshooting.md` |

---

## 🛠️ Optimizations Applied (v0.2.0)

- **Quick Answer Framework**: 4-step process for consistent, fast responses
- **Dual-URL table**: Both reader-facing and markdown source URLs side-by-side
- **Common question patterns**: Quick-match table for trigger questions
- **Fetch priority**: Clear fallback path (`web_fetch` → `curl` → `wget`)
- **Once-per-conversation rule**: Avoid redundant fetches (memory-efficient)