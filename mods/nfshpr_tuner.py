#!/usr/bin/env python3
"""
nfshpr-tuner — Need for Speed: Hot Pursuit Remastered (2020) Linux Tweak Suite
Companion to goats-tuner (nfsmw-2005-linux-godmode).

Features:
  1. Native Arrow-Key Driving Controls (--controls arrows | wasd)
     Writes an authentic Version=1 Save/Default/controls.NFS11Save binding
     Up/Down/Left/Right to Accelerate/Brake/Steer + Menu Navigation, moves
     Rotate Camera off Arrow keys onto Numpad 8/2/4/6 (preventing camera spin
     while steering), sets Handbrake=Space, Nitrous=Left Shift, Weapons=W/A/S/D.
  2. Skip Boot Logos, Story Intros & Tutorial Cutscenes (--skip-intros / --restore-intros)
     Replaces the 93 non-menu Bink2 (KB2j) videos in UI/MOVIES with a spec-compliant
     1-frame (0.033s) pure-black silent KB2j file while backing up originals to
     UI/MOVIES_BACKUP/ and preserving the 3 live menu/car-select background loops.
  3. Graphics & 1080p Display Optimizer (--graphics fhd-1080 | fhd-ultra | iris-900 | iris-720)
     Tunes config.NFS11Save (using Remastered's 0..3/4/5 scale) + dxvk.conf.
  4. Gameplay & Single-Race Presets (--gameplay arcade-plus | godmode | classic | stock)
     Tunes NFSHPR_SingleRace.ini (PlayerToughness, Level-3 weapons).
"""
import argparse
import os
import re
import shutil
import struct
import zlib

DEFAULT_GAME_DIR = os.path.expanduser(
    "~/Downloads/Need-for-Speed-Hot-Pursuit-Remastered/Need for Speed Hot Pursuit Remastered"
)
DEFAULT_PREFIX = os.path.expanduser("~/Games/Prefixes/nfs-hot-pursuit-remastered")

MENU_LOOP_BIKS = {"1254891.BIK", "1254933.BIK", "1254885.BIK"}

ARROWS_CONTROLS_INI = """[General]
Version=1
[Configs]
NumConfigs=1
0=KEYBOARD
[Controllers_KEYBOARD]
NumControllers=1
0=0,6F1D2B61-D5A0-11CF-BFC7-444553540000,6F1D2B61-D5A0-11CF-BFC7-444553540000,2
[Config_KEYBOARD]
STEERLEFT=0,KEY_LEFT,0.00,1.00
STEERRIGHT=0,KEY_RIGHT,0.00,1.00
ACCELERATE=0,KEY_UP,0.00,1.00
BRAKE=0,KEY_DOWN,0.00,1.00
HANDBRAKE=0,KEY_SPACE,0.00,1.00
LOOKBACK=0,KEY_B,0.00,1.00
CHANGECAMERA=0,KEY_V,0.00,1.00
ROTATECAMERALEFT=0,KEY_NUMPAD4,0.00,1.00
ROTATECAMERARIGHT=0,KEY_NUMPAD6,0.00,1.00
ROTATECAMERAUP=0,KEY_NUMPAD8,0.00,1.00
ROTATECAMERADOWN=0,KEY_NUMPAD2,0.00,1.00
DREAMSHOT=0,KEY_P,0.00,1.00
HEADLIGHTS=0,KEY_E,0.00,1.00
WEAPON_LEFT=0,KEY_A,0.00,1.00
WEAPON_RIGHT=0,KEY_D,0.00,1.00
WEAPON_UP=0,KEY_W,0.00,1.00
WEAPON_DOWN=0,KEY_S,0.00,1.00
SIRENS=0,KEY_Q,0.00,1.00
IGNITION=0,KEY_I,0.00,1.00
PAUSE=0,KEY_ESCAPE,0.00,1.00
NITROUS=0,KEY_LSHIFT,0.00,1.00
SKIP_CUTSCENE=0,KEY_SPACE,0.00,1.00
AUTOLOG_SCROLL_UP=0,KEY_PRIOR,0.00,1.00
AUTOLOG_SCROLL_DOWN=0,KEY_NEXT,0.00,1.00
AUTOLOG_CANCEL=0,KEY_ESCAPE,0.00,1.00
AUTOLOG_SETTINGS=0,KEY_LCONTROL,0.00,1.00
AUTOLOG_ALT=0,KEY_LSHIFT,0.00,1.00
AUTOLOG_TAB_LEFT=0,KEY_Q,0.00,1.00
AUTOLOG_TAB_RIGHT=0,KEY_E,0.00,1.00
AUTOLOG_TAB_LEFT2=0,KEY_1,0.00,1.00
AUTOLOG_TAB_RIGHT2=0,KEY_2,0.00,1.00
AUTOLOG_VIEW_PROFILE=0,KEY_TAB,0.00,1.00
AUTOLOG_START=0,KEY_SPACE,0.00,1.00
AUTOLOG_TO_MAIN_MENU=0,KEY_F,0.00,1.00
AUTOLOG_ADD_FRIEND=0,KEY_F,0.00,1.00
AUTOLOG_PLAY_IT=0,KEY_R,0.00,1.00
AUTOLOG_FS_PHOTO=
PM_TOGGLE_UI=0,KEY_TAB,0.00,1.00
TEXT_CHAT=0,KEY_O,0.00,1.00
CHAT_HISTORY=0,KEY_U,0.00,1.00
AUTOLOG_DPAD_LEFT=0,KEY_F,0.00,1.00
AUTOLOG_DPAD_RIGHT=0,KEY_G,0.00,1.00
AUTOLOG_DPAD_UP=0,KEY_Y,0.00,1.00
AUTOLOG_DPAD_DOWN=0,KEY_H,0.00,1.00
AUTOLOG_LSTICK_LEFT=0,KEY_LEFT,0.00,1.00
AUTOLOG_LSTICK_RIGHT=0,KEY_RIGHT,0.00,1.00
AUTOLOG_LSTICK_UP=0,KEY_UP,0.00,1.00
AUTOLOG_LSTICK_DOWN=0,KEY_DOWN,0.00,1.00
AUTOLOG_FACE_LEFT=0,KEY_X,0.00,1.00
AUTOLOG_FACE_BOTTOM=0,KEY_R,0.00,1.00
AUTOLOG_FACE_RIGHT=0,KEY_Z,0.00,1.00
AUTOLOG_FACE_TOP=0,KEY_C,0.00,1.00
AUTOLOG_TRIGGER_LEFT=0,KEY_LCONTROL,0.00,1.00
AUTOLOG_TRIGGER_RIGHT=0,KEY_LSHIFT,0.00,1.00
PM_CAMERA_LOOK_UP=0,KEY_UP,0.00,1.00
PM_CAMERA_LOOK_DOWN=0,KEY_DOWN,0.00,1.00
PM_CAMERA_LOOK_LEFT=0,KEY_LEFT,0.00,1.00
PM_CAMERA_LOOK_RIGHT=0,KEY_RIGHT,0.00,1.00
PM_CAMERA_TILT_LEFT=0,KEY_Q,0.00,1.00
PM_CAMERA_TILT_RIGHT=0,KEY_E,0.00,1.00
PM_CAMERA_MOVE_UP=0,KEY_W,0.00,1.00
PM_CAMERA_MOVE_DOWN=0,KEY_S,0.00,1.00
PM_CAMERA_MOVE_LEFT=0,KEY_A,0.00,1.00
PM_CAMERA_MOVE_RIGHT=0,KEY_D,0.00,1.00
PM_CAMERA_RAISE_UP=0,KEY_SPACE,0.00,1.00
PM_CAMERA_LOWER_DOWN=0,KEY_LMENU,0.00,1.00
PM_CAMERA_INCREASE_FOV=0,KEY_F,0.00,1.00
PM_CAMERA_DECREASE_FOV=0,KEY_R,0.00,1.00
MUSIC_ADVANCE=0,KEY_LCONTROL,0.00,1.00
KEYBOARD_CANCEL=0,KEY_ESCAPE,0.00,1.00
WE_CAMERA_LOOK_UP=0,KEY_UP,0.00,1.00
WE_CAMERA_LOOK_DOWN=0,KEY_DOWN,0.00,1.00
WE_CAMERA_LOOK_LEFT=0,KEY_LEFT,0.00,1.00
WE_CAMERA_LOOK_RIGHT=0,KEY_RIGHT,0.00,1.00
"""


def get_save_root(prefix: str) -> str:
    user = os.environ.get("USER", "dmwas")
    return os.path.join(
        prefix, "drive_c", "users", user, "Documents",
        "Criterion Games", "Need for Speed(TM) Hot Pursuit Remastered"
    )


def build_1frame_black_kb2j(movies_dir: str, backup_dir: str) -> bytes:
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
        _, _, _, _, _, _, _, _, _, n_audio = struct.unpack_from("<10I", hdr48, 4)
        assert magic == b"KB2j" and n_audio == 0
        f0_raw, f1_raw = struct.unpack("<2I", f.read(8))
        f0, f1 = f0_raw & ~3, f1_raw & ~3
        f.seek(f0)
        frame0_bytes = f.read(f1 - f0)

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
    skipped, kept = 0, 0

    for fn in sorted(os.listdir(movies_dir)):
        if not fn.upper().endswith(".BIK"):
            continue
        if not also_menu_videos and fn.upper() in MENU_LOOP_BIKS:
            kept += 1
            continue
        src = os.path.join(movies_dir, fn)
        bak = os.path.join(backup_dir, fn)
        if not os.path.exists(bak) and os.path.getsize(src) > len(dummy_bytes) * 2:
            shutil.move(src, bak)
        with open(src, "wb") as f:
            f.write(dummy_bytes)
        skipped += 1

    print(f"[OK] Skipped {skipped} boot/story/tutorial movies (1-frame 0.03s KB2j); kept {kept} menu background loops.")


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


def apply_controls(game_dir: str, prefix: str, mode: str) -> None:
    save_default_dir = os.path.join(get_save_root(prefix), "Save", "Default")
    os.makedirs(save_default_dir, exist_ok=True)
    ctrl_file = os.path.join(save_default_dir, "controls.NFS11Save")

    # Disable DualDrive key-remapper when using native Arrow-key controls.NFS11Save
    # so Arrow keys are never translated back into WASD!
    dd_ini = os.path.join(game_dir, "scripts", "NFSHPR_DualDrive.ini")
    os.makedirs(os.path.dirname(dd_ini), exist_ok=True)
    dd_enabled = 1 if mode == "dual" else 0
    with open(dd_ini, "w") as f:
        f.write(
            "; NFSHPR DualDrive — Optional key translator (keep Enabled=0 when using native 'arrows' preset!)\r\n"
            "[DualDrive]\r\n"
            f"Enabled={dd_enabled}\r\n"
            "WeaponsOn1234=1\r\n"
        )

    if mode == "arrows":
        crlf_text = ARROWS_CONTROLS_INI.replace("\r\n", "\n").replace("\n", "\r\n")
        with open(ctrl_file, "wb") as f:
            f.write(crlf_text.encode("ascii"))
        print(f"[OK] Native Arrow-Key controls written to: {ctrl_file}")
        print("     Up/Down/Left/Right = Drive & Navigate | Camera Rotate moved to Numpad 8/2/4/6")
        print("     Space = Handbrake | Left Shift = Nitrous | W/A/S/D = Weapons | V = Camera")
    elif mode == "wasd":
        if os.path.isfile(ctrl_file):
            os.remove(ctrl_file)
        print("[OK] Reverted to stock WASD driving controls (removed custom controls.NFS11Save).")
    elif mode == "dual":
        if os.path.isfile(ctrl_file):
            os.remove(ctrl_file)
        print("[OK] Enabled DualDrive ASI (WASD + Arrows driving, 1/2/3/4 weapons).")


# Remastered's real graphics ranges (verified from game-generated config.NFS11Save):
#   TextureQuality: 0..3 | TextureFilterQuality: 0..5 | EnvironmentLOD: 0..3
#   VehicleLOD: 0..3     | ShadowMapLevel: 0..4       | ReflectionLOD: 0..3
#   AmbientOcclusion: 0..4 | AntiAliasing: 0..3
GRAPHICS_PRESETS = {
    "fhd-1080": {
        "desc": "Full HD 1080p Crisp Balanced (1920x1080 Fullscreen, Ultra Cars/Textures, Medium Shadows, Zero Blur)",
        "w": 1920, "h": 1080, "mode": 0, "vsync": 1, "fps_cap": 60,
        "shadows": 2, "tex": 3, "af": 5, "env": 3, "veh": 3, "refl": 1,
        "ao": 0, "aa": 1, "bloom": 1, "mblur": 0, "dof": 0,
    },
    "fhd-ultra": {
        "desc": "Full HD 1080p Max Ultra (1920x1080 Fullscreen, Max Shadows/Reflections/AO/AA, Zero Motion Blur)",
        "w": 1920, "h": 1080, "mode": 0, "vsync": 1, "fps_cap": 60,
        "shadows": 4, "tex": 3, "af": 5, "env": 3, "veh": 3, "refl": 3,
        "ao": 4, "aa": 3, "bloom": 1, "mblur": 0, "dof": 0,
    },
    "iris-900": {
        "desc": "Intel Iris Xe Sharp 900p (1600x900 Fullscreen, Ultra Cars/Textures, Locked 60 FPS)",
        "w": 1600, "h": 900, "mode": 0, "vsync": 1, "fps_cap": 60,
        "shadows": 2, "tex": 3, "af": 4, "env": 2, "veh": 3, "refl": 1,
        "ao": 0, "aa": 1, "bloom": 1, "mblur": 0, "dof": 0,
    },
    "iris-720": {
        "desc": "Intel Iris Xe Max FPS 720p (1280x720 Fullscreen, High Cars/Textures, Max Frame Rate)",
        "w": 1280, "h": 720, "mode": 0, "vsync": 1, "fps_cap": 60,
        "shadows": 1, "tex": 3, "af": 3, "env": 2, "veh": 3, "refl": 0,
        "ao": 0, "aa": 0, "bloom": 1, "mblur": 0, "dof": 0,
    },
}


def apply_graphics(prefix: str, preset_name: str) -> None:
    # Support legacy alias names smoothly
    aliases = {"iris-sharp": "fhd-1080", "iris-60": "iris-900", "iris-battery": "iris-720"}
    preset_name = aliases.get(preset_name, preset_name)
    p = GRAPHICS_PRESETS[preset_name]

    save_root = get_save_root(prefix)
    os.makedirs(save_root, exist_ok=True)
    cfg_path = os.path.join(save_root, "config.NFS11Save")
    cfg_lines = [
        "[Display]",
        f"DisplayMode={p['mode']}",
        f"VSync={p['vsync']}",
        "FitToVertical=true",
        f"Width={p['w']}",
        f"Height={p['h']}",
        "MaxFrameRate=1",
        "HUDPosition=0",
        "Brightness=14",
        "[Hardware]",
        "AdapterNumber=0",
        "[Graphics]",
        f"ShadowMapLevel={p['shadows']}",
        "Preset=-1",
        f"TextureQuality={p['tex']}",
        f"TextureFilterQuality={p['af']}",
        f"EnvironmentLOD={p['env']}",
        f"VehicleLOD={p['veh']}",
        f"ReflectionLOD={p['refl']}",
        f"AmbientOcclusion={p['ao']}",
        f"AntiAliasing={p['aa']}",
        f"Bloom={p['bloom']}",
        f"MotionBlur={p['mblur']}",
        f"DepthOfField={p['dof']}",
        "ScreenShake=1",
        "LensFlare=1",
        "[Sound]",
        "SpeakerSetup=0",
        "HighQualFilters=1",
        "",
    ]
    with open(cfg_path, "wb") as f:
        f.write("\r\n".join(cfg_lines).encode("ascii"))

    dxvk_path = os.path.join(prefix, "dxvk.conf")
    dxvk_text = (
        f"# {p['desc']}\n"
        f"dxgi.maxFrameRate = {p['fps_cap']}\n"
        "d3d11.maxFeatureLevel = 11_0\n"
    )
    with open(dxvk_path, "w") as f:
        f.write(dxvk_text)

    print(f"[OK] Graphics preset '{preset_name}' applied: {p['desc']}")


def update_ini_kv(text: str, key: str, val: str) -> str:
    return re.sub(rf"(?m)^({re.escape(key)}\s*=).*$", rf"\g<1>{val}", text)


class Bnd2Bundle:
    """Minimal reader/writer for Criterion bnd2 v3 bundles (supports both uncompressed 0x8 and zlib 0x2f)."""

    def __init__(self, raw: bytes):
        self.raw = raw
        assert raw[:4] == b"bnd2", "Not a bnd2 bundle"
        self.ver, self.plat, self.dbg, self.cnt, self.eoff = struct.unpack_from("<IIIII", raw, 4)
        self.offs = list(struct.unpack_from("<4I", raw, 0x18))
        self.flags = struct.unpack_from("<I", raw, 0x28)[0]
        assert self.offs[1] == self.offs[2] == self.offs[3] == self.dbg, "Multi-block bnd2 not supported"
        self.compressed = bool(self.flags & 1)
        self.ents = []
        for i in range(self.cnt):
            b = self.eoff + i * 0x50
            e = bytearray(raw[b : b + 0x50])
            us0 = struct.unpack_from("<I", e, 0x10)[0]
            ds0 = struct.unpack_from("<I", e, 0x20)[0]
            do0 = struct.unpack_from("<I", e, 0x30)[0]
            disk_sz = ds0 & 0x0FFFFFFF
            raw_chunk = raw[self.offs[0] + do0 : self.offs[0] + do0 + disk_sz]
            data = bytearray(zlib.decompress(raw_chunk)) if (self.compressed and disk_sz > 0) else bytearray(raw_chunk)
            self.ents.append({
                "e": e,
                "rid": struct.unpack_from("<Q", e, 0)[0],
                "tid": struct.unpack_from("<I", e, 0x44)[0],
                "data": data,
                "raw_chunk": raw_chunk,
                "dirty": False,
                "do": do0,
                "us0": us0,
            })
        self.tail = raw[self.dbg :]

    def build(self) -> bytes:
        order = sorted(self.ents, key=lambda x: x["do"])
        blk = bytearray()
        for x in order:
            al = 1 << ((struct.unpack_from("<I", x["e"], 0x10)[0]) >> 28)
            if not self.compressed:
                while len(blk) % al:
                    blk.append(0)
            else:
                # Compressed entries are 16-byte aligned in stock bnd2
                while len(blk) % 16:
                    blk.append(0)
            new_do = len(blk)
            uncomp_len = len(x["data"])
            if self.compressed and uncomp_len > 0:
                chunk = zlib.compress(bytes(x["data"]), level=6) if x["dirty"] else x["raw_chunk"]
            else:
                chunk = bytes(x["data"])
            blk += chunk
            disk_len = len(chunk)
            align_bits = struct.unpack_from("<I", x["e"], 0x10)[0] & 0xF0000000
            struct.pack_into("<I", x["e"], 0x10, align_bits | uncomp_len)
            struct.pack_into("<I", x["e"], 0x20, disk_len)
            struct.pack_into("<I", x["e"], 0x30, new_do)

        out = bytearray(self.raw[: self.offs[0]])
        for i, x in enumerate(self.ents):
            out[self.eoff + i * 0x50 : self.eoff + i * 0x50 + 0x50] = x["e"]
        out += blk
        while len(out) % 0x80:
            out.append(0)
        dbg = len(out)
        struct.pack_into("<I", out, 0x0C, dbg)
        for k in (1, 2, 3):
            struct.pack_into("<I", out, 0x18 + 4 * k, dbg)
        out += self.tail
        return bytes(out)


def _find_player_weapon_sets(game_dir: str) -> set:
    """Read CHALLENGEINSTANCES.BNDL to identify all Player WeaponSet IDs (field 0xd0ed6077)."""
    ci_path = os.path.join(game_dir, "update", "GAMELOGIC", "CHALLENGEINSTANCES.BNDL")
    if not os.path.isfile(ci_path):
        ci_path = os.path.join(game_dir, "GAMELOGIC", "CHALLENGEINSTANCES.BNDL")
    if not os.path.isfile(ci_path):
        return set()
    b = Bnd2Bundle(open(ci_path, "rb").read())
    ci_defs = {}
    for x in b.ents:
        if x["tid"] == 0x12:
            d = x["data"]
            h, _, off = struct.unpack_from("<III", d, 0)
            o = off
            fmap = {}
            while o + 20 <= len(d):
                fh, ft, _, fo, _ = struct.unpack_from("<5I", d, o)
                if fh == 0 and ft == 0:
                    break
                fmap[fh] = fo
                o += 20
            if 0xD0ED6077 in fmap:
                ci_defs[h] = fmap[0xD0ED6077]
    player_ws = set()
    for x in b.ents:
        if x["tid"] != 0x13:
            continue
        blob = x["data"]
        for off in range(0, len(blob) - 0x40, 8):
            dh = struct.unpack_from("<I", blob, off + 0x18)[0]
            if dh in ci_defs:
                fo = ci_defs[dh]
                if off + 0x30 + fo + 4 <= len(blob):
                    v = struct.unpack_from("<I", blob, off + 0x30 + fo)[0]
                    if v:
                        player_ws.add(v)
    # Also include Single Race custom weapon sets (2300100..2300104)
    player_ws.update(range(2300100, 2300105))
    return player_ws


def patch_career_bundles(
    game_dir: str,
    unlock_all: bool,
    bounty_mult: int,
    nitrous_boost: bool,
    weapon_charges: int,
    weapon_cooldown: float,
) -> None:
    """
    Build clean Ultimate ASI Loader overrides in update/GAMELOGIC/:
      - update/GAMELOGIC/GAMEPLAY.BNDL : Unlock all cars/weapons/events (ID=222200),
                                         Bounty multiplier (ID=204495 & ID=256883),
                                         Super-Charged Nitrous (ID=256762).
      - update/GAMELOGIC/WEAPONS.BNDL  : Boost Player weapon charges & cooldowns
                                         across Career Mode + Single Race (preserves .sr_orig backup).
    """
    upd_gl = os.path.join(game_dir, "update", "GAMELOGIC")
    os.makedirs(upd_gl, exist_ok=True)

    # 1. Patch GAMEPLAY.BNDL -> update/GAMELOGIC/GAMEPLAY.BNDL
    base_gp = os.path.join(game_dir, "GAMELOGIC", "GAMEPLAY.BNDL")
    upd_gp = os.path.join(upd_gl, "GAMEPLAY.BNDL")
    if os.path.isfile(base_gp):
        gp = Bnd2Bundle(open(base_gp, "rb").read())
        unlocked_cnt, bounty_actions, milestone_awards, nos_patched = 0, 0, 0, 0

        for x in gp.ents:
            if x["tid"] != 0x13 or len(x["data"]) < 0x30:
                continue
            _, dh, iid = struct.unpack_from("<QII", x["data"], 0x10)
            blob = x["data"]

            # ID=222200: Master Career Unlock Table (395 entries: all cars, hypercars, cop interceptors, Level 1-3 weapons, events)
            if unlock_all and iid == 222200 and dh == 0x3F409A86:
                ptr, cnt = struct.unpack_from("<QI", blob, 0x30)
                for k in range(cnt):
                    ep = struct.unpack_from("<Q", blob, ptr + k * 8)[0]
                    req = struct.unpack_from("<I", blob, ep + 0x30 + 20)[0]
                    # Lower every real Bounty unlock (5,000 .. 2,000,000) to 0; keep 10,000,000 Rank 21 cap sentinels intact
                    if 0 < req <= 2_000_000:
                        struct.pack_into("<I", blob, ep + 0x30 + 20, 0)
                        unlocked_cnt += 1
                x["dirty"] = True

            # ID=204495: Live Action & Event Bounty Awards (113 entries: drifts, near misses, takedowns, wins, etc.)
            elif bounty_mult > 1 and iid == 204495 and dh == 0x3F409A86:
                ptr, cnt = struct.unpack_from("<QI", blob, 0x30)
                for k in range(cnt):
                    ep = struct.unpack_from("<Q", blob, ptr + k * 8)[0]
                    val = struct.unpack_from("<I", blob, ep + 0x30 + 20)[0]
                    if 0 < val <= 100_000:
                        struct.pack_into("<I", blob, ep + 0x30 + 20, min(val * bounty_mult, 500_000))
                        bounty_actions += 1
                x["dirty"] = True

            # ID=256883: Career Milestone Bonus Bounty Awards (25 entries x 4 tiers)
            elif bounty_mult > 1 and iid == 256883 and dh == 0x3F409A86:
                ptr, cnt = struct.unpack_from("<QI", blob, 0x30)
                for k in range(cnt):
                    ep = struct.unpack_from("<Q", blob, ptr + k * 8)[0]
                    ap, ac = struct.unpack_from("<QI", blob, ep + 0x30)
                    for j in range(ac):
                        sub_p = struct.unpack_from("<Q", blob, ap + j * 8)[0]
                        award = struct.unpack_from("<I", blob, sub_p + 0x30)[0]
                        if 0 < award <= 100_000:
                            struct.pack_into("<I", blob, sub_p + 0x30, min(award * (bounty_mult // 2 or 1), 500_000))
                            milestone_awards += 1
                x["dirty"] = True

            # ID=256762: NitrousPower & Driving Nitrous Refill Rates (GID 411152)
            elif nitrous_boost and iid == 256762 and dh == 0x6B07AF4B:
                # NitrousPower sub-object at ptr field 0xab32d36a (@ +80 -> 0xc0)
                np_ptr = struct.unpack_from("<Q", blob, 0x30 + 80)[0]
                if np_ptr and np_ptr + 0x40 <= len(blob):
                    p1 = struct.unpack_from("<f", blob, np_ptr + 0x30)[0]
                    p2 = struct.unpack_from("<f", blob, np_ptr + 0x30 + 12)[0]
                    struct.pack_into("<f", blob, np_ptr + 0x30, round(p1 * 1.45, 3))
                    struct.pack_into("<f", blob, np_ptr + 0x30 + 12, round(p2 * 1.50, 3))
                    nos_patched += 1
                # Boost nitrous refill rates (0xd63cff99) on Drifting, NearMiss, HighSpeed, CatchingAir, Slipstreaming
                for ptr_off, rate_off in ((24, 4), (40, 8), (104, 8), (112, 8), (32, 4), (8, 4), (96, 12)):
                    sub_p = struct.unpack_from("<Q", blob, 0x30 + ptr_off)[0]
                    if sub_p and sub_p + 0x30 + rate_off + 4 <= len(blob):
                        cur = struct.unpack_from("<f", blob, sub_p + 0x30 + rate_off)[0]
                        if 0.05 <= cur <= 50.0:
                            struct.pack_into("<f", blob, sub_p + 0x30 + rate_off, round(cur * 2.5, 3))
                            nos_patched += 1
                x["dirty"] = True

        with open(upd_gp, "wb") as f:
            f.write(gp.build())
        print(
            f"[OK] Patched {upd_gp}: "
            f"{unlocked_cnt} car/weapon/event unlocks set to 0 Bounty | "
            f"{bounty_actions} action + {milestone_awards} milestone Bounty awards x{bounty_mult} | "
            f"{nos_patched} Nitrous params boosted."
        )

    # 2. Patch update/GAMELOGIC/WEAPONS.BNDL (preserving .sr_orig backup!)
    upd_wp = os.path.join(upd_gl, "WEAPONS.BNDL")
    orig_wp_bak = upd_wp + ".sr_orig"
    src_wp = upd_wp if os.path.isfile(upd_wp) else os.path.join(game_dir, "GAMELOGIC", "WEAPONS.BNDL")
    if os.path.isfile(src_wp):
        if not os.path.exists(orig_wp_bak):
            shutil.copy2(src_wp, orig_wp_bak)
        wp = Bnd2Bundle(open(orig_wp_bak, "rb").read())
        player_ws = _find_player_weapon_sets(game_dir)
        ws_patched, slots_patched = 0, 0
        slot_offsets = (0, 8, 24, 32, 40, 48, 56, 72)

        for x in wp.ents:
            if x["tid"] != 0x13 or len(x["data"]) < 0x80:
                continue
            _, dh, iid = struct.unpack_from("<QII", x["data"], 0x10)
            if dh != 0x82D52FAF:
                continue
            if player_ws and iid not in player_ws:
                continue
            blob = x["data"]
            modified = False
            for so in slot_offsets:
                p = struct.unpack_from("<Q", blob, 0x30 + so)[0]
                if p and p + 0x3C <= len(blob):
                    charges = struct.unpack_from("<I", blob, p + 0x30)[0]
                    if charges > 0:
                        struct.pack_into("<I", blob, p + 0x30, weapon_charges)
                        struct.pack_into("<f", blob, p + 0x38, weapon_cooldown)
                        slots_patched += 1
                        modified = True
            if modified:
                x["dirty"] = True
                ws_patched += 1

        with open(upd_wp, "wb") as f:
            f.write(wp.build())
        print(
            f"[OK] Patched {upd_wp}: {ws_patched} Player WeaponSets ({slots_patched} weapon slots) "
            f"-> {weapon_charges}x charges, {weapon_cooldown:.1f}s rapid cooldown."
        )


def restore_career_bundles(game_dir: str) -> None:
    upd_gl = os.path.join(game_dir, "update", "GAMELOGIC")
    upd_gp = os.path.join(upd_gl, "GAMEPLAY.BNDL")
    if os.path.isfile(upd_gp):
        os.remove(upd_gp)
        print(f"[OK] Removed Career override {upd_gp} (restored stock progression & Bounty).")
    upd_wp = os.path.join(upd_gl, "WEAPONS.BNDL")
    orig_wp_bak = upd_wp + ".sr_orig"
    if os.path.isfile(orig_wp_bak):
        shutil.copy2(orig_wp_bak, upd_wp)
        print(f"[OK] Restored stock/SingleRace {upd_wp} from .sr_orig backup.")


def apply_gameplay(game_dir: str, preset: str) -> None:
    sr_ini = os.path.join(game_dir, "scripts", "NFSHPR_SingleRace.ini")
    if os.path.isfile(sr_ini):
        bak = sr_ini + ".bak"
        if not os.path.exists(bak):
            shutil.copy2(sr_ini, bak)

        if preset == "stock":
            shutil.copy2(bak, sr_ini)
            print("[OK] Restored stock Single Race gameplay settings.")
        else:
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
            print(f"[OK] Single Race preset '{preset}' applied to {sr_ini}.")

    if preset in ("stock", "classic"):
        restore_career_bundles(game_dir)
    elif preset == "arcade-plus":
        patch_career_bundles(
            game_dir, unlock_all=True, bounty_mult=10, nitrous_boost=True, weapon_charges=5, weapon_cooldown=8.0
        )
    elif preset == "godmode":
        patch_career_bundles(
            game_dir, unlock_all=True, bounty_mult=50, nitrous_boost=True, weapon_charges=9, weapon_cooldown=4.0
        )


def inspect_status(game_dir: str, prefix: str) -> None:
    backup_dir = os.path.join(game_dir, "UI", "MOVIES_BACKUP")
    skipped_cnt = len(os.listdir(backup_dir)) if os.path.isdir(backup_dir) else 0
    sr_asi = os.path.join(game_dir, "scripts", "NFSHPR_SingleRace.asi")
    save_root = get_save_root(prefix)
    cfg_path = os.path.join(save_root, "config.NFS11Save")
    ctrl_path = os.path.join(save_root, "Save", "Default", "controls.NFS11Save")

    print("======================================================================")
    print("  NFS: Hot Pursuit Remastered — Live Configuration Status")
    print("======================================================================")
    print(f"  Intro & Story Skip : {'ENABLED (' + str(skipped_cnt) + ' movies skipped in 0.03s)' if skipped_cnt else 'STOCK'}")
    print(f"  Single Race Unlocker: {'INSTALLED (All 132 cars available on Main Menu)' if os.path.isfile(sr_asi) else 'NOT INSTALLED'}")
    if os.path.isfile(ctrl_path):
        ct = open(ctrl_path, errors="ignore").read()
        steer_l = re.search(r"STEERLEFT=0,([A-Z0-9_]+)", ct)
        cam_l = re.search(r"ROTATECAMERALEFT=0,([A-Z0-9_]+)", ct)
        hb = re.search(r"HANDBRAKE=0,([A-Z0-9_]+)", ct)
        nos = re.search(r"NITROUS=0,([A-Z0-9_]+)", ct)
        print(
            f"  Driving Controls   : NATIVE ARROWS (Steer={steer_l.group(1) if steer_l else '?'}/KEY_RIGHT, "
            f"Gas/Brake=KEY_UP/KEY_DOWN, Handbrake={hb.group(1) if hb else '?'}, "
            f"Nitrous={nos.group(1) if nos else '?'}, CamRotate={cam_l.group(1) if cam_l else '?'})"
        )
    else:
        print("  Driving Controls   : Stock WASD")

    if os.path.isfile(cfg_path):
        c = open(cfg_path, errors="ignore").read()
        w = re.search(r"Width=(\d+)", c)
        h = re.search(r"Height=(\d+)", c)
        dm = re.search(r"DisplayMode=(\d+)", c)
        mb = re.search(r"MotionBlur=(\d+)", c)
        mode_str = "Fullscreen" if (dm and dm.group(1) == "0") else "Windowed"
        print(f"  Display & Clarity  : {w.group(1) if w else '?'}x{h.group(1) if h else '?'} {mode_str} | Ultra Cars & Textures | MotionBlur={'ON' if (mb and mb.group(1)=='1') else 'OFF'}")

    upd_gp = os.path.join(game_dir, "update", "GAMELOGIC", "GAMEPLAY.BNDL")
    upd_wp_bak = os.path.join(game_dir, "update", "GAMELOGIC", "WEAPONS.BNDL.sr_orig")
    if os.path.isfile(upd_gp):
        print("  Career God-Mode    : ACTIVE (All Cars/Weapons/Events Unlocked | 50x Bounty | Super Nitrous | 9x Rapid Weapons)")
    elif os.path.isfile(upd_wp_bak):
        print("  Career God-Mode    : Weapons Patched Only")
    else:
        print("  Career God-Mode    : STOCK")


def main() -> None:
    ap = argparse.ArgumentParser(description="NFS: Hot Pursuit Remastered (2020) Linux Tweak Suite")
    ap.add_argument("--game-dir", default=DEFAULT_GAME_DIR)
    ap.add_argument("--prefix", default=DEFAULT_PREFIX)
    ap.add_argument("--skip-intros", action="store_true", help="Skip all 93 boot logos, story intros & tutorials")
    ap.add_argument("--skip-menu-videos", action="store_true", help="Also blank the 3 menu background video loops")
    ap.add_argument("--restore-intros", action="store_true", help="Restore all original .BIK movies from backup")
    ap.add_argument("--controls", choices=["arrows", "wasd", "dual"], help="Set driving controls ('arrows' = Native Up/Down/Left/Right)")
    ap.add_argument(
        "--graphics",
        choices=list(GRAPHICS_PRESETS.keys()) + ["iris-sharp", "iris-60", "iris-battery"],
        help="Apply graphics & 1080p/900p/720p display preset",
    )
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
        apply_controls(args.game_dir, args.prefix, args.controls)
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
