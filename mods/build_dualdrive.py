#!/usr/bin/env python3
"""
Builds NFSHPR_DualDrive.asi (64-bit Windows PE DLL) on standard Linux using only
system gcc + binutils (ld/objcopy/nm) — no mingw-w64 cross-compiler required.
Automatically computes multi-page section RVAs so .text/.data can grow freely.
"""
import os
import struct
import subprocess
import sys
import tempfile

IMPORTS = [
    "GetModuleHandleA", "LoadLibraryA", "GetProcAddress", "VirtualProtect",
    "CreateThread", "Sleep", "GetPrivateProfileIntA",
    "CreateFileA", "WriteFile", "CloseHandle", "GetCurrentProcessId",
]


def pad(b: bytes, align: int) -> bytes:
    r = len(b) % align
    return b + (b"\x00" * (align - r) if r else b"")


def align_up(v: int, align: int) -> int:
    r = v % align
    return v + (align - r if r else 0)


def build_asi(c_src: str, out_asi: str) -> None:
    with tempfile.TemporaryDirectory() as td:
        iat_s = os.path.join(td, "iat_syms.s")
        with open(iat_s, "w") as f:
            f.write('    .section .idata_iat,"a",@progbits\n')
            for name in IMPORTS:
                f.write(f"    .globl __imp_{name}\n__imp_{name}: .quad 0\n")
            f.write('    .section .note.GNU-stack,"",@progbits\n')

        obj_c = os.path.join(td, "dualdrive.o")
        obj_s = os.path.join(td, "iat_syms.o")
        subprocess.check_call([
            "gcc", "-c", "-O2", "-mabi=ms", "-fPIC", "-fno-plt",
            "-fno-stack-protector", "-fno-asynchronous-unwind-tables",
            "-fcf-protection=none", "-Wall", c_src, "-o", obj_c
        ])
        subprocess.check_call(["gcc", "-c", iat_s, "-o", obj_s])

        # Pass 1: measure .text and .data sizes to compute exact page-aligned RVAs
        probe_lds = os.path.join(td, "probe.lds")
        with open(probe_lds, "w") as f:
            f.write(
                "SECTIONS {\n"
                "  . = 0x1000;\n  .text : { *(.text .text.*) }\n"
                "  . = ALIGN(0x1000);\n  .data : { *(.rodata .rodata.* .data .data.*) *(.bss .bss.* COMMON) }\n"
                "  . = ALIGN(0x1000);\n  .idata_iat : { *(.idata_iat) }\n"
                "}\n"
            )
        probe_elf = os.path.join(td, "probe.elf")
        subprocess.check_call(["ld", "-T", probe_lds, "-e", "DllMain", obj_c, obj_s, "-o", probe_elf])
        sec_t = os.path.join(td, "text.bin")
        sec_d = os.path.join(td, "data.bin")
        subprocess.check_call(["objcopy", "-O", "binary", "--only-section=.text", probe_elf, sec_t])
        subprocess.check_call(["objcopy", "-O", "binary", "--only-section=.data", probe_elf, sec_d])
        t_len = max(16, os.path.getsize(sec_t))
        d_len = max(64, os.path.getsize(sec_d))

        text_rva = 0x1000
        data_rva = text_rva + align_up(t_len, 0x1000)
        idata_rva = data_rva + align_up(d_len, 0x1000)

        # Layout inside .idata:
        #   +0x00: 2x IMAGE_IMPORT_DESCRIPTOR (40B)
        #   +0x28: ILT ((N+1)*8 bytes)
        #   +0x28 + (N+1)*8: IAT ((N+1)*8 bytes)
        tbl_bytes = (len(IMPORTS) + 1) * 8
        ilt_rva = idata_rva + 40
        iat_rva = ilt_rva + tbl_bytes
        hn_start_rva = iat_rva + tbl_bytes

        # Pass 2: final link with exact IAT RVA
        lds = os.path.join(td, "link.lds")
        with open(lds, "w") as f:
            f.write(
                f"SECTIONS {{\n"
                f"  . = {hex(text_rva)};\n  .text : {{ *(.text .text.*) }}\n"
                f"  . = {hex(data_rva)};\n  .data : {{ *(.rodata .rodata.* .data .data.*) *(.bss .bss.* COMMON) }}\n"
                f"  . = {hex(iat_rva)};\n  .idata_iat : {{ *(.idata_iat) }}\n"
                f"}}\n"
            )
        elf = os.path.join(td, "dualdrive.elf")
        subprocess.check_call(["ld", "-T", lds, "-e", "DllMain", obj_c, obj_s, "-o", elf])
        nm_out = subprocess.check_output(["nm", elf], text=True)
        entry_rva = int([l.split()[0] for l in nm_out.splitlines() if l.endswith(" DllMain")][0], 16)

        subprocess.check_call(["objcopy", "-O", "binary", "--only-section=.text", elf, sec_t])
        subprocess.check_call(["objcopy", "-O", "binary", "--only-section=.data", elf, sec_d])
        text_bin = open(sec_t, "rb").read()
        data_bin = open(sec_d, "rb").read()

    hn_buf = bytearray()
    hn_rvas = []
    cur_rva = hn_start_rva
    for name in IMPORTS:
        hn_rvas.append(cur_rva)
        entry = struct.pack("<H", 0) + name.encode("ascii") + b"\x00"
        if len(entry) % 2:
            entry += b"\x00"
        hn_buf += entry
        cur_rva += len(entry)
    dll_name_rva = cur_rva
    hn_buf += b"KERNEL32.dll\x00"

    ilt = b"".join(struct.pack("<Q", r) for r in hn_rvas) + struct.pack("<Q", 0)
    iat = ilt
    desc = struct.pack("<IIIII", ilt_rva, 0, 0, dll_name_rva, iat_rva) + b"\x00" * 20
    idata_bin = desc + ilt + iat + bytes(hn_buf)

    size_of_image = idata_rva + align_up(len(idata_bin), 0x1000)

    dos_hdr = bytearray(0x80)
    dos_hdr[0:2] = b"MZ"
    struct.pack_into("<I", dos_hdr, 0x3C, 0x80)
    coff_hdr = struct.pack("<HHIIIHH", 0x8664, 3, 0x676E0000, 0, 0, 240, 0x2022)
    t_raw, d_raw, i_raw = pad(text_bin, 0x200), pad(data_bin, 0x200), pad(idata_bin, 0x200)

    opt_hdr = bytearray(240)
    struct.pack_into(
        "<HBBIIIIIQIIHHHHHHIIIIHHQQQQII", opt_hdr, 0,
        0x20B, 14, 0, len(t_raw), len(d_raw) + len(i_raw), 0, entry_rva, text_rva,
        0x180000000, 0x1000, 0x200, 6, 0, 0, 0, 6, 0, 0, size_of_image, 0x200, 0, 2, 0x0140,
        0x100000, 0x1000, 0x100000, 0x1000, 0, 16
    )
    struct.pack_into("<II", opt_hdr, 120, idata_rva, 40)
    struct.pack_into("<II", opt_hdr, 208, iat_rva, len(iat))

    def sec_hdr(name: str, vsz: int, rva: int, rsz: int, rptr: int, chars: int) -> bytes:
        return struct.pack("<8sIIIIIIHHI", name.encode().ljust(8, b"\x00"), vsz, rva, rsz, rptr, 0, 0, 0, 0, chars)

    sh1 = sec_hdr(".text", len(text_bin), text_rva, len(t_raw), 0x200, 0x60000020)
    sh2 = sec_hdr(".data", max(len(data_bin), 64), data_rva, len(d_raw), 0x200 + len(t_raw), 0xC0000040)
    sh3 = sec_hdr(".idata", len(idata_bin), idata_rva, len(i_raw), 0x200 + len(t_raw) + len(d_raw), 0xC0000040)

    pe_bytes = pad(bytes(dos_hdr) + b"PE\x00\x00" + coff_hdr + bytes(opt_hdr) + sh1 + sh2 + sh3, 0x200) + t_raw + d_raw + i_raw
    os.makedirs(os.path.dirname(os.path.abspath(out_asi)), exist_ok=True)
    with open(out_asi, "wb") as f:
        f.write(pe_bytes)
    print(f"[OK] Built {out_asi} ({len(pe_bytes)} bytes, SizeOfImage={hex(size_of_image)})")


if __name__ == "__main__":
    here = os.path.dirname(os.path.abspath(__file__))
    src = sys.argv[1] if len(sys.argv) > 1 else os.path.join(here, "dualdrive.c")
    dst = sys.argv[2] if len(sys.argv) > 2 else os.path.join(here, "NFSHPR_DualDrive.asi")
    build_asi(src, dst)
