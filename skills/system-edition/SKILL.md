---
name: system-edition
description: Optimize a Linux system for minimal CPU, RAM & storage usage, maximum stability, interruption-free operation, and memory/swap efficiency.
metadata:
  version: "1.3.0"
  language: en
  cpu-optimized: true
  ram-optimized: true
  storage-optimized: true
  security-hardened: true
  interruptions-prevented: true
  memory-swap-optimized: true
  icon: "⚙️"
  tags:
    - linux
    - performance
    - stability
    - sysctl
    - memory
    - swap
    - zram
    - cpu-governor
  import-mode: read-only
  sync: auto-from-source
---
# System Edition Skill (Optimized v1.3.0)

## Overview
The **System Edition** skill turns an ordinary Linux box into a lean, stable,
interruption-free workstation/server. It targets **minimal CPU, RAM & storage
usage**, **maximum stability**, and **memory/swap efficiency** — ideal for
long-running sessions, headless servers, or a laptop that should never
stutter or wake up mid-work.

| Area | What it does | Default |
|------|--------------|---------|
| **CPU** | Governor + boost + scheduler tunables | `ondemand`, boost off |
| **RAM/Swap** | swappiness/cache pressure, dirty_ratio, zRAM | `vm.swappiness=10` |
| **Storage** | apt clean, autoremove, journal vacuum, old logs | journal <= 2d |
| **Network** | TCP buffers, BBR, Fast Open, MTU probing | `bbr` congestion |
| **Interruptions** | Wi-Fi power-save, DPMS, lid/idle auto-suspend, crash daemons | disabled |
| **Security** | kexec, dmesg, kptr, perf, core-dump | hardened |

## Productivity — Shell
To speed up shell operations and get a Kali-like appearance, we use `zsh-autosuggestions`, `zsh-syntax-highlighting`, and the `powerlevel10k` theme for Oh My Zsh. Note that these require the Zsh shell.

### Setup
1. Install Oh My Zsh (if not already installed):
   ```bash
   sh -c "$(curl -fsSL https://raw.githubusercontent.com/ohmyzsh/ohmyzsh/master/tools/install.sh)"
   ```

2. Clone the plugins and theme into the Oh My Zsh custom directory:
   ```bash
   git clone https://github.com/zsh-users/zsh-autosuggestions ${ZSH_CUSTOM:-~/.oh-my-zsh/custom}/plugins/zsh-autosuggestions
   git clone https://github.com/zsh-users/zsh-syntax-highlighting.git ${ZSH_CUSTOM:-~/.oh-my-zsh/custom}/plugins/zsh-syntax-highlighting
   git clone --depth=1 https://github.com/romkatv/powerlevel10k.git ${ZSH_CUSTOM:-~/.oh-my-zsh/custom}/themes/powerlevel10k
   ```

3. Enable them and set the theme in `~/.zshrc`:
   ```bash
   ZSH_THEME="powerlevel10k/powerlevel10k"
   plugins=(git zsh-autosuggestions zsh-syntax-highlighting)
   ```

4. Apply changes (must be run within zsh):
   ```zsh
   source ~/.zshrc
   ```
   *Follow the on-screen configuration wizard to customize the theme.*

## Quick Start
```bash
# 1. Preview — no root, no changes applied (safe to run anywhere)
bash scripts/optimize_system.sh --dry-run --skip-zram

# 2. Apply everything (requires sudo/root)
sudo bash scripts/optimize_system.sh

# 3. Apply everything AND persist sysctl across reboots
sudo bash scripts/optimize_system.sh --all --persistent
```

## CLI Reference
Run `bash scripts/optimize_system.sh --help` for the full, always-up-to-date
reference. Condensed:

```bash
sudo bash scripts/optimize_system.sh [CATEGORY...] [OPTIONS]

CATEGORIES (run only what you need):
  --cpu              CPU governor/boost + scheduler tunables
  --ram              vm.swappiness/cache pressure + zRAM
  --storage          apt clean, journal vacuum, old logs
  --network          TCP buffer + congestion control tuning
  --interruptions    Wifi/DPMS/screen timeout + auto-suspend + crash daemons
  --security         kexec/dmesg/kptr/perf/core-dump hardening
  --all              Run every category (default when no category given)

OPTIONS:
  --dry-run          Preview every change without applying (no root needed)
  --persistent       Also write sysctl to /etc/sysctl.d/99-system-edition.conf
  --governor NAME    CPU governor: ondemand | performance | powersave
  --skip-zram        Do not attempt to enable zRAM compression
  --quiet, -q        Suppress console output (still logged)
  --help, -h         Show help
```

> ⚠️ **Rules**
> - Real runs **must** run with `sudo` (root). `--dry-run` needs no root.
> - Do not disable essential services (core, network, ssh).
> - Every action is appended to `/var/log/system-edition.log`.

## Script location
The optimizer lives at:

```
scripts/optimize_system.sh
```

Edit thresholds (governor, zRAM size, swappiness) directly in the script for
your hardware.

## Optimization Details

### CPU — efficiency + stability
- Sets the CPU frequency governor (default `ondemand`) to balance power and responsiveness.
- Disables CPU **boost** to avoid thermal throttling and unpredictable frequency spikes.
- `kernel.sched_migration_cost_ns=5000000` — smooth load migration across cores.
- `kernel.sched_autogroup_enabled=0` — predictable, latency-friendly scheduling.

### RAM & Swap — keep apps in RAM
- `vm.swappiness=10` — keeps application data in RAM over swap.
- `vm.vfs_cache_pressure=50` — retains kernel VFS/dentry cache.
- `vm.dirty_ratio=10` / `vm.dirty_background_ratio=5` — reduces sudden writeback stalls.
- `vm.overcommit_memory=1` — optimistic allocation suited to interactive workstations.
- **zRAM** auto-detection; creates a 2 GB `lz4` compressed swap device when
  available. Use `--skip-zram` to disable.
- Drops the page cache at the end of a real run.

### Storage — reclaim space
- `apt-get clean` + `apt-get autoremove` (orphans).
- `journalctl --vacuum-time=2d` and `--vacuum-size=100M`.
- Removes rotated log archives older than 14 days (`/var/log/*.gz`, `*.[0-9]`).

### Network — lower latency
- `net.core.rmem_max` / `wmem_max` = 16 MB.
- `tcp_rmem` / `tcp_wmem` tuned for large auto-tuning buffers.
- `tcp_congestion_control=bbr` — lower-latency control (kernel >= 4.9).
- `tcp_fastopen=3`, `tcp_mtu_probing=1`.

### Interruptions — never break focus
- Disables Wi-Fi power-save (`iw set power_save off`).
- Disables X11 screensaver + DPMS (`xset s off -dpms`).
- `logind.conf`: `HandleLidSwitch=ignore`, `IdleAction=ignore`, `IdleActionSec=0`.
- Disables crash/reporting daemons: `apport`, `whoopsie`, `avahi-daemon`
  (and masks `accounts-daemon`).

### Security hardening — stability-focused
- `kernel.kexec_load_disabled=1` — blocks kexec kernel replaces.
- `kernel.dmesg_restrict=1`, `kernel.kptr_restrict=2`, `kernel.perf_event_paranoid=2`.
- `fs.suid_dumpable=0`, `kernel.core_pattern=pipe|/bin/false` — no core dumps to disk.

## 5‑Phase Protocol
1. **INTAKE** – parse goal, target OS, required services, security level.
2. **ENV CHECK** – verify sudo access, current sysctl, RAM/Swap usage
   (`free -h`, `swapon --show`).
3. **PLAN** – generate minimal-resource config:
   - disable unnecessary services (`systemctl disable <svc>`)
   - apply low-latency / memory-efficient sysctl tweaks
   - enable ulimit hardening, auditd, SELinux/AppArmor profiles.
4. **EXECUTE** – apply changes (run `optimize_system.sh`), reload daemons
   (`sysctl -p`), then verify.
5. **POST** – output summary using the exact template below.

```
📊 TASK SUMMARY
- Objective: Optimized system resources, hardened security, prevented interruptions, and optimized memory/swap.
- Status: Success / Partial / Failed
- Changes Applied: [list services disabled, sysctl params, security tools, script results]
🔍 EVALUATION & OPTIMIZATION
- CPU impact: estimated -X% load, RAM impact: -Y MB, Storage saved: -Z MB.
- Security posture: hardened (auditd enabled, SELinux enforcing).
- Interruptions: prevented (Wi-Fi power save disabled, screen timeout disabled).
- Memory/Swap: optimized (swappiness tuned, zRAM active).
- Issues: [any failures]
💡 RECOMMENDATIONS
- Schedule a weekly cron audit; monitor with top/htop.
- Keep zRAM enabled; switch governor to powersave on battery.
- Persist settings: sudo bash scripts/optimize_system.sh --persistent
- Next Action: [concrete next step]
```

## Version History
| Version | Notes |
|---------|-------|
| 1.3.0 | Full CLI overhaul: 6 categories, --dry-run/--persistent/--governor/--skip-zram/--quiet, CPU governor+boost+scheduler, TCP/BBR tuning, zRAM auto-detect, logind/lid/idle hardening, persistent sysctl, safe help/dry-run preview |
| 1.2.0 | Added Wi-Fi power-save, screen timeout, sysctl tweaks (swappiness/cache pressure), zRAM guidance |
| 1.1.0 | Added optimization script for stability + interruption prevention |
| 1.0.0 | Initial CPU/RAM/storage optimization + security hardening |
