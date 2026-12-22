/* @801B0418, 225 records of 28 bytes. Both typed views share the same
 * 6300-byte C object; zero initialization is supplied by the retail CRT. */
#include "semantic/world_surfaces.h"
#if TM2_MAX_SURFACES > TM2_RETAIL_SURFACES
/* request 140 (TM2_PORT_SURFACES): worldSurfaces is port_variant_arrays.c's (.port_bss, TM2_MAX_SURFACES records);
   the retail storage stays where it was, unused */
typedef int terrain_records_moved;
#else
union TM2TerrainStorage { unsigned int words[1575]; unsigned short halves[3150]; };
typedef char terrain_storage_size[(sizeof(union TM2TerrainStorage) == 6300) ? 1 : -1];
union TM2TerrainStorage worldSurfaces __attribute__((section(".tm2_801B0418"))) = {{0}};
#endif
