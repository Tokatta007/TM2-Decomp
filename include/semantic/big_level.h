/* Request 145 (docs/BIG_LEVEL.md): a load area for level DMD files too big for retail's low area.
 *
 * Retail loads the level DMD at 0x80019C40 and never relocates it: the file's pointers are built for that address,
 * and it must end below the EXE (0x800CDC54, TM2_PORT_LOW_AREA_END), which leaves 737,300 bytes. With
 * -DTM2_PORT_BIG_LEVEL (port variant only) the port may set portLevelOptions bit 0 (TM2_PORT_LEVEL_OPT_AREA) before a
 * load; sessionLoadArenaAndCars then loads the level DMD into portLevelDmdArea, relocates it there once
 * (portLevelRelocate), and every reader of the level file follows portLevelDmdBase. The TMS files stay at 0x80019C40.
 * With the bit clear (and without the define) the load is retail's.
 *
 *   TM2_PORT_LEVEL_DMD_AREA_BYTES  the area: 2 MiB and one CD sector (fileioReadFile reads whole 2,048-byte
 *                                  sectors), 0 without the define (no area, no code: retail)
 *   TM2_RETAIL_LEVEL_DMD           where retail loads the level file, and what its pointers are built for
 */
#ifndef TM2_SEMANTIC_BIG_LEVEL_H
#define TM2_SEMANTIC_BIG_LEVEL_H

#define TM2_RETAIL_LEVEL_DMD 0x80019C40u

#ifdef TM2_PORT_BIG_LEVEL
#ifndef TM2_PORT_VARIANT
#error "TM2_PORT_BIG_LEVEL needs the port variant (build_source_only.py --port-variant)"
#endif
#ifndef TM2_PORT_LEVEL_DMD_AREA_BYTES
#define TM2_PORT_LEVEL_DMD_AREA_BYTES (0x200000 + 0x800)
#endif
#endif

#ifndef TM2_PORT_LEVEL_DMD_AREA_BYTES
#define TM2_PORT_LEVEL_DMD_AREA_BYTES 0
#endif

#if TM2_PORT_LEVEL_DMD_AREA_BYTES > 0
#if TM2_PORT_LEVEL_DMD_AREA_BYTES % 2048 != 0
#error "TM2_PORT_LEVEL_DMD_AREA_BYTES must be whole CD sectors"
#endif
#define TM2_BIG_LEVEL 1

/* portLevelOptions bits (0 = retail) */
#define TM2_PORT_LEVEL_OPT_AREA 1   /* the next load puts the level DMD in portLevelDmdArea */

extern unsigned int portLevelOptions;   /* set by the port before a load */
extern unsigned int portLevelDmdBase;   /* where the last load put the level file (0x80019C40 or the area; 0 = none yet) */
extern unsigned int portLevelDmdSize;   /* its size in bytes (0: no file, or refused: too big for the area) */
extern unsigned int portLevelRelocMarks[];   /* a bit per word of the area: relocated (or a node walked) */
extern int portLevelDmdArea[];          /* TM2_PORT_LEVEL_DMD_AREA_BYTES */

/* the level file's address for its readers (before any load: retail's). A call, not the word: game units compiled
   with $gp externs cannot reach .port_bss words by name */
unsigned int portLevelBase(void);
#define TM2_LEVEL_BASE() portLevelBase()

int portLevelLoad(char *name);          /* sessionLoadArenaAndCars: loads the level DMD; the bytes it took at 0x80019C40 */
int portLevelRelocate(void);            /* the file at portLevelDmdBase, built for 0x80019C40: pointer words moved */
#endif

#endif
