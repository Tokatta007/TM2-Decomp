# A load area for big level files (`TM2_PORT_BIG_LEVEL`)

Request 145 (2026-12-25). Port variant only. The header is `include/semantic/big_level.h`.

## 1. Retail

`sessionLoadArenaAndCars` loads the level's DMD at 0x80019C40, after its TMS (and the cars' TMS files) have been
parsed there. The car DMDs then follow the level file. Everything must end below the EXE at 0x800CDC54
(`TM2_PORT_LOW_AREA_END`), which leaves 737,300 bytes.

The level file is never relocated. Its pointers are built for 0x80019C40 (header word +0x0C), and it is read where it
lies:
- `worldLoadStartObjects` (every round start, from `arenaResetSystems`) reads the world shift at 0x80019C50, the root
  count at 0x80019C58 and the root words from 0x80019C5C, and hands each root to `dbscanHierarchy` as it is.
- The port's `portFarLodScanLevel` (request 30) and `portDmdMutableList` (request 54, the rollback list) read the same
  roots.

The car files are relocated by `assetInstallImage`, through `modelRelocate`. That can't be used on the level file:
- It runs `modelRemapTextures` on every mesh, which retail never does for the level (its textures are already where
  the arena's TMS puts them).
- It writes 0xB1 into byte +1 of every node it relocates. In level files that byte is data (type 9 nodes use it).
- It adds the delta to every mesh's +8 word. In the level files that word points past the end of the file, to the
  same address in every mesh of a file, so it isn't a pointer into the file.
- It skips type 9's +0x0C, the `AnimSteps` child that `animSetStep` and `animControl` follow (FREEWAY's id 501 and
  440 nodes, PARIS's and PARIS2's id 3200).

## 2. With the define

`-DTM2_PORT_BIG_LEVEL` adds the area and the code. Nothing changes until the port sets the switch.

| Symbol | Bytes | What |
| --- | --- | --- |
| `portLevelOptions` | 4 | the switch, set by the port before a load. Bit 0 (`TM2_PORT_LEVEL_OPT_AREA`): the level DMD goes to the area. 0 = retail |
| `portLevelDmdArea` | 0x200800 | the area: 2 MiB and one CD sector (`fileioReadFile` reads whole 2,048-byte sectors) |
| `portLevelDmdBase` | 4 | where the last load put the level file: 0x80019C40 or the area (0 before any load) |
| `portLevelDmdSize` | 4 | the loaded file's size; 0 = no file, or refused |
| `portLevelRelocMarks` | 0x10040 | one bit per word of the area, for the relocation |

All five are in `.port_bss`, after `portMoverCount` (tsv group `one:levelarea+`, so they exist only with the define).

**The load.** `sessionLoadArenaAndCars` calls `portLevelLoad` for the level DMD:
- Bit 0 clear: retail's load at 0x80019C40.
- Bit 0 set:
  - `fileioOpenFile` gives the size. If its whole sectors don't fit the area, nothing is read and `portLevelDmdSize`
    is 0. Otherwise `fileioLoadFileIntoRam` reads it into the area, as retail reads it at 0x80019C40.
  - `portLevelRelocate` then relocates it, once per load.
  - The load takes no room at 0x80019C40, so the car DMDs that follow the level there start at 0x80019C40. With
    `portCarOptions` bit 1 they go to `portCarDmdArea` as before.
- The TMS files are still loaded and parsed at 0x80019C40.

**The relocation.** `portLevelRelocate` walks every node from every root, with `modelRelocate`'s node layouts, plus:
- type 9's +0x0C;
- the anim child (type 3, +0x1C), the hit box's anim (types 7 and 8, +0x0C) and the step child are walked too.

It moves a pointer word by `area - 0x80019C40` only when the word points inside the file, and moves each word once
(the marks: nodes and records shared by several parents are common). It leaves alone:
- the header, including its root words (every reader adds the delta, as `assetInstallImage` does for a car);
- the copy of the root list at the end of the file;
- every other byte: the flag bytes, the textures, and the meshes' +8 words that point past the file.

Over the disc's 14 arena files, this moves every word that points inside its file except those in the header and the
trailing root list. Mod files built for 0x80019C40 in the same format need nothing else.

**The readers.** All three follow `portLevelDmdBase` (`TM2_LEVEL_BASE()`):
- `worldLoadStartObjects` reads the header there and hands `dbscanHierarchy` each root plus the delta. It reads the file
  as it is at every round start; nothing is relocated twice.
- `portFarLodScanLevel`.
- `portDmdMutableList` (the level's roots plus the delta, like the cars').

**Not covered.** Anything that reads the level file at fixed addresses still assumes 0x80019C40. Don't run it with the
area in use:
- The hidden-area fixes (requests 97, 104, 119, 129, 134) and the Glacier fire (request 120) patch stock arenas'
  nodes by address, after checking the bytes.
- The port's own readers.

**Rollback.** The area is port `.bss`, inside the `port.bss` range of `rollback_regions.tsv`, as `portCarDmdArea` is.
The level nodes' fields a step writes are also in the `dmd` row (`portDmdMutableList`).

Without the define, or with bit 0 clear, the load and every reader are retail's.

## 3. Checks

- Retail builds are unchanged, and so is a port build without the define.
- `check_custom.py` check 38 runs in its MIPS interpreter, with each of the 14 arena files read from the disc image:
  - The area and its marks are in port memory, with room.
  - `portLevelRelocate`, on the file copied into the area, moves exactly the words that point inside the file
    (outside the header and the trailing root list) by the delta, and leaves every other byte.
  - `worldLoadStartObjects`, run twice (two round starts), hands `dbscanHierarchy` each root plus the delta and the
    file's world shift both times, and writes nothing in the file.
  - `portLevelLoad`: bit 0 clear loads at 0x80019C40; set, into the area, relocated; a file too big is not read.
- Not tested in game.
