/* The map pickups' slot count, for the PC port (request 144, docs/MANY_PICKUPS.md).
 *
 * Retail keeps 50 map pickups: pickupSlots (80183F7C, 16 bytes each: +0 id, +2 active, +4 x/y/z, ...) and
 * pickupObjects (8018F6BC, each slot's model or sprite node). pickupRegister takes index < 51 (one past the table:
 * slot 50 would land on pickupAmmoTable), pickupRegisterObject / pickupSetVisible index < 50, pickupSlotsReset and
 * objRegistriesReset walk 50.
 *
 * -DTM2_PORT_MANY_PICKUPS[=N] (the port's --port-define; needs the port variant): room for N pickups (51..1024; the
 * bare define means 128). Both tables move to .port_bss with N entries (config/US/port_variant_arrays.tsv group
 * pickups+, linear: every reader and writer of the retail tables uses the new ones), and every bound is N
 * (pickupRegister's too: index < N). Slots past an arena's own count stay zero, so an arena with 50 pickups or fewer
 * behaves as in retail. Both tables are port .bss: in the rollback snapshot and the hash.
 * Without the define the tables and the bounds stay retail's.
 *
 *   TM2_MAX_PICKUPS              slots in both tables: retail 50, N
 *   TM2_PICKUP_REGISTER_LIMIT    pickupRegister's bound: retail 51, N */
#ifndef TM2_SEMANTIC_PICKUPS_H
#define TM2_SEMANTIC_PICKUPS_H

#define TM2_RETAIL_PICKUPS 50

#ifdef TM2_PORT_MANY_PICKUPS
#ifndef TM2_PORT_VARIANT
#error "TM2_PORT_MANY_PICKUPS needs the port variant (build_source_only.py --port-variant)"
#endif
#if TM2_PORT_MANY_PICKUPS == 1
#define TM2_PORT_PICKUP_LIMIT 128           /* the bare define */
#elif TM2_PORT_MANY_PICKUPS < 51 || TM2_PORT_MANY_PICKUPS > 1024
#error "TM2_PORT_MANY_PICKUPS must be 51..1024"
#else
#define TM2_PORT_PICKUP_LIMIT TM2_PORT_MANY_PICKUPS
#endif
#ifndef TM2_MAX_PICKUPS
#define TM2_MAX_PICKUPS TM2_PORT_PICKUP_LIMIT
#endif
#endif

#ifndef TM2_MAX_PICKUPS
#define TM2_MAX_PICKUPS TM2_RETAIL_PICKUPS
#endif
#if TM2_MAX_PICKUPS < TM2_RETAIL_PICKUPS
#error "the pickup tables below retail's"
#endif

#if TM2_MAX_PICKUPS > TM2_RETAIL_PICKUPS
#define TM2_PICKUP_REGISTER_LIMIT TM2_MAX_PICKUPS
#else
#define TM2_PICKUP_REGISTER_LIMIT (TM2_RETAIL_PICKUPS + 1)   /* retail's index < 51 */
#endif

#endif
