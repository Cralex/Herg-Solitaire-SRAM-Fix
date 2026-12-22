# Herg's Solitaire SRAM fix

An IPS patch for the freeware Game Boy Advance game *Herg's Solitaire* (game code `HRG1`).

## The problem

On a new save, accurate emulators such as mGBA show broken statistics for every other game in the list from the very start: a games played count like 255 and a current streak like **L65281**.

The game clears its save memory on first boot with a general-purpose `memset` that writes 32 bits at a time. GBA SRAM has an 8-bit bus, so each 32-bit write stores only one byte, and three bytes out of every four keep their previous value (`0xFF` in a blank save). Each game's statistics slot is 50 bytes long, so the slots alternate between two alignments. On slots of one alignment the checksum fails, and the game resets the stats to zero. On slots of the other alignment the checksum *passes* by coincidence, so the game loads every value as `0xFFFF00FF`, which reads as −65281.

## What the patch changes

- The first-boot clear calls a new routine that writes SRAM one byte at a time.
- An `SRAM_V113` save-type tag is added so that emulators detect battery-backed SRAM reliably.

No other code is changed. The new data is appended after the end of the original ROM (+28 bytes).

## Applying it

Apply `herg-solitaire-sram-fix.ips` to an unmodified ROM with any IPS patcher, for example [Floating IPS](https://github.com/Alcaro/Flips) or [Rom Patcher JS](https://www.marcrobledo.com/RomPatcher.js/). Alternatively, use your emulator's soft-patching: mGBA, for example, loads an `.ips` placed next to the ROM under the same name.

| | Size | CRC32 | SHA-1 |
|---|---|---|---|
| Original ROM | 236,752 | `e0db7265` | `c19ab3d92aab4a318bf1a9482316f17fd252cc4a` |
| Patched ROM | 236,780 | `0b7479c1` | `c95d2009fe21118dbbf84427601e6c4a01db0909` |

**Existing saves:** a save made with the unpatched game keeps its bad statistics, because the game only clears the save when it finds none. Delete the old `.sav` file before your first launch of the patched ROM. This also resets your settings.

## Building the patch

`tools/make_patch.py` produces the patch from the original ROM. It needs only Python 3 with no extra packages:

```sh
python3 tools/make_patch.py "Herg's Solitaire.gba"
```

It checks the ROM's SHA-1, then writes `herg-solitaire-sram-fix.ips`, plus a patched ROM in `build/` for testing.

The ROM itself is not included in this repository.
