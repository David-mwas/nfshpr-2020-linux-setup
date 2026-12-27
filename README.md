<div align="center">
  <img src="assets/nfs-hot-pursuit-remastered.png" alt="NFS Hot Pursuit Remastered Icon" width="110" />

  # Need for Speed: Hot Pursuit Remastered (2020) — Linux Setup Suite
  **Wine 10.20 Staging-TKG (NTsync) + DXVK v2.6.2 • Intel Iris Xe Presets • Auto Save Backups • GNOME Desktop & Lutris Integration**

  Built and battle-tested on **Ubuntu 24.04 LTS** (`Wine 10.20 TkG + DXVK v2.6.2 + GameMode + Mesa Vulkan`) for Intel Iris Xe, AMD, and NVIDIA GPUs.
  Designed to **coexist cleanly** alongside [nfsmw-2005-linux-godmode](https://github.com/David-mwas/nfsmw-2005-linux-godmode).
</div>

---

## NFS Linux Collection

| Game | Runner & Graphics Stack | Prefix & Launcher Isolation | Repo |
| :--- | :--- | :--- | :--- |
| **NFS: Most Wanted (2005)** | 32-bit `win32` • System Wine 9.0 • DirectX 9 (`DXVK`) | `~/Games/NFS Most Wanted` • `nfsmw-launch` • `~/.local/share/nfsmw-backups` | [nfsmw-2005-linux-godmode](https://github.com/David-mwas/nfsmw-2005-linux-godmode) |
| **NFS: Hot Pursuit Remastered (2020)** | 64-bit `win64` • `wine-10.20-staging-tkg-amd64` • DirectX 11 (`DXVK v2.6.2`) | `~/Games/Prefixes/nfs-hot-pursuit-remastered` • `nfshpr-launch` • `~/.local/share/nfshpr-backups` | **This Repo** |

Both games maintain **completely isolated Wine prefixes, Wine runner versions, DLL overrides, Lutris slugs, save backup directories, and `.desktop` entries** — tweaking or launching one will never affect the other.

---

## Why Wine 10.20 Staging-TKG? (Startup Crash Root Cause & Fix)

`NFS11Remastered.exe` (with the Dec 2025 `voices38` + `anadius64` loader) requires the **Wine 10.x Staging-TKG** series:
- **Wine 8.x (`GE-Proton8-26`):** Fails before DXVK with a write-protection page fault on `.pdata` (`0x14172F000`).
- **Stock Ubuntu Wine 9.0:** Opens the DXVK window, then hits an `0xC0000005` page fault at `+0x1b08e655` because upstream Wine 9.0 lacks TKG/Staging syscall and `KUSER_SHARED_DATA` patches needed during token generation.
- **Wine 11.x (`proton-cachyos-11.0`):** Hits an `0xC0000005` null-dereference (`0x0C`) inside `ntdll!RtlLeaveCriticalSection` during `LdrLoadDll` (`voices38.dll` `DllMain`) due to Wine 11 internal `loader_section` changes.
- **`wine-10.20-staging-tkg-amd64` (`TkG Staging NTsync`):** Matches the exact late-2025 ABI, generates a valid token in `voices38.ini`, and runs rock-solid with DXVK v2.6.2!

`setup_linux.sh` automatically downloads and installs `wine-10.20-staging-tkg-amd64` (~72 MB) into `~/.local/share/lutris/runners/wine/`.

---

## What's Inside

1. **One-Command Fresh Linux Installer (`setup_linux.sh`)**
   - Downloads and installs **`wine-10.20-staging-tkg-amd64`** into Lutris's Wine runners folder.
   - Creates a dedicated 64-bit Wine prefix (`~/Games/Prefixes/nfs-hot-pursuit-remastered`).
   - Installs the bundled **Visual C++ 2015 x64** runtime (`vc_redist.x64.exe`) and extracts native **`d3dcompiler_42.dll`** from `__Installer/directx`.
   - Installs **DXVK v2.6.2** (`d3d11`, `dxgi`, `d3d10core`, `d3d9`) with native DLL overrides and a 2 GB Mesa shader cache.
   - Registers **Need for Speed: Hot Pursuit Remastered** in Lutris (`slug: nfs-hot-pursuit-remastered`) without disturbing existing Lutris games.
   - Installs a rounded 256×256 PNG icon and GNOME/Ubuntu App Menu + Desktop `.desktop` shortcut (`StartupWMClass=nfs11remastered.exe`).

2. **Smart Launcher with Auto Save Backups & Right-Click Resolution/FPS Presets (`scripts/nfshpr-launch`)**
   - Automatically snapshots your Criterion Games save folder into `~/.local/share/nfshpr-backups/` before every launch (retaining the latest 10 archives).
   - Seamlessly handles first-run `voices38.ini` token initialization (auto-relaunches if exit code `255` occurs on initial key write).
   - Right-click the Desktop or Dock icon to switch both `config.NFS11Save` resolution/quality and `dxvk.conf` frame caps:
     - **Iris Xe Balanced 720p (60 FPS Cap)** — fullscreen `1280×720`, medium shadows, smooth frame pacing on Intel Iris Xe iGPUs.
     - **Iris Xe Max Stability 720p (45 FPS Cap)** — fullscreen `1280×720`, low GPU thermal/latency load.
     - **Crisp 900p (60 FPS Cap)** — fullscreen `1600×900` with AA enabled.
     - **Full HD 1080p** — fullscreen `1920×1080` high quality.

---

## Quick Start

1. Install base packages on Ubuntu 24.04:
   ```bash
   sudo apt update && sudo apt install -y curl xz-utils cabextract vulkan-tools gamemode lutris
   ```
2. Run the automated installer pointing to your game directory (containing `NFS11Remastered.exe`):
   ```bash
   chmod +x setup_linux.sh
   ./setup_linux.sh "/path/to/Need for Speed Hot Pursuit Remastered"
   ```
3. Launch **Need for Speed: Hot Pursuit Remastered** from your **Desktop**, **Ubuntu App Menu**, **Lutris**, or terminal:
   ```bash
   nfshpr-launch
   ```
