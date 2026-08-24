#!/bin/bash
# =============================================================================
# System Edition Optimizer v1.3.0
# -----------------------------------------------------------------------------
# Optimize a Linux workstation/server for: minimal CPU, RAM & storage usage,
# maximum stability, prevention of interruptions, and memory/swap efficiency.
#
# Run with --help to see every available option.
# =============================================================================
set -uo pipefail

# -----------------------------------------------------------------------------
# Configuration
# -----------------------------------------------------------------------------
LOG_FILE="/var/log/system-edition.log"
SYSCTL_PERSIST_DIR="/etc/sysctl.d"
SYSCTL_PERSIST_FILE="${SYSCTL_PERSIST_DIR}/99-system-edition.conf"
SYSTEMD_LOGIND_CONF="/etc/systemd/logind.conf"

DRY_RUN=0
QUIET=0
PERSISTENT=0
DO_CPU=0
DO_RAM=0
DO_STORAGE=0
DO_NETWORK=0
DO_INTERRUPTIONS=0
DO_SECURITY=0
RUN_ALL=0
CPU_GOVERNOR="ondemand"
ZRAM_DEVICES=""
SKIP_ZRAM=0

# -----------------------------------------------------------------------------
# Logging helpers
# -----------------------------------------------------------------------------
log() {
    local level="$1"
    shift
    local msg="$*"
    local line
    line="$(date '+%Y-%m-%d %H:%M:%S') [${level}] ${msg}"
    if [ "$QUIET" -eq 0 ]; then
        echo "$line"
    fi
    # Only persist to file when actually applying changes (not during dry-run)
    if [ "$DRY_RUN" -eq 0 ]; then
        if [ "$(id -u)" -eq 0 ]; then
            echo "$line" >> "$LOG_FILE" 2>/dev/null || true
        else
            sudo bash -c "echo '$line' >> '$LOG_FILE'" 2>/dev/null || true
        fi
    fi
}

info()    { log "INFO"    "$*"; }
warn()    { log "WARN"    "$*"; }
success() { log "OK"      "$*"; }
dry()     { log "DRY-RUN" "$*"; }

# -----------------------------------------------------------------------------
# Runtime / privilege checks
# -----------------------------------------------------------------------------
require_root_effective() {
    if [ "$(id -u)" -ne 0 ] && [ "$DRY_RUN" -eq 0 ]; then
        warn "This script must run as root (or with sudo) to apply kernel changes."
        warn "Re-run with: sudo $0 $*"
        exit 1
    fi
}

sysctl_set() {
    # sysctl_set <key> <value> <description>
    local key="$1" val="$2" desc="$3"
    local current
    current="$(sysctl -n "$key" 2>/dev/null || echo "n/a")"
    if [ "$current" = "$val" ]; then
        info "${desc} already set (${key} = ${val})"
        return 0
    fi
    if [ "$DRY_RUN" -eq 1 ]; then
        dry "WILL set ${key} = ${val}  (current: ${current}) — ${desc}"
        return 0
    fi
    if sysctl -w "$key=$val" >/dev/null 2>&1; then
        success "Set ${key} = ${val} — ${desc}"
        if [ "$PERSISTENT" -eq 1 ]; then
            echo "${key} = ${val}" >> "$SYSCTL_PERSIST_FILE" 2>/dev/null \
                && dry "(not actually dry: persisted to ${SYSCTL_PERSIST_FILE})" \
                || warn "Could not persist ${key} to ${SYSCTL_PERSIST_FILE}"
        fi
    else
        warn "Failed to set ${key} = ${val} (not available on this kernel)"
    fi
}

systemd_service_state() {
    # systemd_service_state <service> <state: disable|mask> <reason>
    local svc="$1" state="$2" reason="$3"
    if ! command -v systemctl >/dev/null 2>&1; then
        warn "systemctl not found; cannot manage ${svc}"
        return 0
    fi
    if ! systemctl list-unit-files "${svc}.service" >/dev/null 2>&1; then
        info "Service '${svc}' not present — skipping (${reason})"
        return 0
    fi
    if [ "$DRY_RUN" -eq 1 ]; then
        dry "WILL ${state} ${svc}.service — ${reason}"
        return 0
    fi
    if systemctl "$state" "${svc}.service" >/dev/null 2>&1; then
        success "Service '${svc}' ${state}d — ${reason}"
    else
        warn "Could not ${state} '${svc}' (already stopped/removed?)"
    fi
}

# -----------------------------------------------------------------------------
# CPU optimization
# -----------------------------------------------------------------------------
optimize_cpu() {
    info "=== CPU optimization (efficiency + stability) ==="
    # 1. Governor
    if [ -d /sys/devices/system/cpu/cpu0/cpufreq ]; then
        if [ "$DRY_RUN" -eq 1 ]; then
            dry "WILL set CPU governor to '${CPU_GOVERNOR}'"
        else
            if command -v cpupower >/dev/null 2>&1; then
                cpupower frequency-set -g "$CPU_GOVERNOR" 2>/dev/null \
                    && success "CPU governor -> ${CPU_GOVERNOR} (cpupower)" \
                    || warn "cpupower could not set governor"
            elif command -v cpufreq-set >/dev/null 2>&1; then
                for cpu_dir in /sys/devices/system/cpu/cpu[0-9]*; do
                    cpufreq-set -c "${cpu_dir##*/cpu}" -g "$CPU_GOVERNOR" 2>/dev/null
                done
                success "CPU governor -> ${CPU_GOVERNOR} (cpufreq-set)"
            else
                warn "No CPU frequency governor tool (cpupower/cpufreq-set) available"
            fi
        fi
    else
        info "No cpufreq driver exposed; skipping governor tuning"
    fi

    # 2. Disable CPU boost (prevents thermal throttling -> more stable)
    local boost_file="/sys/devices/system/cpu/cpufreq/boost"
    if [ -w "$boost_file" ] || [ "$DRY_RUN" -eq 1 ]; then
        local cur_boost
        cur_boost="$(cat "$boost_file" 2>/dev/null || echo "?")"
        if [ "$cur_boost" = "0" ]; then
            info "CPU boost already disabled"
        elif [ "$DRY_RUN" -eq 1 ]; then
            dry "WILL disable CPU boost (file: ${boost_file}, current: ${cur_boost})"
        else
            echo 0 | sudo tee "$boost_file" >/dev/null 2>&1 \
                && success "CPU boost disabled" \
                || warn "Could not disable CPU boost"
        fi
    else
        info "CPU boost file not available; skipping"
    fi

    # 3. Scheduler / kernel tunables
    sysctl_set "kernel.sched_migration_cost_ns" "5000000" "smooth CPU migration"
    sysctl_set "kernel.sched_autogroup_enabled" "0" "disable autogroup (predictable scheduling)"
}

# -----------------------------------------------------------------------------
# RAM / Swap optimization
# -----------------------------------------------------------------------------
optimize_ram() {
    info "=== RAM & Swap optimization (efficiency) ==="
    sysctl_set "vm.swappiness" "10" "favor keeping apps in RAM over swap"
    sysctl_set "vm.vfs_cache_pressure" "50" "encourage kernel to keep VFS cache"
    sysctl_set "vm.dirty_ratio" "10" "reduce sudden writeback stalls"
    sysctl_set "vm.dirty_background_ratio" "5" "start background writeback earlier"
    sysctl_set "vm.overcommit_memory" "1" "optimistic memory allocation (workstations)"

    # zRAM auto-detection / management
    if [ "$SKIP_ZRAM" -eq 1 ]; then
        info "zRAM management skipped (--skip-zram)"
    else
        if [ -z "$ZRAM_DEVICES" ] && [ "$DRY_RUN" -eq 0 ] && [ "$QUIET" -eq 0 ]; then
            if modinfo zram >/dev/null 2>&1; then
                ZRAM_DEVICES="$(ls /dev/zram* 2>/dev/null | wc -l)"
            fi
        fi
        if [ -n "$ZRAM_DEVICES" ]; then
            info "zRAM already active (${ZRAM_DEVICES} device(s))"
        else
            if [ "$DRY_RUN" -eq 1 ]; then
                dry "WILL enable zRAM (memory compression) — install 'zram-tools' if missing"
            else
                if command -v zramctl >/dev/null 2>&1; then
                    zramctl --find --size 2G --label zram0 2>/dev/null \
                        && mkswap /dev/zram0 2>/dev/null && swapon /dev/zram0 2>/dev/null \
                        && success "zRAM compression enabled (2G)" \
                        || warn "zRAM setup failed"
                elif modinfo zram >/dev/null 2>&1; then
                    modprobe zram num_devices=1 2>/dev/null
                    echo lz4 > /sys/block/zram0/comp_algorithm 2>/dev/null || true
                    echo 2G > /sys/block/zram0/disksize 2>/dev/null || true
                    mkswap /dev/zram0 2>/dev/null && swapon /dev/zram0 2>/dev/null \
                        && success "zRAM compression enabled via module" \
                        || warn "zRAM module setup failed"
                else
                    warn "zRAM unavailable (install 'zram-tools' and try --persistent)"
                fi
            fi
        fi
    fi

    # Drop page cache (runtime only)
    if [ "$DRY_RUN" -eq 1 ]; then
        dry "WILL drop page cache (echo 1 > /proc/sys/vm/drop_caches)"
    elif [ "$(id -u)" -eq 0 ]; then
        sync && echo 1 > /proc/sys/vm/drop_caches 2>/dev/null \
            && success "Page cache dropped" || warn "Could not drop cache"
    fi
}

# -----------------------------------------------------------------------------
# Storage cleanup
# -----------------------------------------------------------------------------
optimize_storage() {
    info "=== Storage cleanup ==="
    if [ "$DRY_RUN" -eq 1 ]; then
        dry "WILL: apt-get clean + autoremove, journal vacuum (2d), clean old logs"
        return 0
    fi
    if command -v apt-get >/dev/null 2>&1; then
        apt-get clean >/dev/null 2>&1 && success "apt package cache cleaned" || warn "apt clean failed"
        apt-get autoremove -y >/dev/null 2>&1 && success "Removed orphaned packages" || warn "autoremove had issues"
    else
        info "apt-get not found; skipping package cleanup"
    fi

    if command -v journalctl >/dev/null 2>&1; then
        journalctl --vacuum-time=2d >/dev/null 2>&1 && success "Journal pruned (older than 2d)" || warn "-journal vacuum failed"
        journalctl --vacuum-size=100M >/dev/null 2>&1 || true
    else
        info "journalctl not found; skipping journal cleanup"
    fi

    # Remove rotated/old log archives
    local removed=0
    for f in /var/log/*.gz /var/log/*.[0-9] /var/log/*log.[0-9]*; do
        [ -e "$f" ] || continue
        local age
        age=$(find "$f" -mtime +14 2>/dev/null | wc -l)
        if [ "$age" -gt 0 ]; then
            rm -f "$f" && removed=$((removed+1))
        fi
    done
    [ "$removed" -gt 0 ] && success "Removed ${removed} old log archives (>14 days)" || info "No old log archives to remove"
}

# -----------------------------------------------------------------------------
# Network tuning (lower latency, stable buffers)
# -----------------------------------------------------------------------------
optimize_network() {
    info "=== Network tuning ==="
    sysctl_set "net.core.rmem_max" "16777216" "larger receive buffer"
    sysctl_set "net.core.wmem_max" "16777216" "larger send buffer"
    sysctl_set "net.ipv4.tcp_rmem" "4096 87380 16777216" "TCP read buffer auto-tuning"
    sysctl_set "net.ipv4.tcp_wmem" "4096 65536 16777216" "TCP write buffer auto-tuning"
    sysctl_set "net.ipv4.tcp_congestion_control" "bbr" "lower-latency congestion control (if available)"
    sysctl_set "net.ipv4.tcp_fastopen" "3" "TCP Fast Open (both client & server)"
    sysctl_set "net.ipv4.tcp_mtu_probing" "1" "safe Path MTU discovery"
}

# -----------------------------------------------------------------------------
# Prevent interruptions (laptop/desktop friendliness)
# -----------------------------------------------------------------------------
prevent_interruptions() {
    info "=== Prevent interruptions ==="
    # Wi-Fi power save
    local wifi_dev
    wifi_dev=$(nmcli -t -f DEVICE device 2>/dev/null | grep -E '^w' | head -n1 | awk -F: '{print $2}')
    if [ -n "$wifi_dev" ]; then
        if [ "$DRY_RUN" -eq 1 ]; then
            dry "WILL disable Wi-Fi power save on '${wifi_dev}'"
        else
            sudo iw dev "$wifi_dev" set power_save off 2>/dev/null \
                && success "Wi-Fi power save disabled (${wifi_dev})" \
                || warn "Could not disable Wi-Fi power save"
        fi
    else
        info "No active Wi-Fi device found"
    fi

    # Screen / DPMS
    if [ "$DRY_RUN" -eq 1 ]; then
        dry "WILL disable X11 screensaver + DPMS, and set logind IdleAction=ignore"
    else
        if command -v xset >/dev/null 2>&1; then
            xset s off 2>/dev/null && xset -dpms 2>/dev/null \
                && success "X11 screensaver + DPMS disabled" \
                || warn "xset failed (no X session?)"
        else
            info "xset not available; skipping X11 screensaver"
        fi
    fi

    # logind: never auto-suspend on lid / idle
    if [ -w "$SYSTEMD_LOGIND_CONF" ] || [ "$DRY_RUN" -eq 1 ]; then
        local cur_lid
        cur_lid=$(grep -E '^#?HandleLidSwitch=' "$SYSTEMD_LOGIND_CONF" 2>/dev/null | head -1)
        if [ "$DRY_RUN" -eq 1 ]; then
            dry "WILL set HandleLidSwitch=ignore, IdleAction=ignore in ${SYSTEMD_LOGIND_CONF}"
        else
            sudo sed -i \
                -e 's/^#*HandleLidSwitch=.*/HandleLidSwitch=ignore/' \
                -e 's/^#*IdleAction=.*/IdleAction=ignore/' \
                -e 's/^#*IdleActionSec=.*/IdleActionSec=0/' \
                "$SYSTEMD_LOGIND_CONF" 2>/dev/null \
                && success "logind: lid switch & idle auto-suspend disabled" \
                || warn "Could not edit ${SYSTEMD_LOGIND_CONF}"
        fi
    else
        info "${SYSTEMD_LOGIND_CONF} not writable; skipping logind tuning"
    fi

    # Disable crash/auto-restart services that can interrupt work
    if [ "$QUIET" -eq 0 ]; then
        systemd_service_state "apport"      "disable" "crash reporter can pop up"
        systemd_service_state "whoopsie"     "disable" "error-reporting daemon"
        systemd_service_state "accounts-daemon" "mask" "reduces background state churn"
        systemd_service_state "avahi-daemon" "disable" "zeroconf discovery noise"
    fi
}

# -----------------------------------------------------------------------------
# Security hardening (stability = no surprise kexec/panic behaviour)
# -----------------------------------------------------------------------------
harden_security() {
    info "=== Security hardening (stability-focused) ==="
    sysctl_set "kernel.kexec_load_disabled" "1" "prevent kexec-based kernel replaces"
    sysctl_set "kernel.dmesg_restrict" "1" "hide kernel logs from unprivileged users"
    sysctl_set "kernel.kptr_restrict" "2" "hide kernel pointer addresses"
    sysctl_set "kernel.perf_event_paranoid" "2" "restrict perf events"
    sysctl_set "fs.suid_dumpable" "0" "no setuid core dumps"
    sysctl_set "kernel.core_pattern" "pipe|/bin/false" "send core dumps to /dev/null"
}

# -----------------------------------------------------------------------------
# Summary
# -----------------------------------------------------------------------------
show_summary() {
    info "=== Summary ==="
    if [ "$PERSISTENT" -eq 1 ] && [ "$DRY_RUN" -eq 0 ]; then
        info "Persistent config written to: ${SYSCTL_PERSIST_FILE}"
    fi
    success "System optimization complete. Log: ${LOG_FILE}"
}

# -----------------------------------------------------------------------------
# Help
# -----------------------------------------------------------------------------
show_help() {
    cat <<'EOF'
System Edition Optimizer v1.3.0
Optimize a Linux system for minimal CPU/RAM/storage usage, stability,
and interruption-free operation.

USAGE:
  sudo optimize_system.sh [OPTIONS] [CATEGORY...]

CATEGORIES (run only specific areas):
  --cpu              CPU governor/boost + scheduler tunables
  --ram              vm.swappiness/cache pressure + zRAM
  --storage          apt clean, journal vacuum, old logs
  --network          TCP buffer + congestion control tuning
  --interruptions    Wifi/DPMS/screen timeout + auto-suspend + crash daemons
  --security         kexec/dmesg/kptr/perf/core-dump hardening

OPTIONS:
  --all              Run every category (default when no category given)
  --dry-run          Preview every change without applying (no root needed)
  --persistent       Also write sysctl settings to /etc/sysctl.d/99-system-edition.conf
  --governor NAME    CPU governor: ondemand | performance | powersave (default: ondemand)
  --skip-zram        Do not attempt to enable zRAM compression
  --quiet / -q       Suppress console output (still logs to ${LOG_FILE})
  --help / -h        Show this help

EXAMPLES:
  sudo ./optimize_system.sh                       # optimize everything
  sudo ./optimize_system.sh --ram --storage       # only RAM + storage
  ./optimize_system.sh --dry-run                  # preview, no root needed
  sudo ./optimize_system.sh --all --persistent    # everything + persistent config

LOGS: /var/log/system-edition.log
EOF
}

# -----------------------------------------------------------------------------
# Argument parsing
# -----------------------------------------------------------------------------
parse_args() {
    if [ "$#" -eq 0 ]; then
        RUN_ALL=1
        return 0
    fi
    while [ "$#" -gt 0 ]; do
        case "$1" in
            --all) RUN_ALL=1 ;;
            --cpu) DO_CPU=1 ;;
            --ram) DO_RAM=1 ;;
            --skip-zram) SKIP_ZRAM=1 ;;
            --storage) DO_STORAGE=1 ;;
            --network) DO_NETWORK=1 ;;
            --interruptions) DO_INTERRUPTIONS=1 ;;
            --security) DO_SECURITY=1 ;;
            --dry-run) DRY_RUN=1 ;;
            --persistent) PERSISTENT=1 ;;
            --governor)
                shift; CPU_GOVERNOR="${1:-ondemand}" ;;
            --quiet|-q) QUIET=1 ;;
            --help|-h) show_help; exit 0 ;;
            *) warn "Unknown option: $1"; show_help; exit 2 ;;
        esac
        shift
    done

    # If no category selected explicitly, assume --all
    if [ "$RUN_ALL" -eq 0 ] && [ "$((DO_CPU | DO_RAM | DO_STORAGE | DO_NETWORK | DO_INTERRUPTIONS | DO_SECURITY))" -eq 0 ]; then
        RUN_ALL=1
    fi
}

# -----------------------------------------------------------------------------
# Main
# -----------------------------------------------------------------------------
main() {
    parse_args "$@"

    if [ "$DRY_RUN" -eq 1 ]; then
        info "DRY-RUN mode: no changes will be applied (root not required)."
    else
        require_root_effective "$@"
    fi

    info "System Edition Optimizer v1.3.0 — starting"

    { [ "$RUN_ALL" -eq 1 ] || [ "$DO_CPU" -eq 1 ]; } && optimize_cpu
    { [ "$RUN_ALL" -eq 1 ] || [ "$DO_RAM" -eq 1 ]; } && optimize_ram
    { [ "$RUN_ALL" -eq 1 ] || [ "$DO_STORAGE" -eq 1 ]; } && optimize_storage
    { [ "$RUN_ALL" -eq 1 ] || [ "$DO_NETWORK" -eq 1 ]; } && optimize_network
    { [ "$RUN_ALL" -eq 1 ] || [ "$DO_INTERRUPTIONS" -eq 1 ]; } && prevent_interruptions
    { [ "$RUN_ALL" -eq 1 ] || [ "$DO_SECURITY" -eq 1 ]; } && harden_security

    show_summary
}

main "$@"
