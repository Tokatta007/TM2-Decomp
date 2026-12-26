/* The computer cars' route points, for the PC port (request 147, docs/ROUTE_NODES.md).
 *
 * Retail keeps at most 140 route points: aiRouteNodes (801B1DE8, 24 bytes each: +0 x, +4 y, +8 z, +10 next[] (s16),
 * +22 count, +23 route section), filled by a PTS file's 0xD20 bytes (aiRouteLoadTrack, ai_route_loaders.c), with
 * aiRouteNodeCount points. The way between the 35 sections comes from aiRouteTransitionTables[3][35][35] (801A9B9C:
 * [0] the node to head for, [1] the section to follow, [2] the link target), read by section; the nodes there are
 * s8, so no table names a node past 127.
 *
 * -DTM2_PORT_ROUTE_NODES[=N] (the port's --port-define; needs the port variant): room for N points (141..1024; the bare
 * define means 512). aiRouteNodes moves to .port_bss with N records (config/US/port_variant_arrays.tsv group
 * routenodes+, linear: every reader and writer of the retail block uses the new one); the game's PTS loads still copy
 * 0xD20 bytes. While aiRouteNodeCount > 140 (TM2_ROUTE_HOOKED) the way comes from the port's hooks instead of the
 * three tables:
 *   portRouteNext(from_node, to_node, &follow)  the next node on the way from from_node to to_node (-1: none, or
 *                                               from_node is to_node); follow = that node's section. By the port's
 *                                               table portRouteNextSlot[from * N + to] (the link slot 0..5 of
 *                                               from_node, 0xFF none) when portRouteTableNodes == aiRouteNodeCount,
 *                                               else a breadth-first walk of the links (the lower slot first).
 *   portRouteLink(from_section, to_section)     the link target node (0: none): portRouteLinkTargets[from][to]
 *                                               (35 x 35, s16), which the port fills.
 * At 140 points or fewer every table, pick and rand() is retail's. Without the define nothing changes.
 *
 *   TM2_MAX_ROUTE_NODES    records in aiRouteNodes: retail 140, N */
#ifndef TM2_SEMANTIC_ROUTE_NODES_H
#define TM2_SEMANTIC_ROUTE_NODES_H

#define TM2_RETAIL_ROUTE_NODES 140
#define TM2_ROUTE_SECTIONS 35           /* the transition tables' sections */

#ifdef TM2_PORT_ROUTE_NODES
#ifndef TM2_PORT_VARIANT
#error "TM2_PORT_ROUTE_NODES needs the port variant (build_source_only.py --port-variant)"
#endif
#if TM2_PORT_ROUTE_NODES == 1
#define TM2_PORT_ROUTE_LIMIT 512            /* the bare define */
#elif TM2_PORT_ROUTE_NODES < 141 || TM2_PORT_ROUTE_NODES > 1024
#error "TM2_PORT_ROUTE_NODES must be 141..1024"
#else
#define TM2_PORT_ROUTE_LIMIT TM2_PORT_ROUTE_NODES
#endif
#ifndef TM2_MAX_ROUTE_NODES
#define TM2_MAX_ROUTE_NODES TM2_PORT_ROUTE_LIMIT
#endif
#endif

#ifndef TM2_MAX_ROUTE_NODES
#define TM2_MAX_ROUTE_NODES TM2_RETAIL_ROUTE_NODES
#endif
#if TM2_MAX_ROUTE_NODES < TM2_RETAIL_ROUTE_NODES
#error "the route points below retail's"
#endif

#if TM2_MAX_ROUTE_NODES > TM2_RETAIL_ROUTE_NODES
#define TM2_ROUTE_NODES_RAISED 1
extern int aiRouteNodeCount;
extern unsigned char portRouteNextSlot[];        /* [TM2_MAX_ROUTE_NODES * TM2_MAX_ROUTE_NODES], the port's */
extern int portRouteTableNodes;                  /* the node count the port built portRouteNextSlot for */
extern short portRouteLinkTargets[];             /* [35 * 35], the port's */
int portRouteNext(int from_node, int to_node, int *follow);
int portRouteLink(int from_section, int to_section);
#define TM2_ROUTE_HOOKED() (aiRouteNodeCount > TM2_RETAIL_ROUTE_NODES)
/* the link target (retail: table 2 by the two sections) */
#define TM2_ROUTE_LINK(retail, from_section, to_section) \
    (TM2_ROUTE_HOOKED() ? portRouteLink((from_section), (to_section)) : (retail))
#else
#define TM2_ROUTE_HOOKED() 0
#define TM2_ROUTE_LINK(retail, from_section, to_section) (retail)
#endif

#endif
