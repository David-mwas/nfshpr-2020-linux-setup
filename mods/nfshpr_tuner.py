#!/usr/bin/env python3
"""
nfshpr-tuner — Need for Speed: Hot Pursuit Remastered (2020) Linux Tweak Suite
Companion to goats-tuner (nfsmw-2005-linux-godmode).

Features:
  1. Skip Boot Logos, Story Intros & Tutorial Cutscenes (--skip-intros / --restore-intros)
     Replaces the 93 non-menu Bink2 (KB2j) videos in UI/MOVIES with a spec-compliant
     1-frame (0.033s) pure-black silent KB2j file while backing up originals to
     UI/MOVIES_BACKUP/ and preserving the 3 live menu/car-select background loops.
  2. Dual Driving Controls (--controls dual | arrows-only | wasd)
     Configures NFSHPR_DualDrive.asi so Up/Down/Left/Right Arrow keys AND WASD
     both drive the car simultaneously, moving the 4 pursuit weapons to 1/2/3/4.
  3. Graphics & DXVK Optimizer (--graphics iris-sharp | iris-60 | iris-battery | fhd-ultra)
     Tunes config.NFS11Save + dxvk.conf for crisp, blur-free visuals and smooth frame pacing.
  4. Gameplay & Single-Race Presets (--gameplay arcade-plus | godmode | classic | stock)
     Tunes NFSHPR_SingleRace.ini (PlayerToughness, Level-3 weapons, AI rubberbanding).
"""
import argparse
import os
import re
import shutil
import struct
import sys

DEFAULT_GAME_DIR = os.path.expanduser(
    "~/Downloads/Need-for-Speed-Hot-Pursuit-Remastered/Need for Speed Hot Pursuit Remastered"
)
DEFAULT_PREFIX = os.path.expanduser("~/Games/Prefixes/nfs-hot-pursuit-remastered")

# Keep the 3 live UI background loops intact so Title Screen & Car Select look great:
#   1254891.BIK = Title Screen / Main Menu highway loop
#   1254933.BIK = Menu layout background loop
#   1254885.BIK = Car Select background loop
MENU_LOOP_BIKS = {"1254891.BIK", "1254933.BIK", "1254885.BIK"}


def build_1frame_black_kb2j(movies_dir: str, backup_dir: str) -> bytes:
    """Extract a 100% valid 1-frame (0.033s) silent black 1080p KB2j video from 1254939.BIK."""
    donor_names = ["1254939.BIK", "1254938.BIK", "1254907.BIK"]
    donor_path = None
    for name in donor_names:
        for folder in (backup_dir, movies_dir):
            cand = os.path.join(folder, name)
            if os.path.isfile(cand) and os.path.getsize(cand) > 100_000:
                donor_path = cand
                break
        if donor_path:
            break

    if not donor_path:
        # Fallback: find any original silent KB2j > 100KB
        for folder in (backup_dir, movies_dir):
            if not os.path.isdir(folder):
                continue
            for fn in sorted(os.listdir(folder)):
                p = os.path.join(folder, fn)
                if fn.upper().endswith(".BIK") and os.path.getsize(p) > 100_000:
                    hdr = open(p, "rb").read(48)
                    if hdr[:4] == b"KB2j" and struct.unpack_from("<I", hdr, 40)[0] == 0:
                        donor_path = p
                        break
            if donor_path:
                break

    if not donor_path:
        raise RuntimeError("Could not locate an original KB2j movie to build 1-frame dummy.")

    with open(donor_path, "rb") as f:
        hdr48 = bytearray(f.read(48))
        magic = bytes(hdr48[:4])
        sz8, frames, maxf, frames2, w, h, fps_n, fps_d, flags, n_audio = struct.unpack_from("<10I", hdr48, 4)
        assert magic == b"KB2j" and n_audio == 0, f"Unexpected BIK header in {donor_path}"
        f0_raw, f1_raw = struct.unpack("<2I", f.read(8))
        f0 = f0_raw & ~3
        f1 = f1_raw & ~3
        frame0_len = f1 - f0
        f.seek(f0)
        frame0_bytes = f.read(frame0_len)

    # Construct 1-frame KB2j: 48B header + 8B offset table (2 uint32s) + frame0_bytes
    total_size = 48 + 8 + len(frame0_bytes)
    struct.pack_into("<IIII", hdr48, 4, total_size - 8, 1, len(frame0_bytes), 1)
    offsets = struct.pack("<2I", 56 | 1, 56 + len(frame0_bytes))
    return bytes(hdr48) + offsets + frame0_bytes


def skip_intros(game_dir: str, also_menu_videos: bool = False) -> None:
    movies_dir = os.path.join(game_dir, "UI", "MOVIES")
    backup_dir = os.path.join(game_dir, "UI", "MOVIES_BACKUP")
    if not os.path.isdir(movies_dir):
        print(f"[ERROR] Movies directory not found: {movies_dir}")
        return

    os.makedirs(backup_dir, exist_ok=True)
    dummy_bytes = build_1frame_black_kb2j(movies_dir, backup_dir)
    skipped = 0
    kept = 0

    for fn in sorted(os.listdir(movies_dir)):
        if not fn.upper().endswith(".BIK"):
            continue
        if not also_menu_videos and fn.upper() in MENU_LOOP_BIKS:
            kept += 1
            continue
        src = os.path.join(movies_dir, fn)
        bak = os.path.join(backup_dir, fn)
        # Back up original full-size movie once
        if not os.path.exists(bak) and os.path.getsize(src) > len(dummy_bytes) * 2:
            shutil.move(src, bak)
        with open(src, "wb") as f:
            f.write(dummy_bytes)
        skipped += 1

    print(f"[OK] Skipped {skipped} boot/story/tutorial movies (1-frame 0.03s KB2j); kept {kept} menu background loops.")
    print(f"     Originals safely stored in: {backup_dir}")


def restore_intros(game_dir: str) -> None:
    movies_dir = os.path.join(game_dir, "UI", "MOVIES")
    backup_dir = os.path.join(game_dir, "UI", "MOVIES_BACKUP")
    if not os.path.isdir(backup_dir):
        print("[INFO] No UI/MOVIES_BACKUP directory found — movies are already stock.")
        return

    restored = 0
    for fn in sorted(os.listdir(backup_dir)):
        bak = os.path.join(backup_dir, fn)
        dst = os.path.join(movies_dir, fn)
        if os.path.isfile(bak):
            shutil.move(bak, dst)
            restored += 1
    if not os.listdir(backup_dir):
        os.rmdir(backup_dir)
    print(f"[OK] Restored {restored} original movies to {movies_dir}.")


def apply_controls(game_dir: str, mode: str) -> None:
    ini_path = os.path.join(game_dir, "scripts", "NFSHPR_DualDrive.ini")
    os.makedirs(os.path.dirname(ini_path), exist_ok=True)
    enabled = 0 if mode == "wasd" else 1
    weapons1234 = 1 if mode != "wasd" else 0
    content = (
        "; NFSHPR DualDrive — Arrow Keys (Up/Down/Left/Right) + WASD Simultaneous Driving\r\n"
        "[DualDrive]\r\n"
        f"; 1 = Drive with BOTH Arrow Keys (Up/Down/Left/Right) AND WASD; 0 = Stock WASD only\r\n"
        f"Enabled={enabled}\r\n"
        f"; 1 = Move the 4 pursuit weapons from Arrow Keys to 1/2/3/4 (1=Up/Turbo/Heli, 2=Down/Spike, 3=Left/EMP, 4=Right/Roadblock)\r\n"
        f"WeaponsOn1234={weapons1234}\r\n"
    )
    with open(ini_path, "w") as f:
        f.write(content)
    print(f"[OK] Controls mode set to '{mode}' ({ini_path})")


GRAPHICS_PRESETS = {
    "iris-sharp": {
        "desc": "Intel Iris Xe Sharp 900p (1600x900, High Car LOD, Anisotropic, Zero Blur, 60 FPS Cap)",
        "w": 1600, "h": 900, "vsync": 1, "fps_cap": 60,
        "shadows": 1, "tex": 1, "af": 1, "env": 1, "veh": 1, "refl": 0,
        "ao": 0, "aa": 0, "bloom": 1, "mblur": 0, "dof": 0,
    },
    "iris-60": {
        "desc": "Intel Iris Xe Locked 60 FPS (1280x720, High Car LOD, Zero Blur, Max Speed)",
        "w": 1280, "h": 720, "vsync": 1, "fps_cap": 60,
        "shadows": 1, "tex": 1, "af": 1, "env": 1, "veh": 1, "refl": 0,
        "ao": 0, "aa": 0, "bloom": 1, "mblur": 0, "dof": 0,
    },
    "iris-battery": {
        "desc": "Intel Iris Xe Cool & Quiet (1280x720, 45 FPS Cap, Low Thermal Load)",
        "w": 1280, "h": 720, "vsync": 1, "fps_cap": 45,
        "shadows": 0, "tex": 1, "af": 0, "env": 0, "veh": 1, "refl": 0,
        "ao": 0, "aa": 0, "bloom": 1, "mblur": 0, "dof": 0,
    },
    "fhd-ultra": {
        "desc": "Full HD 1080p High/Ultra (1920x1080, High Shadows/Reflections/AO/AA, Zero Motion Blur)",
        "w": 1920, "h": 1080, "vsync": 1, "fps_cap": 60,
        "shadows": 2, "tex": 1, "af": 1, "env": 1, "veh": 1, "refl": 1,
        "ao": 1, "aa": 1, "bloom": 1, "mblur": 0, "dof": 0,
    },
}


def apply_graphics(prefix: str, preset_name: str) -> None:
    p = GRAPHICS_PRESETS[preset_name]
    user = os.environ.get("USER", "dmwas")
    save_root = os.path.join(
        prefix, "drive_c", "users", user, "Documents",
        "Criterion Games", "Need for Speed(TM) Hot Pursuit Remastered"
    )
    os.makedirs(save_root, exist_ok=True)
    cfg_path = os.path.join(save_root, "config.NFS11Save")
    cfg_text = (
        "[Display]\n"
        "DisplayMode=0\n"
        f"VSync={p['vsync']}\n"
        "FitToVertical=true\n"
        f"Width={p['w']}\n"
        f"Height={p['h']}\n"
        "MaxFrameRate=1\n"
        "HUDPosition=0\n"
        "Brightness=14\n"
        "[Hardware]\n"
        "AdapterNumber=0\n"
        "[Graphics]\n"
        f"ShadowMapLevel={p['shadows']}\n"
        "Preset=-1\n"
        f"TextureQuality={p['tex']}\n"
        f"TextureFilterQuality={p['af']}\n"
        f"EnvironmentLOD={p['env']}\n"
        f"VehicleLOD={p['veh']}\n"
        f"ReflectionLOD={p['refl']}\n"
        f"AmbientOcclusion={p['ao']}\n"
        f"AntiAliasing={p['aa']}\n"
        f"Bloom={p['bloom']}\n"
        f"MotionBlur={p['mblur']}\n"
        f"DepthOfField={p['dof']}\n"
        "ScreenShake=1\n"
        "LensFlare=1\n"
        "[Sound]\n"
        "SpeakerSetup=0\n"
        "HighQualFilters=1\n"
    )
    with open(cfg_path, "w") as f:
        f.write(cfg_text)

    dxvk_path = os.path.join(prefix, "dxvk.conf")
    dxvk_text = (
        f"# {p['desc']}\n"
        f"dxgi.maxFrameRate = {p['fps_cap']}\n"
        "d3d11.maxFeatureLevel = 11_0\n"
    )
    if p["fps_cap"] == 45:
        dxvk_text += "d3d11.maxFrameLatency = 2\n"
    with open(dxvk_path, "w") as f:
        f.write(dxvk_text)

    print(f"[OK] Graphics preset '{preset_name}' applied: {p['desc']}")


def update_ini_kv(text: str, key: str, val: str) -> str:
    return re.sub(rf"(?m)^({re.escape(key)}\s*=).*$", rf"\g<1>{val}", text)


def apply_gameplay(game_dir: str, preset: str) -> None:
    sr_ini = os.path.join(game_dir, "scripts", "NFSHPR_SingleRace.ini")
    if not os.path.isfile(sr_ini):
        print(f"[WARN] Single Race config not found at {sr_ini} — skipping gameplay tune.")
        return

    bak = sr_ini + ".bak"
    if not os.path.exists(bak):
        shutil.copy2(sr_ini, bak)

    if preset == "stock":
        shutil.copy2(bak, sr_ini)
        print("[OK] Restored stock Single Race gameplay settings.")
        return

    text = open(bak, "r", errors="ignore").read()
    if preset == "arcade-plus":
        text = update_ini_kv(text, "Mode", "Custom")
        text = update_ini_kv(text, "PlayerToughness", "5")
        for k in ("RacerSpikeStrip", "RacerEMP", "Jammer", "Turbo", "CopSpikeStrip", "CopEMP", "RoadBlock", "Helicopter"):
            text = update_ini_kv(text, k, "5")
        text = update_ini_kv(text, "Level", "3")
    elif preset == "godmode":
        text = update_ini_kv(text, "Mode", "Custom")
        text = update_ini_kv(text, "PlayerToughness", "12")
        for k in ("RacerSpikeStrip", "RacerEMP", "Jammer", "Turbo", "CopSpikeStrip", "CopEMP", "RoadBlock", "Helicopter"):
            text = update_ini_kv(text, k, "9")
        text = update_ini_kv(text, "Level", "3")
    elif preset == "classic":
        text = update_ini_kv(text, "Mode", "Classic")
        text = update_ini_kv(text, "PlayerToughness", "3")

    with open(sr_ini, "w") as f:
        f.write(text)
    print(f"[OK] Gameplay preset '{preset}' applied to {sr_ini}.")


def inspect_status(game_dir: str, prefix: str) -> None:
    backup_dir = os.path.join(game_dir, "UI", "MOVIES_BACKUP")
    skipped_cnt = len(os.listdir(backup_dir)) if os.path.isdir(backup_dir) else 0
    dd_ini = os.path.join(game_dir, "scripts", "NFSHPR_DualDrive.ini")
    sr_asi = os.path.join(game_dir, "scripts", "NFSHPR_SingleRace.asi")
    pp_asi = os.path.join(game_dir, "scripts", "NFSHPR-Patches-Pack.asi")
    user = os.environ.get("USER", "dmwas")
    cfg_path = os.path.join(
        prefix, "drive_c", "users", user, "Documents",
        "Criterion Games", "Need for Speed(TM) Hot Pursuit Remastered", "config.NFS11Save"
    )
    print("======================================================================")
    print("  NFS: Hot Pursuit Remastered — Live Configuration Status")
    print("======================================================================")
    print(f"  Intro & Story Skip : {'ENABLED (' + str(skipped_cnt) + ' movies skipped in 0.03s)' if skipped_cnt else 'STOCK'}")
    print(f"  Single Race Unlocker: {'INSTALLED (All 77+ cars available on Main Menu)' if os.path.isfile(sr_asi) else 'NOT INSTALLED'}")
    print(f"  Patches Pack (CPU0): {'INSTALLED' if os.path.isfile(pp_asi) else 'NOT INSTALLED'}")
    if os.path.isfile(dd_ini):
        txt = open(dd_ini).read()
        en = "Enabled=1" in txt
        w1234 = "WeaponsOn1234=1" in txt
        print(f"  Driving Controls   : {'DUAL (Arrow Keys Up/Down/Left/Right + WASD)' if en else 'WASD only'} | Weapons: {'1/2/3/4' if w1234 else 'Arrows'}")
    if os.path.isfile(cfg_path):
        c = open(cfg_path).read()
        w = re.search(r"Width=(\d+)", c)
        h = re.search(r"Height=(\d+)", c)
        mb = re.search(r"MotionBlur=(\d+)", c)
        print(f"  Display & Clarity  : {w.group(1) if w else '?'}x{h.group(1) if h else '?'} Fullscreen | MotionBlur={'ON' if (mb and mb.group(1)=='1') else 'OFF'}")


def main() -> None:
    ap = argparse.ArgumentParser(description="NFS: Hot Pursuit Remastered (2020) Linux Tweak Suite")
    ap.add_argument("--game-dir", default=DEFAULT_GAME_DIR)
    ap.add_argument("--prefix", default=DEFAULT_PREFIX)
    ap.add_argument("--skip-intros", action="store_true", help="Skip all 93 boot logos, story intros & tutorials")
    ap.add_argument("--skip-menu-videos", action="store_true", help="Also blank the 3 menu background video loops")
    ap.add_argument("--restore-intros", action="store_true", help="Restore all original .BIK movies from backup")
    ap.add_argument("--controls", choices=["dual", "wasd"], help="Set driving controls ('dual' = Arrows + WASD)")
    ap.add_argument("--graphics", choices=list(GRAPHICS_PRESETS.keys()), help="Apply graphics & DXVK preset")
    ap.add_argument("--gameplay", choices=["arcade-plus", "godmode", "classic", "stock"], help="Apply gameplay/weapons preset")
    ap.add_argument("--inspect", action="store_true", help="Show current tweak status")
    args = ap.parse_args()

    did_work = False
    if args.restore_intros:
        restore_intros(args.game_dir)
        did_work = True
    if args.skip_intros:
        skip_intros(args.game_dir, also_menu_videos=args.skip_menu_videos)
        did_work = True
    if args.controls:
        apply_controls(args.game_dir, args.controls)
        did_work = True
    if args.graphics:
        apply_graphics(args.prefix, args.graphics)
        did_work = True
    if args.gameplay:
        apply_gameplay(args.game_dir, args.gameplay)
        did_work = True
    if args.inspect or not did_work:
        inspect_status(args.game_dir, args.prefix)


if __name__ == "__main__":
    main()
