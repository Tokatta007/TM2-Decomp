typedef signed int s32;
typedef unsigned int u32;

#include "semantic/targets.h"   /* request 146: TM2_MAX_TARGETS */
#if TM2_MAX_TARGETS > TM2_RETAIL_TARGETS
extern u32 objRegTargetObjects[TM2_MAX_TARGETS];   /* port_variant_arrays.c (.port_bss) */
#else
u32 objRegTargetObjects[50] __attribute__((section(".tm2_8018F784"))) = {0};
#endif

/* @80124EDC: retrieve an object record by its signed table index. */
void *__attribute__((section(".text_80124EDC"))) targetGetLevelObject(s32 index)
{
    return (void *)objRegTargetObjects[index];
}
