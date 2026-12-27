#!/usr/bin/env bash
# ==============================================================================
# Need for Speed: Hot Pursuit Remastered (2020) — One-Command Linux Installer
# ==============================================================================
# Built for Ubuntu 24.04 LTS (Wine 10.20 Staging-TKG + DXVK v2.6.2 + GameMode).
# Designed to coexist cleanly alongside NFS Most Wanted (2005) — uses an
# isolated 64-bit Wine prefix, dedicated Wine 10.20 runner, separate Lutris
# slug, separate save backups, and its own GNOME Desktop + App Menu icon.
#
# Usage:
#   ./setup_linux.sh "/path/to/Need for Speed Hot Pursuit Remastered"
# ==============================================================================
set -euo pipefail

REPO_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
DEFAULT_GAME_DIR="$HOME/Downloads/Need-for-Speed-Hot-Pursuit-Remastered/Need for Speed Hot Pursuit Remastered"
GAME_DIR="${1:-$DEFAULT_GAME_DIR}"
GAME_EXE="$GAME_DIR/NFS11Remastered.exe"
PREFIX="${NFSHPR_PREFIX:-$HOME/Games/Prefixes/nfs-hot-pursuit-remastered}"

WINE_RUNNER_NAME="wine-10.20-staging-tkg-amd64"
WINE_RUNNER_URL="https://github.com/Kron4ek/Wine-Builds/releases/download/10.20/wine-10.20-staging-tkg-amd64.tar.xz"
LUTRIS_WINE_DIR="$HOME/.local/share/lutris/runners/wine"
WINE_BIN="$LUTRIS_WINE_DIR/$WINE_RUNNER_NAME/bin/wine"
WINESERVER_BIN="$LUTRIS_WINE_DIR/$WINE_RUNNER_NAME/bin/wineserver"

DXVK_VERSION="${DXVK_VERSION:-v2.6.2}"
LUTRIS_SLUG="nfs-hot-pursuit-remastered"

echo "======================================================================"
echo "  NFS: Hot Pursuit Remastered (2020) — Linux Setup"
echo "======================================================================"

if [[ ! -f "$GAME_EXE" ]]; then
    echo "[ERROR] NFS11Remastered.exe not found in: $GAME_DIR"
    echo "Usage: $0 \"/path/to/Need for Speed Hot Pursuit Remastered\""
    exit 1
fi

for cmd in curl tar vulkaninfo python3; do
    if ! command -v "$cmd" >/dev/null 2>&1; then
        echo "[ERROR] Missing required command: $cmd"
        echo "Install with: sudo apt install curl xz-utils p7zip-full cabextract vulkan-tools gamemode lutris"
        exit 1
    fi
done

# 1. Install Wine 10.20 Staging-TKG into Lutris Wine runners (required: Wine 8/9 lack
#    modern syscall/VM patches and Wine 11 breaks ntdll loader_section compatibility)
if [[ ! -x "$WINE_BIN" ]]; then
    echo "[1/7] Downloading $WINE_RUNNER_NAME (~72 MB)..."
    mkdir -p "$LUTRIS_WINE_DIR"
    curl -L --fail --progress-bar "$WINE_RUNNER_URL" -o "/tmp/$WINE_RUNNER_NAME.tar.xz"
    tar -xf "/tmp/$WINE_RUNNER_NAME.tar.xz" -C "$LUTRIS_WINE_DIR/"
    rm -f "/tmp/$WINE_RUNNER_NAME.tar.xz"
else
    echo "[1/7] $WINE_RUNNER_NAME already installed."
fi

# 2. Initialize isolated 64-bit Wine prefix
echo "[2/7] Initializing isolated 64-bit Wine prefix at: $PREFIX"
mkdir -p "$PREFIX"
WINEPREFIX="$PREFIX" WINEARCH=win64 WINEDEBUG=-all WINEDLLOVERRIDES="mscoree,mshtml=" \
    "$WINE_BIN" wineboot -u
WINEPREFIX="$PREFIX" "$WINESERVER_BIN" -w

# 3. Install bundled VC++ 2015 x64 + native d3dcompiler_42.dll
VCREDIST="$GAME_DIR/__Installer/vc2015/vc_redist.x64.exe"
if [[ -f "$VCREDIST" ]]; then
    echo "[3/7] Installing Visual C++ 2015 x64 redistributable & DirectX compiler..."
    WINEPREFIX="$PREFIX" WINEDEBUG=-all "$WINE_BIN" "$VCREDIST" /install /quiet /norestart || true
    WINEPREFIX="$PREFIX" "$WINESERVER_BIN" -w
fi

DX42_CAB="$GAME_DIR/__Installer/directx/AUG2009_D3DCOMPILER_42_X64.CAB"
if [[ -f "$DX42_CAB" ]]; then
    if command -v cabextract >/dev/null 2>&1; then
        cabextract -q -F "D3DCompiler_42.dll" -d /tmp/nfshpr-dx42 "$DX42_CAB"
        cp -f /tmp/nfshpr-dx42/D3DCompiler_42.dll "$PREFIX/drive_c/windows/system32/d3dcompiler_42.dll"
        rm -rf /tmp/nfshpr-dx42
    elif [[ -x "$HOME/.local/share/lutris/runtime/p7zip/7z" ]]; then
        "$HOME/.local/share/lutris/runtime/p7zip/7z" e -y -o/tmp/nfshpr-dx42 "$DX42_CAB" D3DCompiler_42.dll >/dev/null
        cp -f /tmp/nfshpr-dx42/D3DCompiler_42.dll "$PREFIX/drive_c/windows/system32/d3dcompiler_42.dll"
        rm -rf /tmp/nfshpr-dx42
    fi
fi

# 4. Install DXVK into the 64-bit prefix
DXVK_DIR="$HOME/.local/share/lutris/runtime/dxvk/$DXVK_VERSION"
if [[ -d "$DXVK_DIR/x64" ]]; then
    echo "[4/7] Installing DXVK $DXVK_VERSION into prefix..."
    for dll_path in "$DXVK_DIR/x64/"*.dll; do
        dst="$PREFIX/drive_c/windows/system32/$(basename "$dll_path")"
        [[ "$dll_path" -ef "$dst" ]] || cp -f "$dll_path" "$dst"
    done
    if [[ -d "$DXVK_DIR/x32" ]]; then
        for dll_path in "$DXVK_DIR/x32/"*.dll; do
            dst="$PREFIX/drive_c/windows/syswow64/$(basename "$dll_path")"
            [[ "$dll_path" -ef "$dst" ]] || cp -f "$dll_path" "$dst"
        done
    fi
    for dll in d3d11 dxgi d3d10core d3d9 d3d8; do
        WINEPREFIX="$PREFIX" WINEDEBUG=-all "$WINE_BIN" reg add \
            'HKEY_CURRENT_USER\Software\Wine\DllOverrides' /v "$dll" /d "native" /f >/dev/null
    done
    for dll in d3dcompiler_42 dinput8 voices38 anadius64 dbdata; do
        WINEPREFIX="$PREFIX" WINEDEBUG=-all "$WINE_BIN" reg add \
            'HKEY_CURRENT_USER\Software\Wine\DllOverrides' /v "$dll" /d "native,builtin" /f >/dev/null
    done
    WINEPREFIX="$PREFIX" "$WINESERVER_BIN" -w
else
    echo "[4/7] Warning: Lutris DXVK $DXVK_VERSION not found at $DXVK_DIR."
fi

cp -f "$REPO_DIR/configs/dxvk-iris-xe.conf" "$PREFIX/dxvk.conf"

# 5. Register game in Lutris (coexists cleanly with existing Lutris games like NFSMW)
echo "[5/7] Configuring Lutris entry ($LUTRIS_SLUG)..."
NPROC="$(nproc)"
PREFIX_CMD_LINE=""
if (( NPROC > 1 )); then
    PREFIX_CMD_LINE="  prefix_command: taskset -c 1-$(( NPROC - 1 ))"
fi
mkdir -p "$HOME/.config/lutris/games"
cat > "$HOME/.config/lutris/games/$LUTRIS_SLUG.yml" <<EOF
game:
  arch: win64
  exe: $GAME_EXE
  prefix: $PREFIX
  working_dir: $GAME_DIR
system:
  env:
    DXVK_CONFIG_FILE: $PREFIX/dxvk.conf
    DXVK_STATE_CACHE_PATH: $PREFIX
    MESA_SHADER_CACHE_MAX_SIZE: 2G
    WINEESYNC: '1'
    WINEFSYNC: '1'
  gamemode: true
  locale: ''
$PREFIX_CMD_LINE
wine:
  dxvk: true
  dxvk_version: $DXVK_VERSION
  esync: true
  fsync: true
  overrides:
    anadius64: n,b
    d3d10core: n
    d3d11: n
    d3d9: n
    d3dcompiler_42: n,b
    dbdata: n,b
    dinput8: n,b
    dxgi: n
    voices38: n,b
  version: $WINE_RUNNER_NAME
EOF

if [[ -f "$HOME/.local/share/lutris/pga.db" ]]; then
    python3 - "$GAME_DIR" "$LUTRIS_SLUG" <<'PYEOF'
import sqlite3, os, sys, time
game_dir, slug = sys.argv[1], sys.argv[2]
db_path = os.path.expanduser("~/.local/share/lutris/pga.db")
conn = sqlite3.connect(db_path)
cur = conn.cursor()
existing = cur.execute("SELECT id FROM games WHERE slug = ?", (slug,)).fetchone()
if not existing:
    cur.execute(
        """INSERT INTO games (
            name, sortname, slug, platform, runner, directory,
            installed, installed_at, year, configpath,
            has_custom_banner, has_custom_icon, has_custom_coverart_big,
            playtime, hidden
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
        (
            "Need for Speed: Hot Pursuit Remastered",
            "Need for Speed: Hot Pursuit Remastered",
            slug, "Windows", "wine", game_dir,
            1, int(time.time()), 2020, slug,
            0, 0, 0, 0.0, 0,
        ),
    )
    conn.commit()
    print("Registered in Lutris DB.")
else:
    print(f"Already registered in Lutris DB (id={existing[0]}).")
PYEOF
fi

# 6. Install Ultimate ASI Loader + Single Race (132 cars) + DualDrive ASI
echo "[6/7] Installing ASI Loader, Single Race unlocker, and DualDrive (Arrows+WASD)..."
mkdir -p "$GAME_DIR/scripts" "$GAME_DIR/update"
if [[ ! -f "$GAME_DIR/dinput8.dll" || ! -f "$GAME_DIR/scripts/NFSHPR_SingleRace.asi" ]]; then
    P7Z=""
    if command -v 7z >/dev/null 2>&1; then
        P7Z="7z"
    elif [[ -x "$HOME/.local/share/lutris/runtime/p7zip/7z" ]]; then
        P7Z="$HOME/.local/share/lutris/runtime/p7zip/7z"
    fi
    if [[ -n "$P7Z" ]]; then
        SR_URL="https://github.com/HungryManticore/NFSHPR-Single-Race/releases/download/1.14/single.race.hpr.7z"
        echo "      Downloading NFSHPR-Single-Race v1.14 + Ultimate ASI Loader..."
        mkdir -p /tmp/nfshpr-sr-install
        curl -L --fail --progress-bar "$SR_URL" -o /tmp/nfshpr-sr-install/sr.7z
        "$P7Z" x -y -o/tmp/nfshpr-sr-install/out /tmp/nfshpr-sr-install/sr.7z >/dev/null
        cp -f /tmp/nfshpr-sr-install/out/dinput8.dll /tmp/nfshpr-sr-install/out/dinput8.ini "$GAME_DIR/"
        cp -rf /tmp/nfshpr-sr-install/out/scripts/* "$GAME_DIR/scripts/"
        cp -rf /tmp/nfshpr-sr-install/out/update/* "$GAME_DIR/update/"
        rm -rf /tmp/nfshpr-sr-install
    else
        echo "      [WARN] 7z not found; install p7zip-full to auto-fetch Single Race + dinput8.dll."
    fi
fi

if command -v gcc >/dev/null 2>&1 && command -v ld >/dev/null 2>&1; then
    python3 "$REPO_DIR/mods/build_dualdrive.py" "$REPO_DIR/mods/dualdrive.c" "$REPO_DIR/mods/NFSHPR_DualDrive.asi"
fi
if [[ -f "$REPO_DIR/mods/NFSHPR_DualDrive.asi" ]]; then
    rm -f "$GAME_DIR/scripts/NFSHPR_DualDrive.asi"
    cp "$REPO_DIR/mods/NFSHPR_DualDrive.asi" "$GAME_DIR/scripts/NFSHPR_DualDrive.asi"
fi

# 7. Install launcher, tuner, 256x256 icon, Desktop shortcut, and apply default tweaks
echo "[7/7] Installing launcher, tuner, Desktop icon, and applying default tweaks..."
mkdir -p "$HOME/.local/bin" "$HOME/.local/share/applications" "$HOME/.local/share/icons/hicolor/256x256/apps"
chmod +x "$REPO_DIR/scripts/nfshpr-launch" "$REPO_DIR/mods/nfshpr_tuner.py"
ln -sf "$REPO_DIR/scripts/nfshpr-launch" "$HOME/.local/bin/nfshpr-launch"
ln -sf "$REPO_DIR/mods/nfshpr_tuner.py" "$HOME/.local/bin/nfshpr-tuner"

python3 "$REPO_DIR/mods/nfshpr_tuner.py" \
    --game-dir "$GAME_DIR" --prefix "$PREFIX" \
    --skip-intros --controls dual --graphics iris-sharp --gameplay arcade-plus --inspect

ICON_DST="$HOME/.local/share/icons/hicolor/256x256/apps/nfs-hot-pursuit-remastered.png"
if [[ -f "$REPO_DIR/assets/nfs-hot-pursuit-remastered.png" ]]; then
    cp -f "$REPO_DIR/assets/nfs-hot-pursuit-remastered.png" "$ICON_DST"
fi

DESKTOP_FILE="$HOME/.local/share/applications/nfs-hot-pursuit-remastered.desktop"
cat > "$DESKTOP_FILE" <<EOF
[Desktop Entry]
Type=Application
Name=Need for Speed: Hot Pursuit Remastered
Comment=Need for Speed: Hot Pursuit Remastered (2020) — Dual-Drive + Intro Skip + Presets
Exec=$HOME/.local/bin/nfshpr-launch current
Path=$GAME_DIR
Icon=$ICON_DST
Terminal=false
Categories=Game;
StartupNotify=true
StartupWMClass=nfs11remastered.exe
Actions=IrisSharp;Iris60;IrisBattery;FHDUltra;

[Desktop Action IrisSharp]
Name=Play — Iris Xe Sharp 900p (Recommended)
Exec=$HOME/.local/bin/nfshpr-launch iris-sharp

[Desktop Action Iris60]
Name=Play — Iris Xe Locked 60 FPS (720p)
Exec=$HOME/.local/bin/nfshpr-launch iris-60

[Desktop Action IrisBattery]
Name=Play — Iris Xe Cool & Quiet (720p 45 FPS)
Exec=$HOME/.local/bin/nfshpr-launch iris-battery

[Desktop Action FHDUltra]
Name=Play — Full HD 1080p High
Exec=$HOME/.local/bin/nfshpr-launch fhd-ultra
EOF
chmod +x "$DESKTOP_FILE"

if [[ -d "$HOME/Desktop" ]]; then
    cp -f "$DESKTOP_FILE" "$HOME/Desktop/nfs-hot-pursuit-remastered.desktop"
    chmod +x "$HOME/Desktop/nfs-hot-pursuit-remastered.desktop"
    command -v gio >/dev/null 2>&1 && gio set "$HOME/Desktop/nfs-hot-pursuit-remastered.desktop" metadata::trusted true 2>/dev/null || true
fi

command -v update-desktop-database >/dev/null 2>&1 && update-desktop-database "$HOME/.local/share/applications" 2>/dev/null || true

echo ""
echo "Setup complete! Launch from your Desktop, App Menu, Lutris, or run: nfshpr-launch"
