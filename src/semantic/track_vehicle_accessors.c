typedef signed int s32;
typedef unsigned int u32;
#include "semantic/movers.h"   /* request 141: TM2_MOVERS_ACTIVE, TM2_MOVER */

unsigned char *trackVehicleRecords __attribute__((section(".tm2_80180F84"))) = 0;

/* @80117B20: position vector associated with a motion record. */
s32 *__attribute__((section(".text_80117B20"))) worldTrackVehiclePos(s32 index)
{
#ifdef TM2_PORT_MOVERS
    if (TM2_MOVERS_ACTIVE())
        return TM2_MOVER(index)->pos;   /* request 141: mover `index`'s centre (the roof the wheels are on) */
#endif
    return (s32 *)(*(u32 *)(trackVehicleRecords+index*56+52)+168u);
}

/* @80118F18: heading associated with a motion record. */
s32 __attribute__((section(".text_80118F18"))) trackVehicleGetTurn(s32 index)
{
#ifdef TM2_PORT_MOVERS
    if (TM2_MOVERS_ACTIVE())
        return TM2_MOVER(index)->turn;   /* request 141: mover `index`'s heading change this step */
#endif
    return *(s32 *)(trackVehicleRecords+index*56+8);
}
