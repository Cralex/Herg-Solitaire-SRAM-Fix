#!/usr/bin/env python3
"""Build the SRAM-clear fix for Herg's Solitaire (GBA, game code HRG1).

Usage: python3 tools/make_patch.py "Herg's Solitaire.gba"

Writes:
  herg-solitaire-sram-fix.ips   the patch (repo root)
  build/Herg's Solitaire (SRAM fix).gba   a patched ROM, for testing

The bug: on a fresh save the game clears SRAM with a generic memset
(0x0801C28C) that writes 32 bits at a time. SRAM has an 8-bit bus, so only
every fourth byte is cleared. Every other game's statistics slot is left
holding 0xFFFF00FF values whose checksum happens to be valid.

The fix: send that call to a small routine appended to the ROM that clears
SRAM one byte at a time. The patch also appends an "SRAM_V113" save-type tag
so that emulators detect the save type reliably.
"""
import hashlib
import struct
import sys
from pathlib import Path

ORIGINAL_SHA1 = "c19ab3d92aab4a318bf1a9482316f17fd252cc4a"
ORIGINAL_SIZE = 0x39CD0
ROM_BASE = 0x08000000

CALL_SITE = 0x8494        # ARM: bl memset ; memset(0x0E000000, 0, 0x10000)
OLD_CALL = 0x801C28C      # generic memset (word/STM stores)
NEW_ROUTINE = ORIGINAL_SIZE  # appended right after the original data

# void sram_clear(u8 *dst /*r0*/, int value /*r1*/, int len /*r2*/), ARM mode
SRAM_CLEAR = [
    0xE2522001,  # loop: subs   r2, r2, #1
    0xA4C01001,  #       strbge r1, [r0], #1
    0xCAFFFFFC,  #       bgt    loop
    0xE12FFF1E,  #       bx     lr
]
SAVE_TAG = b"SRAM_V113\0\0\0"  # word-aligned save-type tag


def arm_bl(src, dst):
    off = (dst - (src + 8)) >> 2
    return 0xEB000000 | (off & 0xFFFFFF)


def ips(records):
    out = bytearray(b"PATCH")
    for off, data in records:
        assert off < 0x1000000 and off != 0x454F46 and len(data) < 0x10000
        out += off.to_bytes(3, "big") + len(data).to_bytes(2, "big") + data
    return bytes(out + b"EOF")


def main():
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    rom = bytearray(Path(sys.argv[1]).read_bytes())
    if hashlib.sha1(rom).hexdigest() != ORIGINAL_SHA1:
        sys.exit("Unexpected ROM: SHA-1 does not match the original release.")

    old = struct.unpack_from("<I", rom, CALL_SITE)[0]
    assert old == arm_bl(ROM_BASE + CALL_SITE, OLD_CALL), hex(old)

    call = struct.pack("<I", arm_bl(ROM_BASE + CALL_SITE, ROM_BASE + NEW_ROUTINE))
    tail = b"".join(struct.pack("<I", w) for w in SRAM_CLEAR) + SAVE_TAG
    records = [(CALL_SITE, call), (NEW_ROUTINE, tail)]

    patched = bytearray(rom)
    for off, data in records:
        patched[off:off + len(data)] = data

    root = Path(__file__).resolve().parent.parent
    (root / "herg-solitaire-sram-fix.ips").write_bytes(ips(records))
    (root / "build").mkdir(exist_ok=True)
    out = root / "build" / "Herg's Solitaire (SRAM fix).gba"
    out.write_bytes(patched)
    print("patch:  herg-solitaire-sram-fix.ips")
    print("rom:   ", out.relative_to(root), hashlib.sha1(patched).hexdigest())


if __name__ == "__main__":
    main()
