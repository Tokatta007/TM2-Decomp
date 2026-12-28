/* Distances for big mod arenas (PC port requests 143 and 149, docs/BIG_ARENA.md). Port variant only.
 *
 * Retail squares a position difference in 32 bits and takes SquareRoot0 (sub_8013FC44) of the sum, so two things
 * more than 46,340 apart wrap and read as near. VectorNormal (sub_8013FE04) loads each component into a 16-bit GTE
 * register and squares in 32 bits, so a vector with a component past 32,767 (or a sum of squares past 2^31) gives a
 * wrong direction.
 *
 * With TM2_PORT_BIG_ARENA:
 *   - TM2_DIST2 / TM2_DIST3 square in 64 bits. A sum below 2^31 goes to SquareRoot0 as in retail (the same answer,
 *     so the game's arenas are unchanged); a larger sum takes an exact integer root (floor), integer math only.
 *   - TM2_VEC_NORMAL passes a vector that fits (every component within +-32,767, sum of squares below 2^31) to
 *     VectorNormal unchanged; a larger one is halved (each component >> 1) until it fits, then normalised.
 * Both only while the port's word portBigArena is non-zero (request 149): with it 0, each function computes retail's
 * own 32-bit expression, wraps included, so the game's arenas play as retail whatever their distances.
 * Without the define, the macros are retail's expressions. */
#ifndef TM2_SEMANTIC_BIG_ARENA_H
#define TM2_SEMANTIC_BIG_ARENA_H

#ifdef TM2_PORT_BIG_ARENA
#ifndef TM2_PORT_VARIANT
#error "TM2_PORT_BIG_ARENA needs TM2_PORT_VARIANT"
#endif
int portDist2(int dx, int dy);
int portDist3(int dx, int dy, int dz);
void portVecNormal(int *in, int *out);
int portSumBelow3(int dx, int dy, int dz, int r2);   /* dx^2 + dy^2 + dz^2 < r2 (r2 >= 0), in 64 bits */
extern int portBigArena;                             /* request 149: 0 = retail's math, 1 = the 64-bit paths */
#define TM2_DIST2(a, b) portDist2((a), (b))
#define TM2_DIST3(a, b, c) portDist3((a), (b), (c))
#define TM2_VEC_NORMAL(in, out) portVecNormal((int *)(in), (int *)(out))
#else
#define TM2_DIST2(a, b) sub_8013FC44((a) * (a) + (b) * (b))
#define TM2_DIST3(a, b, c) sub_8013FC44((a) * (a) + (b) * (b) + (c) * (c))
#define TM2_VEC_NORMAL(in, out) VectorNormal((in), (out))
#endif

#endif /* TM2_SEMANTIC_BIG_ARENA_H */
