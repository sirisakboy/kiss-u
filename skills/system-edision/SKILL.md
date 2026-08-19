---
name: system-edition
description: Optimize system environment for minimal CPU, RAM, storage usage and maximum security.
metadata:
  version: "1.0.0"
  cpu-optimized: true
  ram-optimized: true
  storage-optimized: true
  security-hardened: true
---
# System Edition Skill (v1.0.0)

## 5‑Phase Protocol
1. **INTAKE** – parse goal, target OS, required services, security level.
2. **ENV CHECK** – verify sudo access, current sysctl, enabled services.
3. **PLAN** – generate minimal‑resource config:
   - disable unnecessary services (`systemctl disable <svc>`)
   - apply low‑latency sysctl tweaks (e.g., `vm.swappiness=10`)
   - enable ulimit hardening, auditd, SELinux/AppArmor profiles.
4. **EXECUTE** – apply changes, reload daemons, run `sysctl -p`.
5. **POST** – output summary using exact template:
```
📊 TASK SUMMARY
- Objective: Optimized system resources and hardened security.
- Status: Success / Partial / Failed
- Changes Applied: [list services disabled, sysctl params, security tools]
🔍 EVALUATION & OPTIMIZATION
- CPU impact: estimated -X% load, RAM impact: -Y MB, Storage saved: -Z MB.
- Security posture: hardened (auditd enabled, SELinux enforcing).
- Issues: [any failures]
💡 RECOMMENDATIONS
- Schedule regular audit (`cron`), monitor with `top`/`htop`.
```

## Rules
- Must run with sudo.
- Do not disable essential services (core, network, ssh).
- Log each command to `/var/log/system-edition.log`.
- No user interaction; abort on error with clear message.
---
