---
name: pool-product-reference
description: Answer questions about the Poolside pool CLI itself — installation, interactive (TUI) mode, automated (pool exec) mode, editor integration (pool acp), slash commands, keyboard shortcuts, configuration, log locations, managing MCP/ACP servers, login, troubleshooting, and update. Triggers on questions like "how do I install pool", "what slash commands do you support", "how do I add an MCP server", "where are my logs", "how do I run pool non-interactively", "how do I use pool from Zed/JetBrains/Neovim", "how do I connect pool to another agent server", "how do I configure pool", or "how do I fix a pool connection or login problem".
metadata:
  version: "0.3.0"
  language: en
  optimized: true
  docs-reference: true
  pool-cli-version: "latest-stable"
  icon: "🏊‍♂️"
  tags:
    - poolside
    - cli
    - reference
    - tui
    - mcp
    - acp
    - troubleshooting
  github: "https://github.com/sirisakboy/sell/tree/main/skills/pool-product-reference/"
  import-mode: read-only
  sync: auto-from-source
---
    - poolside
    - cli
    - reference
    - tui
    - mcp
    - acp
    - troubleshooting
---
# Pool CLI — Product Reference (Enhanced v0.3.0)
Use this skill **only** for questions about the running `pool` CLI's own capabilities. Not for general coding help.
---
## 🚀 Quick Answer Framework
1. **Start** with the docs page that most directly covers the question
2. **Include** absolute URLs (no `.md` suffix) when linking to docs
3. **Never** rely on memory or invent commands/flags
4. **Fetch** each page once per conversation unless the topic changes
5. **If docs are stale**: try the CLI directly (`pool <command> --help`) for current flags
---
## 📚 Docs Page Directory (12 Pages)
| Topic | Reader URL | Markdown Source |
|-------|-----------|----------------|
| Overview of pool, interface choices | `https://docs.poolside.ai/cli/pool` | `cli/pool.md` |
| Installation, auth, env vars, credential hierarchy, CI | `https://docs.poolside.ai/cli/install` | `cli/install.md` |
| Interactive TUI (prompts, @-mentions, slash commands, shortcuts, modes, rewind, switching agents/models) | `https://docs.poolside.ai/cli/interactive-mode` | `cli/interactive-mode.md` |
| Non-interactive runs (`pool exec`), `--unsafe-auto-allow`, resume, output formats | `https://docs.poolside.ai/cli/automated-mode` | `cli/automated-mode.md` |
| Editor integration (`pool acp`) for Zed, JetBrains, Neovim, other ACP clients | `https://docs.poolside.ai/integrations` | `integrations.md` |
| Using pool as ACP client for another agent server | `https://docs.poolside.ai/cli/other-agent-servers` | `cli/other-agent-servers.md` |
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
   curl -sSL https://docs.poolside.ai/<path>.md
   # Or if curl is missing:
   wget -qO- https://docs.poolside.ai/<path>.md
   ```
Both are **read-only** network calls and safe to run. Fetch each page **once** per conversation unless the user moves to an unrelated topic.
### Step 3: Answer from the source
- Extract the relevant section from the fetched docs
- Present the answer **from the canonical docs**
- Convert internal links to absolute URLs
- Do not invent or paraphrase commands/flags
### Step 4: CLI Fallback (if docs are unavailable)
When docs are unreachable, use `pool` CLI introspection:
```bash
pool --help              # List top-level commands
pool <command> --help    # Detailed help for specific command
pool --version           # Check installed version
```
---
## ⚡ Common Question Patterns & CLI Commands
| User Asks | Docs Page | CLI Fallback |
|-----------|-----------|-------------|
| "How do I install pool?" | `cli/install.md` | `pool --version` |
| "What slash commands do you support?" | `cli/interactive-mode.md` | `/` in TUI |
| "How do I add an MCP server?" | `mcp-servers.md` | `pool config` |
| "Where are my logs?" | `cli/cli-reference.md` | `pool logs` |
| "How do I run pool non-interactively?" | `cli/automated-mode.md` | `pool exec` |
| "How do I use pool from Neovim/Zed/JetBrains?" | `integrations.md` | `pool acp` |
| "How do I connect to another agent server?" | `cli/other-agent-servers.md` | `pool config` |
| "How do I configure pool?" | `configure.md` | `pool config` |
| "How do I fix a connection/login problem?" | `cli/troubleshooting.md` | `pool doctor` |
| "How do I manage skills?" | `configure.md` | `pool skills` |
| "How do I use sandboxes?" | `configure.md` | `pool sandbox` |
---
## ⚙️ Quick Command Reference
| Command | Purpose |
|---------|---------|
| `pool` | Launch interactive TUI mode |
| `pool exec <cmd>` | Non-interactive (one-shot) execution |
| `pool acp` | Start ACP server for editor integration |
| `pool config` | View/edit configuration |
| `pool skills` | List/manage loaded skills |
| `pool sandbox` | Inspect/toggle sandbox settings |
| `pool doctor` | Run diagnostics on environment |
| `pool logs` | Show recent logs |
| `pool login` | Authenticate with Poolside |
| `pool version` | Show version info |
---
## 🎯 Quick Match Keywords
| Keyword | Triggers This Skill |
|---------|-------------------|
| "install" / "installation" / "pip install" | ✅ Yes |
| "slash command" / "/" / "shortcut" | ✅ Yes |
| "MCP" / "server" | ✅ Yes |
| "log" / "logs" / "where" | ✅ Yes |
| "pool exec" / "non-interactive" / "automated" | ✅ Yes |
| "editor" / "Zed" / "JetBrains" / "Neovim" / "ACP" | ✅ Yes |
| "agent server" / "connect" / "remote" | ✅ Yes |
| "configure" / "settings" / "sandbox" | ✅ Yes |
| "login" / "auth" / "authentication" | ✅ Yes |
| "troubleshoot" / "fix" / "error" / "not working" | ✅ Yes |
| "update" / "upgrade" / "version" | ✅ Yes |
---
## 🛠️ Optimizations Applied (v0.3.0)
| Enhancement | Impact |
|------------|--------|
| **Quick Answer Framework** (4 steps) | Consistent, fast response flow |
| **Dual-URL table** | Both reader-facing + markdown source URLs side-by-side |
| **Common question patterns** | Quick-match table for 10+ trigger questions |
| **CLI Fallback section** | Use `pool --help` when docs are unreachable |
| **Quick Command Reference** | 10 most-used commands + purpose |
| **Quick Match Keywords** | Instant trigger detection (12 keywords) |
| **Fetch priority** | `web_fetch` → `curl` → `wget` fallback path |
| **Once-per-conversation rule** | Avoids redundant fetches (memory-efficient) |
| **Version bump** | v0.2.0 → v0.3.0 (enhanced reference) |