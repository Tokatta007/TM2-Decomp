# More breakables (`TM2_PORT_MANY_TARGETS`)

Request 146 (2026-12-25). Port variant only. The header is `include/semantic/targets.h`.

## 1. Retail

An arena has at most 50 breakables (the level's objects 500..510 and 519..520), in two tables:

| Table | Retail address | Entry | What |
| --- | --- | --- | --- |
| `targetPool` | 801909D0 | 20 bytes: +0 type, +2 instance, +4 counter (< 0 free), +6 flag, +8 x, +12 y, +16 z | the records |
| `objRegTargetObjects` | 8018F784 | 4 bytes | each breakable's level object, by instance |

At load, `worldLoadObject` numbers the objects from `worldLoadTargetIndex` and calls `objRegistryAdd` and then
`targetRegister`.
- `objRegistryAdd` appends a type-9 object at `regObjectListCount`, while that count is below 50, and writes the count
  into the object's +4. That's the instance `targetRegister` stores.
- `targetRegister` takes the first free record (`targetPoolFindFree`, `i < 50`). Past 50 it prints its error and
  skips the object.

The walks of 50:
- `targetPoolReset` frees 50 records, and `objRegistriesReset` clears 50 objects.
- `targetDamage` looks the record up by type and instance. When the counter runs out, `objRegistrySetStep` (and
  `targetGetLevelObject`) reach the level object by its instance.
- `areaDamage`, `weaponFireSpecial` (the basic weapons' nearby check), `projectileHitTest`, `weaponSlamSwingUpdate`
  and the tornado all walk the pool.
  - `projectileHitTest` returns slot + 500 as a hit id. `weaponApplyHit` reads ids 500..5999 (but 3503 and 3504)
    back as `targetPool[id - 500]`.

No assembly reaches either table. `D_8018F84C` (50 words) is cleared with them but never read, so it stays retail's.

## 2. With the define

`-DTM2_PORT_MANY_TARGETS[=N]` gives room for N breakables (51..1024). The bare define means 256.
- **The tables.** Both move to `.port_bss` with N entries each. They're `targetPool` and `objRegTargetObjects` in the
  link's symbols, so the port reads their addresses there. The tsv group is `targets+` and the move is linear: every
  reader and writer of the retail tables uses the new ones.
- **The bounds.** Every bound of 50 above is N: `targetPoolReset`, `targetPoolFindFree`, `targetDamage`, `areaDamage`,
  `weaponFireSpecial`, `projectileHitTest`, `weaponSlamSwingUpdate`, the tornado,
  `objRegistryAdd` and `objRegistriesReset`.
- **Hit ids.** These now run from 500 to N + 499, which is 755 at 256 and 1523 at 1024. They stay below 3503, so
  `weaponApplyHit`'s ranges still hold.
- **Arenas of 50 or fewer.** They behave exactly as before: the same slots, in the same order, with the same results.
  The records past an arena's count stay free (counter -1), and the objects past it stay 0.
- **Rollback.** Both tables are port `.bss`, so they're in the rollback snapshot and the hash.

Without the define, the tables and the bounds stay retail's.

### Kept from retail

- `targetLevelEventUpdate` (the second level event, 519) indexes `targetPool` by the event's instance, not by its
  slot. The two are equal whenever every breakable before it is a type-9 object, as on the disc.
- `strike_update.c` counts a hit only from id 501 up, so slot 0 is never a strike's target. That's retail's test.

## 3. Checks

- Retail builds are unchanged, and so is a port build without the define.
- `check_custom.py` check 39 runs in its MIPS interpreter:
  - Both tables are in port memory with room for N entries, and no relocation reaches the retail storage.
  - `targetPoolReset` frees all N records.
  - `targetRegister` fills slots 0..N-1 in order and refuses the next one (its printf).
  - `objRegistryAdd` appends N objects with their instances and refuses the next one; `objRegistriesReset` clears
    all N.
  - `targetDamage` finds slot N - 1, lowers its counter and steps its level object.
  - `projectileHitTest` returns N + 499 for a breakable in the last slot.
  - `areaDamage`, `weaponFireSpecial`, `weaponSlamSwingUpdate` and the tornado bound their walks by N (as a compare,
    or as the byte offset 20 N).
- Not tested in game.
