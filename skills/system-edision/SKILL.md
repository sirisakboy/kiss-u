---
name: system-edition
description: Optimize system environment for minimal CPU, RAM, storage usage, maximum stability, prevent interruptions, and optimize memory/swap usage.
metadata:
  version: "1.2.0"
  cpu-optimized: true
  ram-optimized: true
  storage-optimized: true
  security-hardened: true
  interruptions-prevented: true
  memory-swap-optimized: true
---
# System Edition Skill (v1.2.0)

## Optimization Workflow
Use this skill to optimize system performance, manage memory usage, and prevent unwanted interruptions.

### 1. General Optimization (Performance, Memory, & Interruptions)
Run the provided optimization script to apply performance/memory tweaks and prevent interruptions:
```bash
bash /home/boy/fuck-u/skills/system-edision/scripts/optimize_system.sh
```

### 2. Manual Configuration (Advanced)
- **Memory Optimization:** Edit `scripts/optimize_system.sh` to adjust `sysctl` parameters.
- **zRAM:** Install `zram-tools` (`sudo apt install zram-tools`) for effective memory compression.

## 5‑Phase Protocol
1. **INTAKE** – parse goal, target OS, required services, security level.
2. **ENV CHECK** – verify sudo access, current sysctl, RAM/Swap usage (`free -h`, `swapon --show`).
3. **PLAN** – generate minimal‑resource config:
   - disable unnecessary services (`systemctl disable <svc>`)
   - apply low‑latency/memory-efficient sysctl tweaks (e.g., `vm.swappiness=10`)
   - enable ulimit hardening, auditd, SELinux/AppArmor profiles.
4. **EXECUTE** – apply changes, reload daemons, run `sysctl -p`, run `optimize_system.sh`.
5. **POST** – output summary using exact template:
```
📊 TASK SUMMARY
- Objective: Optimized system resources, hardened security, prevented interruptions, and optimized memory/swap.
- Status: Success / Partial / Failed
- Changes Applied: [list services disabled, sysctl params, security tools, optimization script results]
🔍 EVALUATION & OPTIMIZATION
- CPU impact: estimated -X% load, RAM impact: -Y MB, Storage saved: -Z MB.
- Security posture: hardened (auditd enabled, SELinux enforcing).
- Interruptions: prevented (Wi-Fi power save disabled, screen timeout disabled).
- Memory/Swap: optimized (swappiness tuned).
- Issues: [any failures]
💡 RECOMMENDATIONS
- Schedule regular audit (`cron`), monitor with `top`/`htop`.
- Consider installing zRAM for memory compression.
```

## Rules
- Must run with sudo.
- Do not disable essential services (core, network, ssh).
- Log each command to `/var/log/system-edition.log`.
- No user interaction; abort on error with clear message.

