# More map pickups (`TM2_PORT_MANY_PICKUPS`)

Request 144 (2026-12-25). Port variant only. The header is `include/semantic/pickups.h`.

## 1. Retail

An arena has at most 50 map pickups, in two tables:

| Table | Retail address | Entry | What |
| --- | --- | --- | --- |
| `pickupSlots` | 80183F7C | 16 bytes: +0 id (401..430), +2 active, +4 x, +8 y, +12 z (and the kind) | the slot records |
| `pickupObjects` | 8018F6BC | 4 bytes | each slot's model (kind 1) or sprite (kind 4) node |

The bounds:
- `pickupRegister` takes `index < 51`, one past the table: slot 50 would land on `pickupAmmoTable`.
- `pickupRegisterObject` and `pickupSetVisible` (twice) take `index < 50`.
- `pickupSlotsReset` clears 50 active words, and `objRegistriesReset` clears 50 nodes.

Only these six functions reach the tables (`pickupRespawnTick` and `pickupApply` index them by a slot number). No
assembly does.

## 2. With the define

`-DTM2_PORT_MANY_PICKUPS[=N]` gives room for N pickups (51..1024). The bare define means 128.
- **The tables.** Both move to `.port_bss` with N entries each. They're `pickupSlots` and `pickupObjects` in the
  link's symbols, so the port reads their addresses there. The tsv group is `pickups+` and the move is linear: every
  reader and writer of the retail tables uses the new ones.
- **The bounds.** Every bound is N, `pickupRegister`'s too (`index < N`, so no slot past the table).
- **The port's own code.**
  - `portBalancePickupShowable` / `portBalancePickupSlot` (request 67, bit 23) keep a mask of `(N + 31) / 32` words.
  - `portPickupSpecialBuild` walks N nodes.
- **Arenas of 50 or fewer.** They behave exactly as before: the same slots, the same `rand()` draws (`pickupRespawnTick`'s
  `rand() % pickupRegisteredCount`), the same results. The slots past an arena's count stay as `pickupSlotsReset`
  leaves them, as retail's slots past the count do.
- **Rollback.** Both tables are port `.bss`, so they're in the rollback snapshot and the hash.

Without the define, the tables and the bounds stay retail's.

## 3. Checks

- Retail builds are unchanged, and so is a port build without the define.
- `check_custom.py` check 37 runs in its MIPS interpreter:
  - Both tables are in port memory with room for N entries, and no relocation reaches the retail storage.
  - `pickupRegister` fills slot N - 1 and refuses N.
  - `pickupSlotsReset` and `objRegistriesReset` clear all N.
  - `pickupRegisterObject` stores slot N - 1 and refuses N.
  - `pickupSetVisible` reaches slot N - 1's model and sprite.
  - With `TM2_PORT_BALANCE`: `portBalancePickupSlot` on a made-up level of N pickups picks the taken ones past 64.
- Not tested in game.
