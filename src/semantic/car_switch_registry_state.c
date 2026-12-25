void *carDamageStageObjects[16] __attribute__((section(".tm2_8018F4E4")))={0};
void *carTireSwitchObjects[48] __attribute__((section(".tm2_8018F524")))={0};
#include "semantic/pickups.h"   /* request 144 */
#if TM2_MAX_PICKUPS > TM2_RETAIL_PICKUPS
extern void *pickupObjects[TM2_MAX_PICKUPS];   /* port_variant_arrays.c (.port_bss) */
#else
void *pickupObjects[50] __attribute__((section(".tm2_8018F6BC")))={0};
#endif
