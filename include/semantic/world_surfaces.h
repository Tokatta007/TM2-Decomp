/* Ground surfaces and each section's range of them, for the PC port (request 140, docs/MOD_SURFACES.md).
 *
 * Retail keeps the ground surfaces in worldSurfaces (801B0418, 225 records of 28 bytes, TERRAIN\<track>.RMP is
 * copied there: 6300 bytes) and each section's surfaces as a byte range, first..last, in two 35-byte tables inside
 * the GRP image (worldSectionFirstSurface 801AAF92, worldSectionLastSurface 801AAFB5). carWheelProbe, the ground
 * height search and the section height writers walk first..last; the moving surfaces (track vehicles) are the last
 * of terrainSurfaceCount.
 *
 * -DTM2_PORT_SURFACES=N (the port's --port-define; needs the port variant): room for N surfaces (226..4096; the
 * bare define means 512). worldSurfaces moves to .port_bss with N records (config/US/port_variant_arrays.tsv group
 * surfaces+, linear: every reader and writer of the retail table uses the new one), and the section ranges become
 * 16 bits: portSectionFirstSurface / portSectionLastSurface (35 halfwords each, .port_bss). Every GRP load fills
 * them from the GRP's bytes (portSectionRangesFromGrp), so the game's arenas are unchanged; the port fills them for
 * a mod arena. Both are port .bss, so they are in the rollback snapshot and the hash. The RMP loads still copy 6300
 * bytes (the game's arenas) into the new table, then clear records 225.. (portSurfacesClearTail), so no earlier
 * arena's records are left: every machine's table is the same after the same load.
 * Without the define the table and the byte ranges stay retail's.
 *
 *   TM2_MAX_SURFACES        records in worldSurfaces: retail 225, N
 *   TM2_SECTION_FIRST(i)    section i's first surface (retail: the GRP byte; with the define: the halfword)
 *   TM2_SECTION_LAST(i)     section i's last surface
 *   TM2_SECTION_SET(i, first, last)  write both (eiffelTowerSetFallenSurfaces, LA's added ground) */
#ifndef TM2_SEMANTIC_WORLD_SURFACES_H
#define TM2_SEMANTIC_WORLD_SURFACES_H

#define TM2_RETAIL_SURFACES 225
#define TM2_WORLD_SECTIONS 35               /* the GRP's section tables: 35 entries */

#ifdef TM2_PORT_SURFACES
#ifndef TM2_PORT_VARIANT
#error "TM2_PORT_SURFACES needs the port variant (build_source_only.py --port-variant)"
#endif
#if TM2_PORT_SURFACES == 1
#define TM2_PORT_SURFACE_LIMIT 512          /* the bare define */
#elif TM2_PORT_SURFACES < 226 || TM2_PORT_SURFACES > 4096
#error "TM2_PORT_SURFACES must be 226..4096"
#else
#define TM2_PORT_SURFACE_LIMIT TM2_PORT_SURFACES
#endif
#ifndef TM2_MAX_SURFACES
#define TM2_MAX_SURFACES TM2_PORT_SURFACE_LIMIT
#endif
#endif

#ifndef TM2_MAX_SURFACES
#define TM2_MAX_SURFACES TM2_RETAIL_SURFACES
#endif
#if TM2_MAX_SURFACES < TM2_RETAIL_SURFACES
#error "the surface table below retail's"
#endif

#if TM2_MAX_SURFACES > TM2_RETAIL_SURFACES
extern unsigned short portSectionFirstSurface[TM2_WORLD_SECTIONS];  /* port_variant_arrays.c (.port_bss) */
extern unsigned short portSectionLastSurface[TM2_WORLD_SECTIONS];
extern void portSectionRangesFromGrp(void);
extern void portSurfacesClearTail(void);
#define TM2_SECTION_FIRST(i) (portSectionFirstSurface[i])
#define TM2_SECTION_LAST(i) (portSectionLastSurface[i])
#define TM2_SECTION_SET(i, first, last) (portSectionFirstSurface[i] = (first), portSectionLastSurface[i] = (last))
#else
#define TM2_SECTION_FIRST(i) (worldSectionFirstSurface[i])
#define TM2_SECTION_LAST(i) (worldSectionLastSurface[i])
#define TM2_SECTION_SET(i, first, last) (worldSectionFirstSurface[i] = (first), worldSectionLastSurface[i] = (last))
#endif

#endif
