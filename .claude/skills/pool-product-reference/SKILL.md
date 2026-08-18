---
name: pool-product-reference
description: Answer questions about the Poolside pool CLI itself — installation, interactive (TUI) mode, automated (pool exec) mode, editor integration (pool acp), slash commands, keyboard shortcuts, configuration, log locations, managing MCP/ACP servers, login, troubleshooting, and update. Triggers on questions like "how do I install pool", "what slash commands do you support", "how do I add an MCP server", "where are my logs", "how do I run pool non-interactively", "how do I use pool from Zed/JetBrains/Neovim", "how do I connect pool to another agent server", "how do I configure pool", or "how do I fix a pool connection or login problem".
metadata:
  version: "0.3.1"
  language: en
  optimized: true
  docs-reference: true
  pool-cli-version: "1.0.13"
  icon: "🏊‍♂️"
  tags:
    - poolside
    - cli
    - reference
    - tui
    - mcp
    - acp
    - troubleshooting
  github: "https://github.com/sirisakboy/sell/tree/main/.claude/skills/pool-product-reference/"
  import-mode: read-only
  sync: auto-from-source
  poolside-import: true
---
# Pool CLI — Product Reference (Updated v0.3.1)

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
pool config              # Show config/log/credential directories
```

---
## ⚡ Current Commands (v1.0.13)

Verified against `pool --help` output. These are the **actual** commands available in v1.0.13:

| Command | Purpose |
|---------|---------|
| `pool` | Launch interactive ACP client session (default: `pool acp`) |
| `pool acp` | Start the ACP server for Poolside's coding agent |
| `pool exec <cmd> -- <args>` | Run non-interactively (one-shot execution) |
| `pool config` | Show config, log, trajectory, and credentials directories |
| `pool login` | Authenticate with Poolside (browser-based) |
| `pool logout` | Log out and remove stored credentials |
| `pool mcp` | Manage MCP servers |
| `pool secrets` | Manage secrets |
| `pool update [version]` | Update the `pool` CLI |
| `pool completion` | Generate shell autocompletion script |

### Global Flags (v1.0.13)

| Flag | Purpose |
|------|---------|
| `-s, --agent-server <string>` | ACP agent server to use (default: "default") |
| `-C, --directory <string>` | Working directory for the ACP session |
| `--mode <string>` | Override default mode (set via `/mode` slash command) |
| `-m, --model <string>` | Override default model (set via `/model` slash command) |
| `-q, --prompt-queue <stringArray>` | Queue prompts to send when session is ready |
| `-r, --resume <string>` | Resume a previous session by ID |
| `--sandbox <string>` | Override sandbox: `required` or `disabled` |
| `-v, --version` | Show version |
| `-w, --worktree <string>` | Run session in a git worktree (creates branch if needed) |

### Key Configuration Paths

| Path | Purpose |
|------|---------|
| `~/.config/poolside/settings.yaml` | Main config (model, agent servers, skills) |
| `~/.config/poolside/credentials.json` | Authentication credentials |
| `~/.local/state/poolside/logs` | Log directory |
| `~/.local/state/poolside/trajectories` | Trajectory directory |

---
## ⚡ Common Question Patterns & CLI Commands

| User Asks | Docs Page | CLI Fallback |
|-----------|-----------|-------------|
| "How do I install pool?" | `cli/install.md` | `pool --version` |
| "What slash commands do you support?" | `cli/interactive-mode.md` | `/` in TUI |
| "How do I add an MCP server?" | `mcp-servers.md` | `pool mcp` |
| "Where are my logs?" | `cli/cli-reference.md` | `pool config` |
| "How do I run pool non-interactively?" | `cli/automated-mode.md` | `pool exec` |
| "How do I use pool from Neovim/Zed/JetBrains?" | `integrations.md` | `pool acp` |
| "How do I connect to another agent server?" | `cli/other-agent-servers.md` | `pool --agent-server <name>` |
| "How do I configure pool?" | `configure.md` | `pool config` |
| "How do I fix a connection/login problem?" | `cli/troubleshooting.md` | `pool config` |
| "How do I update pool?" | `cli/install.md` | `pool update` |
| "How do I manage MCP servers?" | `mcp-servers.md` | `pool mcp` |
| "How do I manage secrets?" | `configure.md` | `pool secrets` |

---
## ⚙️ Quick Command Reference

| Command | Purpose |
|---------|---------|
| `pool` | Launch interactive TUI/ACP session |
| `pool acp` | Start ACP server |
| `pool exec "<task>" --` | Non-interactive execution |
| `pool exec "<task>" -w my-worktree --` | Run in a git worktree |
| `pool config` | Show config/log directories |
| `pool login` | Authenticate |
| `pool logout` | Log out |
| `pool mcp add <transport>` | Add MCP server |
| `pool mcp list` | List MCP servers |
| `pool secrets add <name>` | Add a secret |
| `pool secrets list` | List secrets |
| `pool update` | Update CLI |
| `pool completion` | Generate autocompletion |

---
## 🎯 Quick Match Keywords

| Keyword | Triggers This Skill |
|---------|-------------------|
| "install" / "installation" / "pip install" | ✅ Yes |
| "slash command" / "/" / "shortcut" | ✅ Yes |
| "MCP" / "server" / "mcp" | ✅ Yes |
| "log" / "logs" / "where" | ✅ Yes |
| "pool exec" / "non-interactive" / "automated" | ✅ Yes |
| "editor" / "Zed" / "JetBrains" / "Neovim" / "ACP" | ✅ Yes |
| "agent server" / "connect" / "remote" | ✅ Yes |
| "configure" / "settings" / "sandbox" | ✅ Yes |
| "login" / "auth" / "authentication" | ✅ Yes |
| "troubleshoot" / "fix" / "error" / "not working" | ✅ Yes |
| "update" / "upgrade" / "version" | ✅ Yes |
| "secret" / "credential" / "token" | ✅ Yes |

---
## 📋 Available Skills in This Repository

Skills available via GitHub import at `https://github.com/sirisakboy/sell/tree/main/.claude/skills/`:

| Skill | Version | Description |
|-------|---------|-------------|
| `MotorBoy-ECU` | v2.3.0 | Honda motorcycle ECU reverse-engineering toolkit |
| `advanced-coding` | v1.3.0 | Advanced coding assistant with architecture expertise |
| `super-coding` | v1.3.0 | Silent-mode coding + frontend design assistant |
| `codex` | v1.0.0 | XDF map parser + Pollinations AI API integration |
| `pool-product-reference` | v0.3.1 | This skill — Poolside CLI reference |
| `skill-creator` | v0.3.0 | Guide for creating new skills |
| `configure-sandbox` | v0.2.0 | Sandbox configuration guide |

### How to Add a Skill

```bash
# Via web UI: Paste any of these URLs into "Add skill" → "Import from GitHub":
https://github.com/sirisakboy/sell/tree/main/.claude/skills/MotorBoy-ECU/
https://github.com/sirisakboy/sell/tree/main/.claude/skills/codex/
https://github.com/sirisakboy/sell/tree/main/.claude/skills/advanced-coding/
# ... etc for all 7 skills
```

Skills imported from GitHub are **read-only** — updates sync from the original source automatically.

---
## 🛠️ Optimizations Applied (v0.3.1)

| Enhancement | Impact |
|------------|--------|
| **Quick Answer Framework** (5 steps) | Consistent, fast response flow with CLI fallback |
| **Dual-URL table** | Both reader-facing + markdown source URLs side-by-side |
| **Current commands table** | Verified against `pool --help` (v1.0.13) — accurate commands only |
| **Key flags table** | 8 new flags documented (`-w/--worktree`, `-q/--prompt-queue`, `--sandbox`, etc.) |
| **Key config paths table** | Config, logs, credentials, trajectories paths |
| **Common question patterns** | Quick-match table with 12 trigger patterns |
| **Quick Command Reference** | 13 most-used commands + purpose |
| **Quick Match Keywords** | Instant trigger detection (12 keywords) |
| **Available skills table** | All 7 repo skills with import URLs |
| **CLI Fallback section** | Use `pool --help` / `pool config` when docs are stale |
| **Fetch priority** | `web_fetch` → `curl` → `wget` fallback path |
| **Once-per-conversation rule** | Avoids redundant fetches (memory-efficient) |
| **Version bump** | v0.3.0 → v0.3.1 (updated CLI reference + skill directory) |
| **Removed stale commands** | `pool skills`, `pool sandbox`, `pool doctor`, `pool logs` (not in v1.0.13) |
