#!/bin/bash
# Optimize system for speed, stability, and prevent interruptions.
# Logs to /var/log/system-edition.log

LOG_FILE="/var/log/system-edition.log"

log() {
    echo "$(date '+%Y-%m-%d %H:%M:%S') - $1" | sudo tee -a "$LOG_FILE"
}

log "Starting system optimization..."

# 1. Disable Wi-Fi Power Save
WIFI_DEV=$(nmcli -t -f DEVICE device | grep -E '^wl' | head -n 1)
if [ -n "$WIFI_DEV" ]; then
    sudo iw dev "$WIFI_DEV" set power_save off
    log "Disabled power save for $WIFI_DEV"
else
    log "No Wi-Fi device found."
fi

# 2. Disable Screen Timeout
# Assuming X11 environment
if command -v xset &> /dev/null; then
    xset s off
    xset -dpms
    log "Disabled X11 screen saver and DPMS."
fi

# 3. System Stability (Sysctl tweaks)
# Note: These are example tweaks for low-latency/server-like stability.
# Adjust as per specific needs.
sudo sysctl -w vm.swappiness=10 &> /dev/null
sudo sysctl -w vm.vfs_cache_pressure=50 &> /dev/null
log "Applied sysctl tweaks (vm.swappiness=10, vm.vfs_cache_pressure=50)"

log "Optimization complete."
