#!/usr/bin/env bash
# ─────────────────────────────────────────────────────────────────────────────
# install.sh — OSRS Stats Display setup script
# Installs system + Python dependencies, downloads icons, and registers the
# systemd service so the display starts automatically on boot.
#
# Run as root (or with sudo):  sudo bash install.sh
# ─────────────────────────────────────────────────────────────────────────────
set -euo pipefail

# ── Helpers ──────────────────────────────────────────────────────────────────
RED='\033[0;31m'; GREEN='\033[0;32m'; YELLOW='\033[1;33m'; NC='\033[0m'
info()    { echo -e "${GREEN}[INFO]${NC}  $*"; }
warn()    { echo -e "${YELLOW}[WARN]${NC}  $*"; }
error()   { echo -e "${RED}[ERROR]${NC} $*" >&2; exit 1; }

# ── Must be root ─────────────────────────────────────────────────────────────
[[ $EUID -eq 0 ]] || error "Please run as root: sudo bash install.sh"

# ── Resolve the directory this script lives in ───────────────────────────────
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
info "Project directory: $SCRIPT_DIR"

# ── 1. System packages ───────────────────────────────────────────────────────
info "Updating package lists..."
apt-get update -qq

info "Installing system dependencies..."
apt-get install -y --no-install-recommends \
    python3 \
    python3-pip \
    python3-pygame \
    python3-requests \
    fonts-freefont-ttf \
    libdrm-dev \
    libgbm-dev

# ── 2. Python packages ───────────────────────────────────────────────────────
REQUIREMENTS="$SCRIPT_DIR/requirements.txt"
if [[ -f "$REQUIREMENTS" ]]; then
    info "Installing Python packages from requirements.txt..."
    pip3 install --quiet -r "$REQUIREMENTS"
else
    error "requirements.txt not found at $REQUIREMENTS"
fi

# ── 3. Create icons directory and download icons ─────────────────────────────
info "Creating icons directory..."
mkdir -p "$SCRIPT_DIR/icons"
chown "$SUDO_USER":"$SUDO_USER" "$SCRIPT_DIR/icons" 2>/dev/null || true

if [[ -f "$SCRIPT_DIR/download_icons.py" ]]; then
    info "Downloading skill icons from the OSRS wiki..."
    cd "$SCRIPT_DIR"
    python3 download_icons.py || warn "Some icons may have failed to download — the display will still work."
else
    warn "download_icons.py not found; skipping icon download."
fi

# ── 4. Systemd service file ───────────────────────────────────────────────────
SERVICE_NAME="osrs-display"
SERVICE_FILE="/etc/systemd/system/${SERVICE_NAME}.service"

# Determine the real (non-root) user running the install so we can set the
# service user correctly.  Falls back to "pi" which is common on Raspberry Pi.
RUN_AS="${SUDO_USER:-pi}"
info "Service will run as user: $RUN_AS"

info "Writing systemd service to $SERVICE_FILE..."
cat > "$SERVICE_FILE" <<EOF
[Unit]
Description=OSRS Stats Display
After=network-online.target
Wants=network-online.target

[Service]
User=$RUN_AS
WorkingDirectory=$SCRIPT_DIR

ExecStart=/usr/bin/python3 $SCRIPT_DIR/osrs_display.py

# Restart automatically if it crashes (network glitch, etc.)
Restart=on-failure
RestartSec=10

# Give the display time to initialise on slower Pi hardware
TimeoutStartSec=30

[Install]
WantedBy=multi-user.target
EOF

# ── 5. Enable and start the service ──────────────────────────────────────────
info "Reloading systemd daemon..."
systemctl daemon-reload

info "Enabling $SERVICE_NAME to start on boot..."
systemctl enable "$SERVICE_NAME"

info "Starting $SERVICE_NAME now..."
systemctl restart "$SERVICE_NAME" && \
    info "Service started successfully." || \
    warn "Service failed to start — check: journalctl -u $SERVICE_NAME -e"

# ── Done ─────────────────────────────────────────────────────────────────────
echo ""
echo -e "${GREEN}Installation complete!${NC}"
echo ""
echo "  Useful commands:"
echo "    sudo systemctl status  $SERVICE_NAME   # check status"
echo "    sudo systemctl restart $SERVICE_NAME   # restart"
echo "    sudo systemctl stop    $SERVICE_NAME   # stop"
echo "    journalctl -u          $SERVICE_NAME -f # live logs"
echo ""