# Path movers for mod arenas (request 141)

A mod arena can have things that run along a path: a train, a roller coaster, a platform. Cars can ride on top of
them and get hit by them, as with Hong Kong's two trains. The port moves the models itself. The port variant's
`TM2_PORT_MOVERS` gives it what it can't do from outside: riding a moving surface, and a train's kind of hit.
Retail, Hong Kong and the game's own arenas are unchanged.

## 1. Retail: Hong Kong's trains

- **Riding.** Each train's roof is a moving surface: the last two of `terrainSurfaceCount`
  (`trackVehicleSurfaceSet`, surface `terrainSurfaceCount - (n + 1)` for train n).
  - `carWheelProbe` tests them after the wheel's own section, when `worldMovingSurfaceCount` answers 2. It answers 2
    only at level 8 and on a section that `worldSectionHasMovingSurfaces` lists. A wheel on one sets `moving` and
    `object` (the train's number).
  - `carWheelsUpdate` then moves a riding car by the train's step (`trackVehicleGetMove`, record +40) and turn
    (`trackVehicleGetTurn`, record +8). It also nudges the car towards the train's centre (`worldTrackVehiclePos`),
    1 a step (2 with all four wheels on it).
  - It runs for computer cars as well as humans (`aiMovementUpdate` and `humanCarTick` both call it), so computer cars
    ride too.
  - A human riding regenerates weapons and health (`humanCarTick`, `state.riding`).
- **Hits.** `carContactResolve` handles a contact with object 100 or 101, for a computer car only within 4000 of
  its target. It compares the train's heading with the bearing from the train to the car:
  - **side** (1707 or more off): damage 1, speed clamped, the body turned;
  - **head-on** (under 341): damage 3, a spin-out;
  - **glancing** (between): `3 * |rsin(steer / 4) * speed| / speed_cap / 4096`, and the car is pushed off.

  Only a human takes the damage there (`carApplyDamage`). A glancing hit's record then goes on to
  `carContactsApply`, which takes it from a human a second time. `targetDamage(506 / 507)` scores the train.

## 2. `TM2_PORT_MOVERS`

The port variant only (`#error` without it). The storage is in every variant: `portMovers` and `portMoverCount`
in `.port_bss`, so it is in the rollback snapshot and hash. The code that reads it is behind the define.

### The table (`include/semantic/movers.h`)

`struct TM2PortMover portMovers[16]`, 40 bytes each, and `int portMoverCount` (0..16; 0 = none, retail):

| Offset | Field | Meaning |
| --- | --- | --- |
| +0x00 | `pos[3]` | the mover's centre (s32) |
| +0x0C | `heading` | 4096 a turn; it decides which side a car was hit from |
| +0x10 | `move[3]` | this step's movement (s32), as a train's record +40 |
| +0x1C | `turn` | this step's heading change, as a train's record +8 |
| +0x20 | `obj` | the scene object a car's contact reports (`contact->obj`); 0 = none |
| +0x24 | `damage` | 0..255: the head-on hit's damage (a train's is 3); 0 = pushes, no damage |
| +0x25 | `on` | 1 = hits as a mover; 0 = its object is a plain object |
| +0x26 | `regen` | 1 = a human riding it regenerates as on a Hong Kong train |
| +0x27 | pad | |

The movers are live while `portMoverCount > 0` and the level isn't Hong Kong's (`gameGetLevel() != 8`). A mod
arena plays as level 7.

### What changes while they are live

- **Riding.** `worldMovingSurfaceCount` answers `portMoverCount` (at most 16) for every section, so every wheel
  tests the last `portMoverCount` surfaces. `trackVehicleGetMove`, `trackVehicleGetTurn` and `worldTrackVehiclePos`
  answer mover i's `move`, `turn` and `pos`. Computer cars ride as humans do, through the same `carWheelsUpdate`.
  Nothing new was needed for them. Their route following knows nothing of movers.
- **Regeneration.** A human riding a mover regenerates only when its `regen` is 1. Otherwise the ride counts as not
  riding. Hong Kong's trains always regenerate, as in retail.
- **Hits.** A contact with `portMovers[i].obj` of a mover whose `on` is 1 is handled as a train's
  (`portMoverFind`, called by `carContactResolve` only), with the mover's `pos` and `heading`:
  - side: `(damage + 2) / 3` (a train's 1 at damage 3);
  - head-on: `damage`, and the spin-out;
  - glancing: `damage * (|rsin(steer / 4) * speed| / speed_cap) / 4096` (a train's scaling; divided first, so 255
    doesn't overflow).

  The speed clamp, the body turn, the spin-out and the push are a train's, with the same `rand()` calls.
  - Every car takes the damage: computer cars as well as humans, with no target-distance limit. A type 0xF0 car
    (Dark Tooth's truck) takes none, as from a train.
  - Damage is taken once: the record's damage is cleared after `carApplyDamage`, so a glancing hit isn't taken
    again. Damage 0 takes none.
  - No `targetDamage`.

  A mover whose `on` is 0 is a plain object (the contact is used up, nothing happens), as is an object that isn't
  a mover's.

## 3. What the port does

- **Marking a mover's object:** put its `TM2Object *` in `portMovers[i].obj`. No id range is needed: the match is
  by pointer. The object's own id must be under 6000 and not 8 (`carContactResolve` handles higher ids as walls),
  and not 100 or 101. Ids such as 4100..4109 qualify.
- **A mover must be a scene object of its own**, not a node inside the level model. The hit pass (`hdpPassRun`
  8014FAB0) walks the level model first, with the car's point in world space, and every hit found there reports
  the root object (`csGetRoot`) as `contact->obj`. Then it walks every object in the object list (`csListHead`;
  skipped: the car's own object and any object whose +8 & +0xC is 0). For each, it moves the point into the object's
  frame (position +0xA8, matrix +0x80) and walks the object's model, so those hit boxes move with the object. Matching
  the root would make the whole arena a mover. Do as Hong Kong does for its trains (`worldLoadObject` 506 / 507,
  `worldTrackVehicleAttach`):
  - `cs = dbInitCsForAModel(model)` (`csAlloc`, `csListAdd`, `csSetModel`), then set its id at +0x118;
  - every step, write the position at +0xA8 (s32 x 3, the cars' units), the rotation at +0xA0 (s16 x 3), and
    `RotMatrixYXZ(cs + 0xA0, cs + 0x80)`, as `worldTrackVehiclePlace` does. Leave +0x0C non-zero: `worldLoadObject`'s
    case 3 clears it, and that takes the object out of the hit pass.

  A node of the level model given to `dbInitCsForAModel` is still part of the level model: it would be drawn and hit
  twice, once at rest. Give the object a copy of the node instead. Copy the transform node (type 5, 40 + 4n bytes,
  `FILE_FORMATS.md`) into port memory, with its children shared, rotation identity, translation 0 and flags +0x27
  = 0. Then set bits 0 and 1 of the original's +0x27 (skip in hit tests, not drawn). The object's position and
  rotation are then the mover's own. If the node sits under a scale node (type 12) whose shift differs from a scene
  object's, wrap the copy in a scale node with that shift.
- **Every step, before the world and the cars update:**
  - write each mover's `pos`, `heading`, `move`, `turn`, `damage`, `on` and `regen`, and `portMoverCount`;
  - write mover i's roof as surface `terrainSurfaceCount - (i + 1)`, as `trackVehicleSurfaceSet` does. With
    `TM2_PORT_SURFACES` the table has room past 225 (`MOD_SURFACES.md`).

  The moving surfaces are the last `portMoverCount` of `terrainSurfaceCount`; each section's own ranges must stop
  before them.
- **Clearing:** set `portMoverCount` to 0 when the arena unloads. The table is game state: write it from the step's
  own data, not the frame's.

## 4. Checks

`check_custom.py` check 35 (`TM2_PORT_MOVERS`):
- `portMoverFind` is in `.port_text`, reaches no `rand()`, and is called by `carContactResolve` only.
- `portMovers` and `portMoverCount` are in port memory.
- `worldMovingSurfaceCount` for every section: the count (at most 16) at level 7, 0 with no movers, Hong Kong's
  own at level 8.
- The three riding accessors: the movers' at level 7, the train records' at level 8.
- `portMoverFind`: the live mover only.
- `carContactResolve` on a made-up computer car 9000 from its target, hit by a mover with damage 200:
  - side 67;
  - head-on 200 and one spin-out;
  - glancing 19;
  - each taken once, with no `targetDamage`;
  - damage 0, off, level 8 and no movers take none.

Not tested in game.
