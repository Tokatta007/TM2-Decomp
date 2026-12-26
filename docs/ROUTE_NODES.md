# More route points, and the port's way past 140 (`TM2_PORT_ROUTE_NODES`)

Request 147 (2026-12-26). Port variant only. The header is `include/semantic/route_nodes.h`.

## 1. Retail

The computer cars drive over at most 140 route points:

| Table | Retail address | Entry | What |
| --- | --- | --- | --- |
| `aiRouteNodes` | 801B1DE8 | 24 bytes: +0 x, +4 y, +8 z, +10 next[] (s16), +22 count, +23 route section | the points |
| `aiRouteTransitionTables` | 801A9B9C | [3][35][35] bytes | by [section][target section]: [0] the node to head for, [1] the section to follow, [2] the link target |

- A PTS file fills the points: `aiRouteLoadTrack` and the per-arena loaders (ai_route_loaders.c) copy 0xD20 bytes and
  set `aiRouteNodeCount`.
- The walkers use `aiRouteNodeCount`: `aiRouteNodeRemove`, `aiRouteRemoveSectionNodes` and `carNearestRoutePoint`.
  The rest index by node number: `aiChooseNextNode`, `aiPickLinkNode`, `aiSetSegmentSpeed`, `aiFollowRouteTarget`,
  `humanCarPlaceAtStart` and the arena patches. Every node field is an s16: the AI's `node`, `node_next`,
  `node_prev` and `link_node`, the human's `route_node`, and the points' `next[]`.
- The way between sections comes only from the tables, read by section, and their nodes are s8. So no table can
  name a node past 127, and 35 sections cannot describe a big arena's way.
  - `aiFollowRouteTarget` reads all three tables.
  - `aiMovementUpdate` and `aiTryRouteToTarget` read table 2 (`aiRouteLinkTargetTable`).

## 2. With the define

`-DTM2_PORT_ROUTE_NODES[=N]` gives room for N points (141..1024). The bare define means 512.
- **The points.** `aiRouteNodes` moves to `.port_bss` with N records. It's `aiRouteNodes` in the link's symbols, so the
  port reads its address there. The tsv group is `routenodes+` and the move is linear: every reader and writer of the
  retail block uses the new one. The game's PTS loads still copy 0xD20 bytes, and the port loads a bigger file itself.
- **The way, past 140 points.** While `aiRouteNodeCount > 140` (`TM2_ROUTE_HOOKED()`), the three tables give way to
  two port functions in `.port_text`:
  - `int portRouteNext(int from_node, int to_node, int *follow)` returns the next node on the way, or -1 for no way
    (or when the two nodes are the same). `*follow` is that node's section.
    - When `portRouteTableNodes == aiRouteNodeCount`, it reads the port's table:
      `portRouteNextSlot[from * N + to]` is the slot (0..5) in from's `next[]`, and 0xFF means none.
    - Otherwise it walks the links breadth first, lower slot first.
  - `int portRouteLink(int from_section, int to_section)` returns the link target node, or 0 for none. It reads
    `portRouteLinkTargets[from * 35 + to]` (s16), which the port fills. Table 2's job, with 16-bit nodes.
- **Where the hooks are called:**
  - `aiFollowRouteTarget`: the link target comes from `portRouteLink` (car's node's section, target's section).
    Without a confirmed link, the next node is `portRouteNext` from the car's node to the target's: an AI target's
    own node, or a human's nearest node of its section (`carNearestRoutePoint`, since `route_node` is set only at
    the start). `follow` is that node's section. The rest of the function is retail's: the chase within the
    target's section, the boss level's warps and the drop sections.
  - `aiMovementUpdate` and `aiTryRouteToTarget` take the link target from `portRouteLink` (`TM2_ROUTE_LINK`).
- **Balance (request 101, bit 29).** Its graph walk covers all N points, with 16-bit indices. While the hooks answer,
  `portBalanceRouteNext` leaves the way to `portRouteNext`.
- **140 points or fewer.** Every table, pick and `rand()` is retail's.
- **Rollback.** The points and the three port tables are port `.bss`, so they're in the rollback snapshot and the
  hash. `portRouteNextSlot` is N × N bytes (256 KB at 512).

Without the define, the points and the code stay retail's.

## 3. Checks

- Retail builds are unchanged, and so is a port build without the define.
- `check_custom.py` check 40 runs in its MIPS interpreter:
  - The points and the port's tables are in port memory with room for N, and no relocation reaches the retail block.
  - On a made-up graph of N points, `portRouteNext` reads the port's table (0xFF and a slot past the count give -1).
    Without the table, its walk agrees with a model on 157 pairs, including unreachable ones.
  - `portRouteLink` reads the port's table, and gives 0 past the sections or the count.
  - Past 140 points, `aiFollowRouteTarget` asks both hooks and heads for `portRouteNext`'s node. At 140 it asks
    neither.
  - `aiMovementUpdate` and `aiTryRouteToTarget` call `portRouteLink`.
- Not tested in game.
