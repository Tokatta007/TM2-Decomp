/* The breakables' (targets') record count, for the PC port (request 146, docs/MANY_TARGETS.md).
 *
 * Retail keeps 50 breakables (the level's objects 500..510 and 519..520):
 *   targetPool (801909D0, 20 bytes each: +0 type, +2 instance, +4 counter (< 0 free), +6 flag, +8 x/y/z), filled by
 *     targetRegister at the first free slot (targetPoolFindFree), cleared by targetPoolReset, and walked by
 *     targetDamage, area damage, the basic weapons, projectileHitTest (hit id slot + 500), Mr. Slam's swing and the
 *     tornado;
 *   objRegTargetObjects (8018F784, 4 bytes each), the targets' level objects by instance: objRegistryAdd appends up
 *     to 50 (regObjectListCount) and writes each object's +4 instance; objRegistrySetStep and targetGetLevelObject
 *     read it; objRegistriesReset clears it.
 *
 * -DTM2_PORT_MANY_TARGETS[=N] (the port's --port-define; needs the port variant): room for N breakables (51..1024;
 * the bare define means 256). Both tables move to .port_bss with N entries (config/US/port_variant_arrays.tsv group
 * targets+, linear: every reader and writer of the retail tables uses the new ones), and every bound of 50 that
 * walks them is N. A level with 50 breakables or fewer fills the same slots in the same order, and the records past
 * them stay free (counter -1), so it behaves as in retail. Both tables are port .bss: in the rollback snapshot and
 * the hash. Without the define the tables and the bounds stay retail's.
 *
 *   TM2_MAX_TARGETS    records in both tables: retail 50, N */
#ifndef TM2_SEMANTIC_TARGETS_H
#define TM2_SEMANTIC_TARGETS_H

#define TM2_RETAIL_TARGETS 50

#ifdef TM2_PORT_MANY_TARGETS
#ifndef TM2_PORT_VARIANT
#error "TM2_PORT_MANY_TARGETS needs the port variant (build_source_only.py --port-variant)"
#endif
#if TM2_PORT_MANY_TARGETS == 1
#define TM2_PORT_TARGET_LIMIT 256           /* the bare define */
#elif TM2_PORT_MANY_TARGETS < 51 || TM2_PORT_MANY_TARGETS > 1024
#error "TM2_PORT_MANY_TARGETS must be 51..1024"
#else
#define TM2_PORT_TARGET_LIMIT TM2_PORT_MANY_TARGETS
#endif
#ifndef TM2_MAX_TARGETS
#define TM2_MAX_TARGETS TM2_PORT_TARGET_LIMIT
#endif
#endif

#ifndef TM2_MAX_TARGETS
#define TM2_MAX_TARGETS TM2_RETAIL_TARGETS
#endif
#if TM2_MAX_TARGETS < TM2_RETAIL_TARGETS
#error "the target tables below retail's"
#endif

#endif
