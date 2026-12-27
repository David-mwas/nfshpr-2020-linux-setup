<div align="center">
  <img src="assets/nfs-hot-pursuit-remastered.png" alt="NFS Hot Pursuit Remastered Icon" width="110" />

  # Need for Speed: Hot Pursuit Remastered (2020) — Linux Setup Suite
  **64-Bit Wine + DXVK v2.6.2 • Intel Iris Xe Tuned • Auto Save Backups • GNOME Desktop & Lutris Integration**

  Built and tested on **Ubuntu 24.04 LTS** (`Wine 9.0 + DXVK v2.6.2 + GameMode + Mesa Vulkan`) for Intel Iris Xe, AMD, and NVIDIA GPUs.
  Designed to **coexist cleanly** alongside [nfsmw-2005-linux-godmode](https://github.com/David-mwas/nfsmw-2005-linux-godmode).
</div>

---

## NFS Linux Collection

| Game | Architecture & API | Prefix & Lutris Isolation | Repo |
| :--- | :--- | :--- | :--- |
| **NFS: Most Wanted (2005)** | 32-bit `win32` • DirectX 9 (`DXVK`) | `~/Games/NFS Most Wanted` • `nfsmw-launch` • `~/.local/share/nfsmw-backups` | [nfsmw-2005-linux-godmode](https://github.com/David-mwas/nfsmw-2005-linux-godmode) |
| **NFS: Hot Pursuit Remastered (2020)** | 64-bit `win64` • DirectX 11 (`DXVK v2.6.2`) | `~/Games/Prefixes/nfs-hot-pursuit-remastered` • `nfshpr-launch` • `~/.local/share/nfshpr-backups` | **This Repo** |

Both games maintain **completely isolated Wine prefixes, DLL overrides, Lutris slugs, save backup directories, and `.desktop` entries** — tweaking or updating one will never affect the other.

---

## What's Inside

1. **One-Command Fresh Linux Installer (`setup_linux.sh`)**
   - Creates a dedicated 64-bit Wine prefix (`~/Games/Prefixes/nfs-hot-pursuit-remastered`) using system Wine 9.0+.
   - Installs the game's bundled **Visual C++ 2015 x64** runtime (`vc_redist.x64.exe`).
   - Installs **DXVK v2.6.2** (`d3d11`, `dxgi`, `d3d10core`, `d3d9`) with native DLL overrides and a 2 GB Mesa shader cache.
   - Registers **Need for Speed: Hot Pursuit Remastered** in Lutris (`slug: nfs-hot-pursuit-remastered`) without disturbing existing Lutris entries.
   - Installs a rounded 256×256 PNG icon and GNOME/Ubuntu App Menu + Desktop `.desktop` shortcut (`StartupWMClass=nfs11remastered.exe`).

2. **Smart Launcher with Auto Save Backups & Right-Click Presets (`scripts/nfshpr-launch`)**
   - Automatically snapshots your Criterion Games save folder into `~/.local/share/nfshpr-backups/` before every launch (retaining the latest 10 archives).
   - Right-click the Desktop or Dock icon to switch DXVK frame-pacing presets:
     - **Iris Xe Balanced (60 FPS Cap)** — smooth frame pacing on Intel Iris Xe iGPUs.
     - **Iris Xe Max Stability (45 FPS Cap)** — lower GPU thermal/frame-latency pressure.
     - **Crisp 900p (60 FPS Cap)** — balanced sharpness on 1080p displays.
     - **Full HD 1080p (Uncapped)** — for discrete AMD/NVIDIA GPUs or in-game VSync control.
   - Dynamically resolves the Lutris game ID by slug (`nfs-hot-pursuit-remastered`), with an automatic direct `gamemoderun + wine` fallback.

---

## Quick Start

1. Make sure prerequisites are installed on Ubuntu 24.04:
   ```bash
   sudo apt update && sudo apt install -y wine64 vulkan-tools gamemode lutris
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

---

## Recommended In-Game Settings (Intel Iris Xe / Integrated GPUs)

- **Resolution:** `1280×720` (or `1600×900`)
- **Shadows & Reflections:** Medium or Low
- **Anti-Aliasing / Ambient Occlusion:** Off or Low
- **Motion Blur:** Off
- **Shader Cache:** First race may have brief shader compilation stutters; DXVK caches them in `~/Games/Prefixes/nfs-hot-pursuit-remastered` so subsequent runs are smooth.

---

## Troubleshooting

- **Steam-Runtime Proton (`-slr`) startup crash (`ntdll` page fault):** Running a Steam Linux Runtime Proton binary directly outside Steam can crash in `ntdll` during module init. This setup uses host **Wine 9.0+** (`/usr/bin/wine`) + **DXVK v2.6.2**, which initializes cleanly on Mesa Vulkan (`ANV`/`RADV`) and NVIDIA drivers.
- **Desktop icon shows as untrusted on Ubuntu GNOME:** Right-click the icon on your Desktop and choose **Allow Launching**, or run:
  ```bash
  gio set ~/Desktop/nfs-hot-pursuit-remastered.desktop metadata::trusted true
  ```
