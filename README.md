<div align="center">
  <img src="assets/nfs-hot-pursuit-remastered.png" alt="NFS Hot Pursuit Remastered Icon" width="110" />

  # Need for Speed: Hot Pursuit Remastered (2020) — Linux Setup & Tweak Suite
  **Wine 10.20 Staging-TKG (NTsync) + DXVK v2.6.2 • Arrow-Key + WASD Dual Driving • Instant Intro & Story Skip • 132-Car Single Race Unlocker**

  Built and battle-tested on **Ubuntu 24.04 LTS** (`Wine 10.20 TkG + DXVK v2.6.2 + GameMode + Mesa Vulkan`) for Intel Iris Xe, AMD, and NVIDIA GPUs.
  Designed to **coexist cleanly** alongside [nfsmw-2005-linux-godmode](https://github.com/David-mwas/nfsmw-2005-linux-godmode).
</div>

---

## Visual Showcase (Running on Ubuntu Linux + DXVK)

| Title Screen (Instant Boot — Logos Skipped) | Seacrest County Career & Single Race Map |
| :---: | :---: |
| ![Title Screen](assets/screenshots/title-screen.jpg) | ![Seacrest County Map](assets/screenshots/seacrest-map.jpg) |
| **Porsche Boxster Spyder Showroom** | **Grand Ocean Road — Live Gameplay on Intel Iris Xe** |
| ![Porsche Showroom](assets/screenshots/car-showroom.jpg) | ![Coral Bay Drive Gameplay](assets/screenshots/gameplay-coral-bay.jpg) |

---

## NFS Linux Collection

| Game | Runner & Graphics Stack | Prefix & Launcher Isolation | Repo |
| :--- | :--- | :--- | :--- |
| **NFS: Most Wanted (2005)** | 32-bit `win32` • System Wine 9.0 • DirectX 9 (`DXVK`) | `~/Games/NFS Most Wanted` • `nfsmw-launch` • `goats-tuner` | [nfsmw-2005-linux-godmode](https://github.com/David-mwas/nfsmw-2005-linux-godmode) |
| **NFS: Hot Pursuit Remastered (2020)** | 64-bit `win64` • `wine-10.20-staging-tkg-amd64` • DirectX 11 (`DXVK v2.6.2`) | `~/Games/Prefixes/nfs-hot-pursuit-remastered` • `nfshpr-launch` • `nfshpr-tuner` | **This Repo** |

Both games maintain **completely isolated Wine prefixes, Wine runner versions, DLL overrides, Lutris slugs, save backup directories, and `.desktop` entries** — tweaking or launching one will never affect the other.

---

## What's Inside

1. **One-Command Fresh Linux Installer (`setup_linux.sh`)**
   - Downloads and installs **`wine-10.20-staging-tkg-amd64`** (~72 MB) into `~/.local/share/lutris/runners/wine/`.
   - Creates a dedicated 64-bit Wine prefix (`~/Games/Prefixes/nfs-hot-pursuit-remastered`), installs bundled **Visual C++ 2015 x64** (`vc_redist.x64.exe`), extracts native **`d3dcompiler_42.dll`**, and installs **DXVK v2.6.2**.
   - Installs **`NFSHPR_DualDrive.asi`** (built natively on Linux from `mods/dualdrive.c` with zero cross-compiler needed) and symlinks **`nfshpr-launch`** & **`nfshpr-tuner`** into `~/.local/bin/`.
   - Registers **Need for Speed: Hot Pursuit Remastered** in Lutris and installs a rounded 256×256 PNG icon + GNOME Desktop & App Menu `.desktop` shortcut.

2. **Simultaneous Arrow-Key + WASD Driving (`mods/NFSHPR_DualDrive.asi`)**
   - Hooks DirectInput8 (`GetDeviceState` / `GetDeviceData`) and `GetAsyncKeyState` cleanly so **both Arrow Keys (`Up`/`Down`/`Left`/`Right`) AND `W`/`S`/`A`/`D` drive your car simultaneously**.
   - Automatically moves the 4 pursuit weapons from Arrow Keys to **`1` / `2` / `3` / `4`** (`1` = Turbo / Helicopter, `2` = Spike Strip, `3` = EMP / Jammer, `4` = Roadblock) so steering with Arrow Keys never fires weapons by accident.
   - Configurable anytime via `scripts/NFSHPR_DualDrive.ini` or `nfshpr-tuner --controls dual|wasd`.

3. **Instant Boot Logo, Story & Tutorial Skipper (`nfshpr-tuner --skip-intros`)**
   - Moves all 93 unskippable boot logos, attract trailers, Seacrest County story intros, career briefings, and weapon tutorial `.BIK` videos safely into `UI/MOVIES_BACKUP/` and replaces them with a spec-compliant **1-frame (0.033s) pure-black silent `KB2j` Bink2 video**.
   - Preserves the 3 live Title Screen & Car Select background loops (`1254891.BIK`, `1254933.BIK`, `1254885.BIK`).
   - Restore everything anytime in one command: `nfshpr-tuner --restore-intros`.

4. **Graphics, FPS & Gameplay Tuner (`nfshpr-tuner`)**
   - **Graphics Presets** (also available from right-clicking the Desktop icon):
     - `iris-sharp` *(Recommended)* — Fullscreen `1600×900`, High Car LOD, Anisotropic Filtering, **Motion Blur OFF**, **Depth-of-Field OFF**, 60 FPS cap.
     - `iris-60` — Fullscreen `1280×720` locked 60 FPS max speed.
     - `iris-battery` — Fullscreen `1280×720` locked 45 FPS cool & quiet laptop mode.
     - `fhd-ultra` — Fullscreen `1920×1080` High/Ultra with Motion Blur OFF.
   - **Gameplay Presets** (pairs with [NFSHPR-Single-Race](https://github.com/HungryManticore/NFSHPR-Single-Race), which unlocks all **132 cars** immediately under `SINGLE RACE` on the Main Menu with `F5` race/weather/weapon settings):
     - `arcade-plus` — Durable car (`PlayerToughness=5`), 5 charges of Level-3 weapons.
     - `godmode` — Juggernaut tank durability (`PlayerToughness=12`), 9 charges of all Level-3 weapons.
     - `classic` — Classic NFS3 / Hot Pursuit 2 rules.
     - `stock` — Restore vanilla Single Race settings.

---

## Quick Start

```bash
# 1. Install base prerequisites on Ubuntu 24.04
sudo apt update && sudo apt install -y curl xz-utils cabextract vulkan-tools gamemode lutris

# 2. Run automated setup
chmod +x setup_linux.sh
./setup_linux.sh "/path/to/Need for Speed Hot Pursuit Remastered"

# 3. Apply recommended tweaks (Skip Intros + Arrow/WASD Dual Drive + Sharp 900p)
nfshpr-tuner --skip-intros --controls dual --graphics iris-sharp --gameplay arcade-plus

# 4. Launch from Desktop Icon, App Menu, Lutris, or terminal:
nfshpr-launch
```

---

## Why Wine 10.20 Staging-TKG?

- **Wine 8.x (`GE-Proton8-26`):** Fails before DXVK with a write-protection page fault on `.pdata` (`0x14172F000`).
- **Stock Ubuntu Wine 9.0:** Opens DXVK, then crashes with `0xC0000005` at `+0x1b08e655` due to missing Staging/TKG syscall & `KUSER_SHARED_DATA` patches.
- **Wine 11.x (`proton-cachyos-11.0`):** Crashes in `ntdll!RtlLeaveCriticalSection(NULL)` during `LdrLoadDll` due to Wine 11 `loader_section` changes.
- **`wine-10.20-staging-tkg-amd64` (`TkG Staging NTsync`):** Runs rock-solid with DXVK v2.6.2, `taskset` CPU-0 exclusion, and Ultimate ASI Loader (`dinput8=n,b`).
