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
if command -v xset &> /dev/null; then
    xset s off
    xset -dpms
    log "Disabled X11 screen saver and DPMS."
fi

# 3. System Stability (Sysctl tweaks)
# vm.swappiness=10: Lower value favors keeping apps in RAM.
# vm.vfs_cache_pressure=50: Encourages kernel to keep vfs cache.
sudo sysctl -w vm.swappiness=10 &> /dev/null
sudo sysctl -w vm.vfs_cache_pressure=50 &> /dev/null
log "Applied sysctl tweaks (vm.swappiness=10, vm.vfs_cache_pressure=50)"

# 4. RAM/Swap Optimization (Advice)
# Note: Enabling zRAM is highly recommended for low-RAM systems.
# Consider installing 'zram-tools' or 'zram-config'.
log "RAM/Swap Optimization: Suggest installing zRAM for better memory compression."

log "Optimization complete."
