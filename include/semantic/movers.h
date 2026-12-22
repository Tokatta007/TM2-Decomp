/* Path movers for mod arenas (PC port request 141, docs/MOVERS.md): things the port moves along a path every step
 * (a train, a roller coaster, a platform), which cars ride (as Hong Kong's two trains) and are hit by (as by a
 * train). Port variant only.
 *
 * The port fills portMovers[0..portMoverCount-1] every step before the world and the cars update, and writes
 * mover i's roof as surface terrainSurfaceCount - (i + 1) (as trackVehicleSurfaceSet does for a train). With
 * TM2_PORT_MOVERS, while portMoverCount > 0 and the level is not Hong Kong's (gameGetLevel() != 8):
 *   - worldMovingSurfaceCount answers portMoverCount (at most TM2_MOVERS_MAX) for every section, so carWheelProbe
 *     tests the last portMoverCount surfaces under every wheel, human or computer car;
 *   - trackVehicleGetMove / trackVehicleGetTurn / worldTrackVehiclePos answer mover i's move, turn and pos, so a
 *     car on its roof moves and turns with it (carWheelsUpdate);
 *   - a human riding a mover regenerates weapons and health as on a train (car_tick.c) only when its regen is 1;
 *   - a contact with the object portMovers[i].obj is handled as a train's (carContactResolve), with the mover's
 *     pos, heading and damage, for computer cars as well as humans, and no targetDamage.
 * Hong Kong (level 8), retail and the game's arenas (portMoverCount 0) are unchanged. The table is .port_bss, so
 * it is in the rollback snapshot and hash. */
#ifndef TM2_SEMANTIC_MOVERS_H
#define TM2_SEMANTIC_MOVERS_H

#define TM2_MOVERS_MAX 16

struct TM2Object;

struct TM2PortMover {
    int pos[3];              /* +0x00 the mover's centre (worldTrackVehiclePos; a rider is nudged towards it) */
    int heading;             /* +0x0C 4096 a turn (the hit's side test, as a train's rot[2]) */
    int move[3];             /* +0x10 this step's movement (trackVehicleGetMove; a train's record +40) */
    int turn;                /* +0x1C this step's heading change (trackVehicleGetTurn; a train's record +8) */
    struct TM2Object *obj;   /* +0x20 the scene object a car's contact reports (contact->obj); 0 = none */
    unsigned char damage;    /* +0x24 0..255, the head-on hit's damage (a train's 3); side (damage + 2) / 3,
                                glancing scaled as a train's; 0 = pushes, no damage */
    unsigned char on;        /* +0x25 1 = hits as a mover; 0 = its object is a plain object (riding is the roof's) */
    unsigned char regen;     /* +0x26 1 = a human riding it regenerates as on a Hong Kong train; 0 = no */
    unsigned char pad;       /* +0x27 */
};                           /* 40 bytes */

extern struct TM2PortMover portMovers[TM2_MOVERS_MAX];
extern int portMoverCount;

#ifdef TM2_PORT_VARIANT
#pragma tm2_absolute portMovers
#pragma tm2_absolute portMoverCount
#endif

#ifdef TM2_PORT_MOVERS
#ifndef TM2_PORT_VARIANT
#error "TM2_PORT_MOVERS needs TM2_PORT_VARIANT (the mover table is port storage)"
#endif
extern int gameGetLevel(void);
/* the movers are live: some, and not Hong Kong (its trains keep the retail path) */
#define TM2_MOVERS_ACTIVE() (portMoverCount > 0 && gameGetLevel() != 8)
#define TM2_MOVER(i) (&portMovers[(unsigned int)(i) % TM2_MOVERS_MAX])
struct TM2PortMover *portMoverFind(struct TM2Object *obj);   /* port_variant_arrays.c */
#endif

#endif /* TM2_SEMANTIC_MOVERS_H */
