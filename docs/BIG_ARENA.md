# Distances in big arenas (`TM2_PORT_BIG_ARENA`)

Request 143 (2026-12-24). Port variant only. The header is `include/semantic/big_arena.h`; the helpers are at the
end of `src/semantic/port_variant_arrays.c`. There is no storage and no switch: a build with the define always has it.

## 1. The limit

Retail takes a distance as `SquareRoot0(dx * dx + dy * dy)` (`sub_8013FC44`, LIBGTE): the sum of squares is a 32-bit
int. Two points more than 46,340 apart on one axis (or about 32,768 on two) wrap it, and the root reads them as near.
`VectorNormal` (`sub_8013FE04`) has a tighter limit: it loads each component into a 16-bit GTE register (IR1..IR3)
and adds the squares in 32 bits, so a component past 32,767 gives a wrong direction.

The game's arenas stay well inside both limits (Hong Kong's diagonal is about 31,800).

## 2. The helpers

| Macro (big_arena.h) | With the define | Without it |
| --- | --- | --- |
| `TM2_DIST2(a, b)` | `portDist2(a, b)` | `sub_8013FC44(a * a + b * b)` |
| `TM2_DIST3(a, b, c)` | `portDist3(a, b, c)` | `sub_8013FC44(a * a + b * b + c * c)` |
| `TM2_VEC_NORMAL(in, out)` | `portVecNormal(in, out)` | `VectorNormal(in, out)` |

- `portDist2` / `portDist3` square each component in 64 bits, held as two 32-bit words (16-bit halves, so no
  compiler helper is called). A sum below 2^31 goes to `SquareRoot0` itself, so the answer is retail's to the bit.
  A sum of 2^31 or more takes the exact floor root, found bit by bit (32 steps of a 64-bit square and compare).
  Integer math only, so every machine gets the same answer.
- `portVecNormal` hands the caller's own vector to `VectorNormal` when it fits: every component within +-32,767 and
  the sum of squares below 2^31. Otherwise it halves a copy (each component `>> 1`) until the copy fits, then
  normalises that. The direction keeps about 15 bits of precision.
- `portSumBelow3(dx, dy, dz, r2)` is `hdpIsPtInSphere`'s test, `dx^2 + dy^2 + dz^2 < r2`, in 64 bits. Below 2^31 it is
  retail's compare.

## 3. The sites

| File | Function | What it measures |
| --- | --- | --- |
| screen_deathmatch_result.c | `carPairsUpdate` | every car pair: the distance (`TM2_DIST3`) and the direction (`TM2_VEC_NORMAL`), which the specials' range and the computer cars' weapon choice read |
| ai_steps.c | `aiUpdateTargetRange`, `aiUpdateGoalBearing`, `aiUpdateGoal2Bearing` | `ai->dist` (to the target), `goal_dist`, `goal2_dist` |
| ai_route_nodes.c | `aiChooseNextNode` | `next_dist`, the next leg's length |
| car_crash.c | `carWreckUpdate` | `target_dist` |
| weapon_leap_homing_update.c | `weaponHomingLeapUpdate` (`weaponHomingLeapUpdateOne` with more cars) | the leap's horizontal distance |
| car_wheels.c | `carWheelLandingFallRound`, `carWheelOverRoundSurface` | each wheel against the round surface's centre (4 sites) |
| proximity_update.c | `carCrushContactUpdate` | each wheel against the target |
| camera.c, view_chase_camera_draft.c, world_collapse_warps.c | `viewChaseCamera`, `viewFixedCameraTrack`, `demoWatchNextAiCar` | look point against camera (short, but free) |
| engine_math_near_pass.c | `mathNormalizeVec` | the vector's length (`TM2_DIST3`) |
| engine_clut_anim.c | `debrisBreakModel` | a chunk's flight direction (`TM2_VEC_NORMAL`) |
| engine_hit_detection.c | `hdpIsPtInSphere` | the sphere test (`portSumBelow3`) |
| port_variant_arrays.c | `portBalanceLeapPush` | the leap's push direction (`TM2_VEC_NORMAL`) |

## 4. What doesn't need it

- **Weapon targeting** (`weaponFindTargetAhead` / `Behind`, weapon_targets.c, C, not assembly) rotates the offset by
  the car's 4.12 matrix (`mathMulMatVec`) and compares local x / y with a range under 8,001. No square, no root. The
  product overflows only past about 524,000.
- **The missiles and specials** pick targets through the targeting functions or `carPairDistances`, both covered.
- **The ricochet** (`VectorNormal` of the shot's velocity) and **weaponApplyHit** (a hit direction): velocities, not
  positions.
- car_collision.c, car_rollover.c, screen_pause_menu.c, track_vehicle_ground.c and engine_sound_lists.c (clamped
  first): velocities, car sizes or short ranges, as the request says.
- No assembly calls `SquareRoot0` or `VectorNormal`. The game's hand-written assembly left in hit detection
  (the box tests), rendering and the emitter works on local, shifted coordinates (the 262,000 limit after the level
  shift).

## 5. Other limits

- `mathNormalizeVec` shifts each component left by 12 before dividing: past 524,287 that overflows.
- `mathMulMatVec` (4.12 matrix times a 32-bit vector): about 524,000, as above.
- The root itself: `portDist3` returns an int, correct up to 2^31 - 1 apart (far past any arena).

## 6. The switch (`portBigArena`, request 149)

The 64-bit paths match retail only while a sum of squares stays under 2^31 and a vector's components within
+-32,767. A stock arena can go past that (something far off, a long vector), and there retail wraps. Those wraps are
part of how the game's arenas play, so the helpers take the 64-bit paths only while the port's word `portBigArena`
(port memory, `.port_bss`, in the rollback snapshot and hash) is non-zero:

- `portBigArena` 0 (the default): `portDist2` / `portDist3` hand SquareRoot0 retail's 32-bit sum (wrapped),
  `portSumBelow3` is `hdpIsPtInSphere`'s retail test (`sum < 0 || sum >= r * r` is outside), and `portVecNormal`
  gives VectorNormal the caller's own vector. Every site then computes what retail computes, wraps included.
- `portBigArena` 1: the 64-bit paths of sections 1-2.

The port sets it to 1 only while a mod arena is loaded (the same on every machine) and 0 otherwise. It is defined in
every port variant (so its address doesn't depend on the define); only the helpers read it.

## 7. Checks

- Retail builds are unchanged, and so is a port build without the define.
- `check_custom.py` check 36 checks the callers (`BIG_ARENA_CALLERS`), then runs the helpers in its MIPS
  interpreter: 413 cases per helper (boundaries and seeded random ones up to 200,000) for `portDist2` / `portDist3` (below 2^31
  `SquareRoot0` gets the exact sum, above it the floor root), `portSumBelow3`, `portVecNormal` and
  `hdpIsPtInSphere` far away, all with `portBigArena` 1. Then, with it 0, the same cases against retail's 32-bit
  expressions: SquareRoot0 gets the wrapped sum, the signed compare, VectorNormal the caller's own vector, and a point
  that wraps reads as inside `hdpIsPtInSphere` as in retail.
- Not tested in game.
