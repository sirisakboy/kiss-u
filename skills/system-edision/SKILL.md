---
name: system-edition
description: Optimize system environment for minimal CPU, RAM, storage usage, maximum stability, and prevent interruptions (screen timeout/Wi-Fi disconnection).
metadata:
  version: "1.1.0"
  cpu-optimized: true
  ram-optimized: true
  storage-optimized: true
  security-hardened: true
  interruptions-prevented: true
---
# System Edition Skill (v1.1.0)

## Optimization Workflow
Use this skill to optimize system performance and prevent unwanted interruptions (e.g., screen timeouts, Wi-Fi disconnection).

### 1. General Optimization (Performance & Interruptions)
Run the provided optimization script to apply performance tweaks and prevent interruptions:
```bash
bash /home/boy/fuck-u/skills/system-edision/scripts/optimize_system.sh
```

### 2. Manual Configuration (Advanced)
If specific settings need adjustment, edit `scripts/optimize_system.sh` directly.

## 5‑Phase Protocol
1. **INTAKE** – parse goal, target OS, required services, security level.
2. **ENV CHECK** – verify sudo access, current sysctl, enabled services.
3. **PLAN** – generate minimal‑resource config:
   - disable unnecessary services (`systemctl disable <svc>`)
   - apply low‑latency sysctl tweaks (e.g., `vm.swappiness=10`)
   - enable ulimit hardening, auditd, SELinux/AppArmor profiles.
4. **EXECUTE** – apply changes, reload daemons, run `sysctl -p`, run `optimize_system.sh`.
5. **POST** – output summary using exact template:
```
📊 TASK SUMMARY
- Objective: Optimized system resources, hardened security, and prevented interruptions.
- Status: Success / Partial / Failed
- Changes Applied: [list services disabled, sysctl params, security tools, optimization script results]
🔍 EVALUATION & OPTIMIZATION
- CPU impact: estimated -X% load, RAM impact: -Y MB, Storage saved: -Z MB.
- Security posture: hardened (auditd enabled, SELinux enforcing).
- Interruptions: prevented (Wi-Fi power save disabled, screen timeout disabled).
- Issues: [any failures]
💡 RECOMMENDATIONS
- Schedule regular audit (`cron`), monitor with `top`/`htop`.
```

## Rules
- Must run with sudo.
- Do not disable essential services (core, network, ssh).
- Log each command to `/var/log/system-edition.log`.
- No user interaction; abort on error with clear message.

