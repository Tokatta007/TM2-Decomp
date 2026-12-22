# More ground surfaces for mod arenas (request 140)

Mod arenas made with the port's map editor can need far more ground than the game's arenas. A large one needs
about 450 ground surfaces, and retail has room for 225. This page covers the port variant's `TM2_PORT_SURFACES`,
which raises that limit. Retail and the game's own arenas are unchanged.

## 1. Retail

- **The surface table.** `worldSurfaces` (801B0418) holds 225 records of 28 bytes (`TM2Surface`, `car_wheels.c`):
  type, mode, section, size, sin / cos, four corner heights and the origin. It ends at 801B1A94. The RMP loaders
  (`terrain_load.c`, `terrain_load_presets.c`) copy the file's 6300 bytes into it and set `terrainSurfaceCount`.
  The moving surfaces of the track vehicles are the last of that count (`trackVehicleSurfaceSet`,
  `terrainSurfaceCount - (n + 1)`).
- **The section ranges.** Each section's surfaces are one range, first..last, in two 35-byte tables inside the GRP
  image: `worldSectionFirstSurface` (801AAF92) and `worldSectionLastSurface` (801AAFB5). A section without surfaces
  has 1..0. These readers walk the range:
  - `carWheelProbe`, the wheels' ground;
  - `worldGroundHeightAt`, the ground-height search;
  - `wheelSectionUpdate`, a wheel's section change;
  - `worldSectionSetHeight`, `worldSectionAddHeight` and `worldSectionDisable`: set pieces, Paris's tower and the
    falling ground.

  `eiffelTowerSetFallenSurfaces` writes sections 13 and 15.
- **Why it can't grow in place.** A byte holds only 0..255. Right after the table come other game data
  (`mathLeadingZeroTable` at 801B1CC0), so it can't be made longer where it is.

Surface indices elsewhere are already 16 bits: the wheel record's surface (+0x0A), next surface (+0x0C) and object
(+0x0E).

## 2. `TM2_PORT_SURFACES=N`

`-DTM2_PORT_SURFACES=N` is a port define (`--port-define`) and needs the port variant. N is the number of surfaces,
226..4096; the bare define means 512.

- **The table** moves to `.port_bss` with N records: `port_variant_arrays.c`, tsv row `worldSurfaces`, group
  `surfaces+`, layout linear. Every relocation into the retail table, including those at an offset such as
  `trackVehicleSurfaceSet`'s 801B0420, resolves to the new table. The retail storage stays where it is, unused, and
  `terrain_records.c` leaves its definition out. `--port-limits 2` (the placement check) forces 225, so the table
  stays retail's there.
- **The ranges** become 16 bits: `portSectionFirstSurface` and `portSectionLastSurface`, 35 halfwords each in
  `.port_bss` (tsv `one:surfaces+`). Every reader and writer listed in 1 uses them, through `TM2_SECTION_FIRST`,
  `TM2_SECTION_LAST` and `TM2_SECTION_SET` (`include/semantic/world_surfaces.h`). Without the define those macros
  are retail's bytes, and the game's code is unchanged.
- **Loading.** Every GRP loader (`LOAD_GRP`, 11 functions) still copies the GRP's 6036 bytes, then calls
  `portSectionRangesFromGrp`. That copies the 35 + 35 bytes into the halfwords, so the game's arenas behave as
  before. Every RMP loader (`LOAD_RMP`, 11 functions) still copies 6300 bytes (225 records), then calls
  `portSurfacesClearTail`. That clears records 225..N-1, so no earlier arena's records are left.
- **Paris's tower** (`eiffelTowerSetFallenSurfaces`) writes the halfwords. The GRP bytes are no longer read once
  they have been copied.
- **Los Angeles's added ground** (`TM2_PORT_FWY_GROUND`, `portFwyGroundAdd`) reads and moves the halfwords, and its
  room check is `TM2_MAX_SURFACES`.

### Game state

The table and both range arrays are in `.port_bss`, so they are in the rollback snapshot and the hash, with the
rest of the port storage (`rollback_regions.tsv` `port.bss`). The heights change in a battle (the tower, set pieces,
`worldSectionSetHeight`) and are restored with the rest. After the same arena load every machine has the same
table, because the tail is cleared.

### Retail bug 13

Retail's `renderMatrixSlots[200]` overflow writes 32 bytes over the first surface record (`RETAIL_BUGS.md` 13).
With the table moved, the overflow lands in the unused retail storage instead. `TM2_PORT_RENDER_SLOTS` removes the
overflow itself.

## 3. What the port does

- **Where to write.** Read the new table's address from the link map: the symbol `worldSurfaces`, in `.port_bss`.
  The ranges are `portSectionFirstSurface` and `portSectionLastSurface`. The addresses change with the build's
  storage, so take them from the map, not a constant.
- **When to write.** After the arena's RMP loader returns, write up to N × 28 bytes of `arena.rmp` to
  `worldSurfaces`. The loader's own 6300-byte copy and tail clear come first. Set `terrainSurfaceCount` as now.
- **The ranges.** After the GRP loader, write each section's first and last surface (16 bits) to the two arrays.
  The GRP's bytes are copied into them on load, so sections whose ranges fit in a byte need nothing more. Write the
  halfwords for any range past 255, and set pieces write them too (`_ground`).
- **The moving surfaces** stay the last of `terrainSurfaceCount`. With 450 surfaces the track vehicles' records
  are 450 - (n + 1).

## 4. Checks

`check_custom.py` check 34 (`TM2_PORT_SURFACES`):
- the table is in port memory with room for N records, and the two range arrays have 70 bytes each;
- no relocation of the link reaches the retail table;
- only `portSectionRangesFromGrp` reads the byte ranges;
- all 11 GRP loaders call `portSectionRangesFromGrp`, and all 11 RMP loaders call `portSurfacesClearTail`.

Then, in the interpreter, on the disc's ICE.GRP and ICE.RMP:
- `portSectionRangesFromGrp` fills the halfwords from the bytes;
- the tower writes the halfwords and not the bytes;
- `portSurfacesClearTail` leaves the disc's 6300 bytes and zeros after them;
- with every record moved past 255 (the byte ranges left stale, the records below cleared), `worldGroundHeightAt`
  gives the disc's heights over a grid;
- `worldSectionSetHeight` writes exactly its section's moved records.

Check 24 (LA's added ground) reads the halfwords when the define is there.

Not tested in game.
