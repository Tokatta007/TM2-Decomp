"""Static checks of the Vanilla Plus balance gates (PC port requests 40 and 41 and round 3, docs/BALANCE.md; replaces
request 39's tools/check_ram.py).

    py -3.14 tools/check_balance.py work/pv/P4 [--expect-functions] [--negative-control]

On a port variant link built with `--port-define TM2_PORT_BALANCE` (build_source_only.py or build.py output
directory):

1. The port functions (PORT_FUNCS, the public portBalance* helpers; their static helpers bal* too) are in .port_text
   (functions.tsv kind port), reach no rand() (call graph of R_MIPS_26 relocations), are called only by their gate
   functions (CALLERS) and are never pointed to. Two exceptions, by design: portBalanceCrushTop (bit 3's +5 on top)
   applies its damage through retail's carApplyDamage, which reaches rand() (the spin roll for amounts >= 8, a kill's
   carSpinOut); the check takes that edge out, proves the rest reaches no rand(), and checks the amount passed is the
   constant 5 (no spin roll). portBalanceTornadoThrow (bit 12) throws through retail's carSpinOutById (its spin-out
   and car shake draw rand(), the calls retail's dead freeze_timer == 1 throw would draw); that edge is taken out
   likewise and the function must call carSpinOutById exactly once. portBalanceTaserRetry (bit 16) connects a late
   taser shot with the connect's lift, retail's carSpinOut (kind 6): that edge out, called once, and no
   carApplyDamage (round 3: the late connect's one hit is weaponArcsDraw's own last-tick hit). So with the word zero
   the rand() stream is retail's, and with bits set no rand() call site is added (only retail's own calls run or
   are skipped, BALANCE.md 5).
2. The gates (flow graph from the instructions, delay slots, jump tables from jumptables.tsv), one per rule:
   - G0 roundStart: the portBalanceLatch call dominates every srand / rand call.
   - G1 weaponLaunchProjectile (bit 0): portBalanceMissile called twice (homing, fire missile).
   - G2 weaponFireEnergyAttack (bits 1, 2, 6): portBalanceShieldRefused's refused edge reaches neither the shield
     pool scan nor anything after the cost (its other edge reaches the scan); portBalanceMineRefused dominates the
     weaponDropItem call, which its refused edge cannot reach and its other edge can.
   - G3 weaponFireSelected (bit 6): portBalanceBombRefused's refused edge cannot reach the weaponDropItem call (the
     placement), its other edge can.
   - G4 weaponDropWrite (bit 2): no direct weaponDropSlotFind call; portBalanceMineSlot dominates the mine object
     search (weaponMineObjectFind), portBalanceBombSlot the bomb object search (weaponBombObjectFind).
   - G5 weaponDropsUpdate (bit 2): portBalanceMineKeep called once; weaponDropCheckHit (the hit test) reachable
     from both of its edges.
   - G6 carCarCollision (bits 4, 5, 11): portBalanceNoMount dominates the carCrashStart call, which its refused edge
     cannot reach and its other edge can.
   - G7 carContactRespond (bits 3-7): portBalanceRam called once, its result carApplyDamage's amount ($a1) at the
     next call, on a path exclusive of the function's other carApplyDamage (the wall branch); in the source in the
     `else` of `if (c->hit.f01)` with the raw repeat guard after it and no store to c->hit.damage.
   - G8 carCrashStart (bit 3): the mount's damage is retail's again (carCrushDamageAmount feeds each carApplyDamage;
     request 39's portRamCrush is gone); portBalanceCrushStart dominates both carApplyDamage calls.
   - G9 carCrushContactUpdate (bit 3): portBalanceCrushTop is reached only through the on-top branch (every path to it
     passes that branch's rand() call); portBalanceCrushEnd called once.
   - G10 weaponTick (bits 3, 5, 6, 8, 21, 22): portBalancePeriod called once and dominates weaponFireSelected;
     request 45 (bit 8 split per car): its source tests Outlaw 2's type with TM2_BAL_OUTLAW2_RECHARGE (bit 8), Mr.
     Grimm's with TM2_BAL_GRIMM_RECHARGE (bit 21), Thumper's with TM2_BAL_THUMPER_RECHARGE (bit 22), each bit in
     its own case only; port_balance.h: TM2_BAL_ALL is the OR of every TM2_BAL_* bit (0..24 and, since request 91,
     26 and 27; one bit each, no two equal) but the options the port leaves off (OPT_IN: request 88's bit 25,
     TM2_BAL_LEAP_TOUCH), which are bits of their own.
   - G11 weaponHomingLeapUpdate (or its body weaponHomingLeapUpdateOne with TM2_PORT_CAR_SPECIALS; bits 7, 13, 25):
     portBalanceLeapDamage feeds the hit's carApplyDamage $a1; portBalanceLeapTouch called once; portBalanceLeapLand
     reachable only after that carApplyDamage.
   - G23 carStatsLoad (bit 24, request 77, BALANCE.md 17): portBalanceCarStats called once, before
     carStatsSetTopSpeed (the derived fields); run in check_custom's MIPS interpreter (LinkMips): carStatsLoad of a
     Hammerhead (0x20) with portBalance bit 24 set gives brakes 2, slide speed 60 and braking +0xCC = accel x 2, with
     the bit clear (and portBalanceLive set: the gate reads portBalance) retail's 1, 25; an Outlaw 2 (0x30) with the
     bit keeps her own 3 and 103.
   - G22 pickupRespawnTick (bit 23, request 67, BALANCE.md 16): it calls rand() as often as the base (2: the pick,
     health's half chance) and portBalancePickupSlot once, with the pick's rand() result in $a0, and every
     pickupSetVisible call comes after it; portBalancePickupSlot runs in check_custom's MIPS interpreter (FarMips) on a
     made-up level model and slot table (pickups shown, hidden, inactive / active, under a select's other child, a
     kind-4 pickup, health): with the bit, for r = 0..39 it returns the (r % n)-th of the n slots that are taken and
     can show, -1 when none is, after the select is switched the one behind it too; with the bit clear r % count
     (retail); it writes nothing but its stack. A link of the source before request 67 fails (no function).
   - G12 weaponProjectileUpdate (BALANCE.md 3.11; bit 9 is request 121's gun range since, G28): Sweet Tooth's
     spiral is retail's: no
     portBalance* call in weaponProjectileUpdate (the first cut's portBalanceSpiral and the follow-up's
     portBalanceSpiralGround are gone, and no portBalanceSpiral* function is linked), weaponProjectileSteer and
     hdpQueryPoint called once each; with the define alone weaponProjectileUpdate is not changed at all (check 4).
   - G13 areaDamage (bit 10): as many portBalanceSplash calls as carApplyDamage calls (the compiler merges each loop's
     surface / off-surface pair: 2), and every carApplyDamage in the source (4) takes SPLASH(...); request 133: run
     in LinkMips, portBalanceSplash gives min(damage, 25) for Shadow's detonation and a remote bomb alike with bit
     10 (no + 3 any more), the damage unchanged without it.
   - G14 weaponTornadoUpdate (or its body weaponTornadoUpdateOne with TM2_PORT_CAR_SPECIALS; bit 12):
     portBalanceTornadoThrow called once, reachable only through the end block (every path to it passes the
     block's fxSmokeB24 call); retail's two carSpinOutById calls (the dead freeze_timer == 1 tests) still there.
   Request 41 (BALANCE.md 12):
   - G15 the leap body (round 3 removed request 41's leap hop; bit 14 is request 121's Thumper lock since, G29): no
     portBalanceLeapArmed / portBalanceLeapHold
     call in the leap body, neither function linked, neither named in weapon_leap_homing_update.c.
   - G16 the Twister lock (bit 15): weaponFireSelected: portBalanceLocked guards every dispatch (weaponFireSpecial,
     weaponLaunchProjectile, weaponRicochetSlotFind, weaponLightningScan, weaponDropItem: dominated, none reachable
     from its refused edge, each from the other); weaponFireEnergyAttack: portBalanceEnergyLocked likewise for
     weaponLaunchProjectile, weaponDropItem, weaponShieldSlotFind, carSpinOut, weaponFireFreezeMissile (request 46
     item 3: the gate lets the shield through: its code tests the kind against the immediate 103, its source returns
     0 for TM2_BAL_LOCK_FREE_KIND (103) before portBalanceLocked); weaponTick: portBalanceGunsRefused called once and
     dominates UpdateGuns. Request 91 item 2 (bit 26, BALANCE.md 19, Mr. Slam's lock through the same two gates):
     portBalanceLocked run in check_custom's LinkMips on made-up human and AI records: 1 for a Mr. Slam (0xC0) whose
     slam record is active with bit 26 set, 0 with the record idle, without the record, with only bit 15 set, or
     for another type with the record active; portBalanceGunsRefused's source names neither bit 26 nor balSlamRuns
     (his machine guns stay free).
   - G17 the taser (bit 16): weaponArcsDraw calls portBalanceTaserRetry once (on the no-target branch); the arc's two
     retail carApplyDamage (count 39 and 0) are there and reachable after it.
   - G18 the freeze (bit 17): projectileHitTest calls portBalanceFreeze (the source: all four freeze_timer writes of
     type 14, none left at 300 outside the #else); humanCarTick and aiCarDrive call portBalanceFrozenTick once.
   - G19 the ricochet (bit 18): weaponRicochetUpdate calls portBalanceRicochetOwner in both car loops (the source:
     no owner test left without OWNER_HIT); weaponFireSelected clears the shot's left_owner at the launch. Request
     45: portBalanceRicochetPass called twice (after each hdpCollideObject), every mathReflectHeading (the bounce)
     reachable only through it; the source calls it right after each hit pass's kind filter, before `if (hit.hit)`.
   - G20 the free jump (bit 19): weaponFireEnergyAttack calls portBalanceJumpFree (the 0-energy return, the cost
     test, the subtraction).
   Round 3 (BALANCE.md 13):
   - G21 the machine guns (bit 20): bulletsMove calls portBalanceGunHit once; it dominates exactly one of the
     function's two rand() calls (the damage coin flip; the other, the smoke's, stays before it) and every
     weaponApplyHit; from the call a path reaches weaponApplyHit without that rand() (the bit's path draws none);
     the source routes the flip and both powers through GUN_FLIP / GUN_POWER.
   Request 121 (BALANCE.md 25):
   - G28 the gun range (bit 9): bulletSpawn calls portBalanceGunLife once; run in check_custom's LinkMips: with
     bit 9 a player's life 12 -> 15 and a computer car's 15 -> 19, unchanged with the bit clear (other bits set).
   - G29 the Thumper lock (bit 14): weaponFireSelected: portBalanceFlameLocked's refused edge cannot reach
     weaponFireSpecial, its other edge can; run in LinkMips on made-up human and AI records: 1 for a Thumper (0x70)
     with bit 14 and a flame emitter whose timer runs and whose car object is his; 0 with the timer out, another
     car's flame, the bit clear (every other bit set) or another type.
   Request 124 (BALANCE.md 26, the second word portBalance2 / portBalanceLive2):
   - G30 shots pass pickups (portBalance2 bit 0): portBalancePickupPass called twice by weaponRicochetUpdate (each
     after an hdpCollideObject), once by weaponProjectileUpdate and once by bulletsMove; portBalanceLatch copies the
     word; run in LinkMips: portBalancePickupPass is 1 for 401..480 with the bit only; weaponRicochetUpdate on a
     made-up line (a wall at x >= 1000, a pickup box at 960..999 beside it): with the bit clear the bomb is trapped
     (retail, request 124), with it the bomb bounces once and rolls away; the same for a 441..480 box; a box of
     another kind (a wall) traps it either way.
   Request 125 (BALANCE.md 26.4):
   - G31 the swoop passes pickups (portBalance2 bit 1): aiDarkToothBossUpdate calls hdpQueryPoint once and
     portBalanceSwoopHit once, after it (a player's Dark Tooth's swoop, TM2_PORT_DT_PLAYER, the same in its own
     function); run in LinkMips on a made-up hdpQueryPoint result: the hit word for every kind with the bit clear,
     0 for 401..480 with the bit (the hit word for 400, 481, 500, 667, 3 and -1).
   Request 127 (BALANCE.md 27):
   - G32 the mines' clocks (portBalance2 bits 2, 3): weaponDropsUpdate calls portBalanceMineClock once, before its
     loop; portBalanceMineSlot starts a record's clocks at 0; portBalanceLatch's limit (0 -> 15 s, 20 -> 20 s, past
     3600 -> 3600, in 60ths); run in LinkMips (GsGetWorkBase_0, timerGetFrameTicks 3 and portBalanceCarDown stubbed)
     on two made-up mines: bit 2 removes both at the 300th step (900 ticks) and not before; bit 3 removes the mine of
     an owner destroyed at step 50 at step 349, even with the owner back at step 100, and never the live owner's; a
     second call in the same step counts nothing; neither bit removes nothing; a removed mine's record and object
     are freed (status, kind, held, the object's +8 and the pointer 0); a remote bomb is never touched.
   Request 131 (BALANCE.md 28):
   - G33 computer cars burn in lava (portBalance2 bit 4): carGroundEffects calls portBalanceAiBurns once, and the
     source keeps the hazards switch and the 3 HP in the same test; run in LinkMips: with the bit clear retail's
     (0 for Minion 0xE0, else the +0x3A flag), with it 1 for every type and flag; TM2_BAL2_ALL has the bit.
   Request 132 (BALANCE.md 29):
   - G34 a ricochet with no free slot costs nothing (portBalance2 bit 5): weaponFireSelected calls
     portBalanceRicochetKeep once, after weaponRicochetSlotFind, with its result; the source returns before the
     ammo decrement on it; run in LinkMips: 1 only for slot < 0 with the bit; TM2_BAL2_ALL has the bit.
   Request 135 (BALANCE.md 31):
   - G35 Roadkill's boomerang 12 out, 40 back (bit 28): weaponFireSpecial's case 0x90 throws with
     portBalanceBoomerangOut(10); both turns (weaponProjectileUpdate's with no target, weaponProjectileSteer's with
     one) set the damage from portBalanceBoomerangBack, retail's 10 and `<<= 2` in the #else; run in LinkMips: with bit 28 12 and
     40 for any damage, without it the argument and 4 x it; TM2_BAL_ALL has bit 28.
   Request 139 (BALANCE.md 32):
   - G36 Grasshopper's special air time (bit 7): weaponFireSpecial's case 0x60 calls portBalanceHopFire(car, MODE)
     once, after carSpinOut and weaponHomingLeapInit; carWheelsUpdate calls portBalanceHopLanded once, in the else
     of `if (s->any_touch)` (no wheel in the air); run in LinkMips: the fire marks her slot (TM2_BAL_HOP_AIR) with
     bit 7 only; a marked Grasshopper (in the air or in the grace) takes no ram damage (bit 7), any other car or a
     clear bit takes it; the landing starts the grace (TM2_BAL_HOP_GRACE, 30) unless her leap is active and hers;
     each frame on the ground after takes the step's ticks off it, down to 0.
   Request 142 (BALANCE.md 33, the third word portBalancePC / portBalancePCLive):
   - G37 the PC release's rules: the callers of portBalancePCNum, portBalancePCBlend (mathBlendAngle and
     mathBlendValue, once each), portBalanceRicochetPower, portBalancePCLeapPick (twice: the players' and the
     computer cars' loops), portBalancePCLeapEnds (twice: the end test and its explosion) and portBalancePCAiFire;
     portBalanceLatch copies the word and the shield; the source keeps Warthog's 1200 in portBalancePeriod; run in
     LinkMips: every number with its bit alone, every other bit and none (aiCarStart's delay from the port's word),
     the latch's shield (0 -> 180, past 32767 -> 32767), the blend's k by p, its step (at least 1, a large
     difference, 3 and 5 ticks) and the PS1's blend left for a p with no k, the ricochet's power, Hong Kong's pick
     (3200 / 1064, other levels), the contact byte, and the bullets' life with bit 7, Vanilla Plus bit 9, both.
3. Source: the helpers' block in port_variant_arrays.c has no rand( call (comments stripped); the ten functions that
   size the drop records and mine objects (and the port's PORT_DROPS) use TM2_MAX_DROPS / TM2_MAX_MINE_OBJECTS /
   the live macros, no literal 25 / 23 / 24 left.
4. With --expect-functions: the game functions the port's defines changed (report.json port_changed_sections,
   code) include EXPECTED; with TM2_PORT_BALANCE as the only port define they are exactly EXPECTED.

--negative-control on a build without TM2_PORT_BALANCE runs checks 1-2, which must fail (the check is not blind).
Exit status 0 = pass.
"""
import argparse
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from survey_layout import ROOT  # noqa: E402
from reloc_image import Link  # noqa: E402
from check_hazards import Flow, load_functions, jump_tables, call_graph, reaches  # noqa: E402

DEFINE = 'TM2_PORT_BALANCE'
LEAP = 'weaponHomingLeapUpdate'
LEAP_ONE = 'weaponHomingLeapUpdateOne'      # its body with TM2_PORT_CAR_SPECIALS (.port_text)
TORNADO = 'weaponTornadoUpdate'
TORNADO_ONE = 'weaponTornadoUpdateOne'      # its body with TM2_PORT_CAR_SPECIALS (.port_text)
BODIES = {LEAP: LEAP_ONE, TORNADO: TORNADO_ONE}
CALLERS = {
    'portBalanceLatch': {'roundStart'},
    'portBalanceMissile': {'weaponLaunchProjectile'},
    'portBalanceShieldRefused': {'weaponFireEnergyAttack'},
    'portBalanceMineRefused': {'weaponFireEnergyAttack'},
    'portBalanceBombRefused': {'weaponFireSelected'},
    'portBalanceMineSlot': {'weaponDropWrite'},
    'portBalanceBombSlot': {'weaponDropWrite'},
    'portBalanceMineKeep': {'weaponDropsUpdate'},
    'portBalanceNoMount': {'carCarCollision'},
    'portBalanceRam': {'carContactRespond'},
    'portBalanceCrushStart': {'carCrashStart'},
    'portBalanceCrushTop': {'carCrushContactUpdate'},
    'portBalanceCrushEnd': {'carCrushContactUpdate'},
    'portBalancePeriod': {'weaponTick'},
    'portBalanceLeapDamage': {LEAP},
    'portBalanceLeapTouch': {LEAP},
    'portBalanceLeapLand': {LEAP},
    'portBalanceLeapPush': {LEAP},      # request 103 (bit 31)
    'portBalanceSplash': {'areaDamage'},
    'portBalanceTornadoThrow': {TORNADO},
    # request 41 (bit 14's portBalanceLeapArmed / portBalanceLeapHold removed in round 3: G15)
    'portBalanceLocked': {'weaponFireSelected', 'portBalanceEnergyLocked'},
    'portBalanceEnergyLocked': {'weaponFireEnergyAttack'},      # request 46 item 3: the shield let through
    'portBalanceGunsRefused': {'weaponTick'},
    'portBalanceTaserRetry': {'weaponArcsDraw'},
    'portBalanceFreeze': {'projectileHitTest'},
    'portBalanceFrozenTick': {'humanCarTick', 'aiCarDrive'},
    'portBalanceRicochetOwner': {'weaponRicochetUpdate'},
    'portBalanceRicochetPass': {'weaponRicochetUpdate'},       # request 45
    'portBalanceJumpFree': {'weaponFireEnergyAttack'},
    # round 3
    'portBalanceGunHit': {'bulletsMove'},
    # request 121 (bits 9, 14)
    'portBalanceGunLife': {'bulletSpawn'},
    'portBalanceFlameLocked': {'weaponFireSelected'},
    # request 124 (portBalance2 bit 0)
    'portBalancePickupPass': {'weaponRicochetUpdate', 'weaponProjectileUpdate', 'bulletsMove'},
    # request 125 (portBalance2 bit 1); with TM2_PORT_DT_PLAYER the player's swoop too (check())
    'portBalanceSwoopHit': {'aiDarkToothBossUpdate'},
    # request 127 (portBalance2 bits 2, 3)
    'portBalanceMineClock': {'weaponDropsUpdate'},
    'portBalanceCarDown': {'portBalanceMineClock'},
    # request 131 (portBalance2 bit 4)
    'portBalanceAiBurns': {'carGroundEffects'},
    # request 132 (portBalance2 bit 5)
    'portBalanceRicochetKeep': {'weaponFireSelected'},
    # request 67 (bit 23)
    'portBalancePickupSlot': {'pickupRespawnTick'},
    'portBalancePickupShowable': {'portBalancePickupSlot'},
    'portBalancePickupTaken': {'portBalancePickupSlot'},
    # request 77 (bit 24)
    'portBalanceCarStats': {'carStatsLoad'},
    # request 91 item 3 (bit 27)
    'portBalanceJamStop': {'aiUpdateStop'},
    'portBalanceJamAvoid': {'aiPickLinkNode'},
    'portBalanceJamRound': {'aiShouldChaseDirect'},
    # request 95 (bit 28)
    'portBalanceBoomerangCatch': {'weaponProjectileSteer', 'weaponProjectileUpdate'},
    # request 135 (bit 28)
    'portBalanceBoomerangOut': {'weaponFireSpecial'},
    'portBalanceBoomerangBack': {'weaponProjectileUpdate', 'weaponProjectileSteer'},
    # request 139 (bit 7)
    'portBalanceHopFire': {'weaponFireSpecial'},
    # request 142 (portBalancePC)
    'portBalancePCNum': {'groundFiresUpdate', 'weaponRicochetUpdate', 'weaponFireEnergyAttack', 'weaponHomingLeapInit',
                         LEAP, 'bulletsMove', 'weaponFireSpecial', 'weaponFlameStart', 'weaponInvisibilityUpdate',
                         'weaponFireNapalm', 'aiCarStart', 'carThrottleSteer'},
    'portBalancePCAiFire': {'aiCarSetupProfile', 'portBalancePCNum'},
    'portBalancePCBlend': {'mathBlendValue'},
    'portBalancePCBlendAngle': {'mathBlendAngle'},         # request 148: the short way round
    'portBalancePCBlendK': {'portBalancePCBlend', 'portBalancePCBlendAngle'},
    'portBalancePCStep': {'portBalancePCBlend', 'portBalancePCBlendAngle'},
    'portBalanceRicochetPower': {'weaponRicochetUpdate'},
    'portBalancePCLeapPick': {'weaponHomingLeapInit'},
    'portBalancePCLeapEnds': {LEAP},
    'portBalanceHopLanded': {'carWheelsUpdate'},
    # request 101 (bit 29)
    'portBalanceRouteNearest': {'carNearestRoutePoint'},
    'portBalanceRouteNext': {'aiFollowRouteTarget'},
    'portBalanceRouteBlocked': {'aiShouldChaseDirect'},     # and the port's targeting
    # request 102 item 3 (bit 30)
    'portBalanceBoomReady': {'fxExplosion6', 'fxExplosion12', 'fxExplosion24', 'fxExplosion48', 'fxExplosion96', 'fxExplosion192', 'fxSmokeBurstPink', 'fxSmokeBurstRed'},
    # retail functions the gates route through the helpers now
    'weaponDropSlotFind': {'portBalanceMineSlot', 'portBalanceBombSlot'},
    'carCrushDamageAmount': {'carCrashStart'},
    'carCrashStart': {'carCarCollision'},
}
PORT_FUNCS = {f for f in CALLERS if f.startswith('portBalance')}
STATIC_FUNCS = {'balType', 'balSlot', 'balTornadoRuns', 'balLeaping', 'balMines', 'balMineRecord', 'balCar',
                'balLeapTouchesTarget', 'balMineRemove', 'balMineClocksStart', 'balHopping'}
# a port function's edges to retail functions that reach rand(), allowed by design (doc above)
RAND_VIA = {'portBalanceCrushTop': {'carApplyDamage'}, 'portBalanceTornadoThrow': {'carSpinOutById'},
            'portBalanceTaserRetry': {'carSpinOut'}}
OPT_IN = {'TM2_BAL_LEAP_TOUCH': 1 << 25}     # request 88: bits of their own, not in TM2_BAL_ALL (the port leaves them off)
RETIRED = ('portBalanceLeapArmed', 'portBalanceLeapHold')    # round 3's removed leap hop: must not be linked or called
EXPECTED = {
    'roundStart', 'weaponLaunchProjectile', 'weaponFireEnergyAttack', 'weaponFireSelected', 'weaponDropWrite',
    'weaponDropsUpdate', 'carCarCollision', 'carContactRespond', 'carCrashStart', 'carCrushContactUpdate',
    'weaponTick', LEAP, 'areaDamage', TORNADO,
    # request 41
    'weaponArcsDraw', 'projectileHitTest', 'humanCarTick', 'aiCarDrive', 'weaponRicochetUpdate',
    # round 3
    'bulletsMove',
    # request 67
    'pickupRespawnTick',
    # request 77 (bit 24)
    'carStatsLoad',
    # request 91 item 3
    'aiUpdateStop', 'aiPickLinkNode', 'aiShouldChaseDirect',
    # request 95
    'weaponProjectileSteer', 'weaponProjectileUpdate',
    # request 101
    'carNearestRoutePoint', 'aiFollowRouteTarget',
    # request 121
    'bulletSpawn',
    # request 125
    'aiDarkToothBossUpdate',
    # request 131
    'carGroundEffects',
    # request 135
    'weaponFireSpecial',
    # request 139
    'carWheelsUpdate',
    # request 142
    'groundFiresUpdate', 'weaponHomingLeapInit', 'weaponFlameStart', 'weaponInvisibilityUpdate', 'weaponFireNapalm',
    'aiCarStart', 'carThrottleSteer', 'mathBlendAngle', 'mathBlendValue', 'aiCarSetupProfile', 'weaponsRoundReset',
    # request 102 item 3
    'fxExplosion6', 'fxExplosion12', 'fxExplosion24', 'fxExplosion48', 'fxExplosion96', 'fxExplosion192', 'fxSmokeBurstPink', 'fxSmokeBurstRed',
}
# the units / functions that size the drop records and mine objects (BALANCE.md 3.3)
SIZED = [
    ('weapon_tables.c', 'weaponDropSlotFind'), ('ai_route_helpers.c', 'weaponRemoteBombFind'),
    ('ai_route_loaders.c', 'weaponDropsReset'), ('fx_sprite_spawn.c', 'weaponDropsUpdate'),
    ('round_reset.c', 'weaponObjectsDetach'), ('asset_pools.c', 'weaponAssetBind'),
    ('arena_load_register.c', 'weaponMineObjectFind'), ('weapon_slot_writer.c', 'weaponDropWrite'),
    ('car_damage_human.c', 'weaponDropCheckHit'),
]


def writes(w):
    """The register an instruction writes (None for none / $zero)."""
    op = w >> 26
    if op == 0:
        funct = w & 63
        if funct in (8, 12, 13, 24, 25, 26, 27, 17, 19):    # jr, syscall, break, mult/div, mthi/mtlo
            return None
        r = (w >> 11) & 31
    elif op == 3:
        r = 31
    elif 8 <= op <= 15 or 32 <= op <= 38:
        r = (w >> 16) & 31
    elif op == 18:                                        # cop2 moves (mfc2/cfc2 write rt)
        r = (w >> 16) & 31 if ((w >> 21) & 31) in (0, 2) else None
    else:
        r = None
    return r or None


def is_copy(w, holds):
    """A register copy (addu/or rd, rs, $zero) from a register in `holds`: its destination, else None."""
    r = writes(w)
    if w >> 26 == 0 and (w & 63) in (33, 37) and r and (((w >> 21) & 31) in holds and (w >> 16) & 31 == 0
                                                       or (w >> 16) & 31 in holds and (w >> 21) & 31 == 0):
        return r
    return None


def feeds_a1(flow, producer):
    """The first call after `producer` (a jal) and whether $a1 holds the producer's $v0 at that call (straight-line
    code and unconditional jumps inside the function, register copies followed). Returns (address, callee, ok)."""
    holds = {2}
    a = producer + 8
    steps = 0
    while flow.start <= a < flow.end and steps < 64:
        steps += 1
        w = flow.insn[a]
        op = w >> 26
        uncond = None
        if op == 4 and (w >> 21) & 31 == 0 and (w >> 16) & 31 == 0:          # b
            t = w & 0xFFFF
            uncond = a + 4 + ((t - 0x10000 if t & 0x8000 else t) << 2)
        elif op == 2:                                                          # j inside the function
            uncond = ((a + 4) & 0xF0000000) | ((w & 0x3FFFFFF) << 2)
        if uncond is not None and flow.start <= uncond < flow.end:
            d = flow.insn[a + 4]
            c = is_copy(d, holds)
            if c:
                holds.add(c)
            elif writes(d):
                holds.discard(writes(d))
            a = uncond
            continue
        if op in (1, 4, 5, 6, 7, 20, 21, 22, 23) or op == 2 or (op == 0 and (w & 63) in (8, 9)):
            return None, 'branch at %08X' % a, False
        if a in flow.calls:
            d = flow.insn[a + 4]
            h = set(holds)
            c = is_copy(d, h)
            if c:
                h.add(c)
            elif writes(d):
                h.discard(writes(d))
            return a, flow.calls[a], 5 in h
        c = is_copy(w, holds)
        if c:
            holds.add(c)
        elif writes(w):
            holds.discard(writes(w))
        a += 4
    return None, 'no call', False


def a1_constant(flow, call, value):
    """True when $a1 is set to the constant `value` (addiu / ori $a1, $zero, value) in the call's delay slot or in
    the straight-line code before it with no other write to $a1 in between."""
    wants = {0x24050000 | (value & 0xFFFF), 0x34050000 | (value & 0xFFFF)}
    if flow.insn.get(call + 4) in wants:
        return True
    if writes(flow.insn.get(call + 4, 0)) == 5:
        return False
    a = call - 4
    while a >= flow.start and call - a <= 64:
        w = flow.insn[a]
        if w in wants:
            return True
        if writes(w) == 5 or a in flow.calls or (w >> 26) in (1, 2, 4, 5, 6, 7):
            return False
        a -= 4
    return False


def c_body(path, name):
    """The braces of C function `name` (first definition in `path`)."""
    text = path.read_text(encoding='utf-8')
    k = None
    for m in re.finditer(r'\b%s\s*\(' % re.escape(name), text):
        depth, e = 0, m.end() - 1
        while e < len(text):                       # the matching ')'
            depth += {'(': 1, ')': -1}.get(text[e], 0)
            if depth == 0:
                break
            e += 1
        brace = text.find('{', e)
        between = strip_comments(text[e + 1:brace]) if brace > 0 else ';'
        if between.strip()[:1] != ';' and not re.search(r'[()}=]', between):   # a definition (old-style too)
            k = brace
            break
    if k is None:
        raise KeyError(name)
    depth = 0
    for e in range(k, len(text)):
        if text[e] == '{':
            depth += 1
        elif text[e] == '}':
            depth -= 1
            if depth == 0:
                return text[k:e + 1]
    raise KeyError(name)


def strip_comments(s):
    return re.sub(r'//[^\n]*', ' ', re.sub(r'/\*.*?\*/', ' ', s, flags=re.S))


def check(out, defined=True):
    link = Link(out)
    rows, kinds = load_functions(out)
    tables = jump_tables(out)
    names_at = {r[0]: r[2] for r in rows}
    sizes = {r[2]: (r[0], r[1]) for r in rows}
    calls, callers, pointed = call_graph(link, rows)
    bodies = {f: (one if one in sizes else f) for f, one in BODIES.items()}
    leap = bodies[LEAP]
    callers_want = {f: {bodies.get(w, w) for w in want} for f, want in CALLERS.items()}
    if 'portSpecialBomb' in sizes:     # request 73 stage 2: the remote bomb as a mod car's special asks it too
        callers_want['portBalanceBombRefused'] = callers_want['portBalanceBombRefused'] | {'portSpecialBomb'}
    if 'portCarDtPlayerHead' in sizes:     # request 125: a player's Dark Tooth's swoop (TM2_PORT_DT_PLAYER)
        dt_swoop = 'portCarDtPlayerSwoopStep' if 'portCarDtPlayerSwoopStep' in sizes else 'portCarDtPlayerHead'
        callers_want['portBalanceSwoopHit'] = callers_want['portBalanceSwoopHit'] | {dt_swoop}
    else:
        dt_swoop = None
    results = []

    def flow_of(fn):
        return Flow(link, sizes[fn][0], sizes[fn][1], tables, names_at) if fn in sizes else None

    def report(label, bad):
        print('%s -> %s' % (label, 'ok' if not bad else 'FAIL'))
        for b in bad[:8]:
            print('     ' + b)
        results.append(not bad)

    def gate_calls(flow, gate):
        return sorted(a for a, c in flow.calls.items() if c == gate)

    def sites(flow, names):
        return sorted(a for a, c in flow.calls.items() if c in names)

    def guard(flow, gate, protected, dominate=True, reach_on=True):
        """the gate's single call dominates (optionally) the protected calls; the refused (non-zero) edge reaches
        none of them, the other edge reaches each (optionally)"""
        bad = list(flow.problems)
        g = gate_calls(flow, gate)
        prot = sites(flow, protected)
        if len(g) != 1:
            return bad + ['%d calls of %s (want 1)' % (len(g), gate)]
        if not prot:
            return bad + ['no call of %s' % ' / '.join(sorted(protected))]
        if dominate:
            free = flow.reach(flow.start, set(g))
            bad += ['%s at %08X reachable without %s' % (flow.calls[a], a, gate) for a in prot if a in free]
        edges = flow.off_edge(g[0])
        if edges is None:
            return bad + ['%s at %08X: no branch on its result' % (gate, g[0])]
        off, on = flow.reach(edges[0], set(g)), flow.reach(edges[1], set(g))
        bad += ['%s at %08X reachable from the refused edge' % (flow.calls[a], a) for a in prot if a in off]
        if reach_on:
            bad += ['%s at %08X unreachable from the other edge' % (flow.calls[a], a) for a in prot if a not in on]
        return bad

    # 1. port functions
    missing = sorted(n for n in PORT_FUNCS | STATIC_FUNCS if kinds.get(n) != 'port')
    rand_port = []
    for n in sorted(PORT_FUNCS | STATIC_FUNCS):
        if n not in kinds:
            continue
        cut = {k: set(v) - RAND_VIA.get(k, set()) for k, v in calls.items()}
        if reaches(cut, n):
            rand_port.append(n)
    bad = []
    for fn, want in callers_want.items():
        got = callers.get(fn, set())
        if got != want:
            bad.append('%s called by %s (want %s)' % (fn, ' '.join(sorted(got)) or 'nothing', ' '.join(sorted(want))))
        if fn in pointed:
            bad.append('%s pointed to from %s' % (fn, ' '.join(sorted(pointed[fn]))))
    for n in STATIC_FUNCS:
        if n in pointed:
            bad.append('%s pointed to from %s' % (n, ' '.join(sorted(pointed[n]))))
    flow = flow_of('portBalanceTornadoThrow')
    if flow and len(sites(flow, {'carSpinOutById'})) != 1:
        bad.append('portBalanceTornadoThrow: carSpinOutById x%d (want 1)' % len(sites(flow, {'carSpinOutById'})))
    flow = flow_of('portBalanceTaserRetry')
    if flow:
        cad, spin = sites(flow, {'carApplyDamage'}), sites(flow, {'carSpinOut'})
        if len(cad) != 0 or len(spin) != 1:
            bad.append('portBalanceTaserRetry: carApplyDamage x%d, carSpinOut x%d (want 0 and 1: the lift only)' % (
                len(cad), len(spin)))
    flow = flow_of('portBalanceCrushTop')
    if flow:
        cad = sites(flow, {'carApplyDamage'})
        if len(cad) != 1 or not a1_constant(flow, cad[0], 5):
            bad.append('portBalanceCrushTop: carApplyDamage x%d, amount not the constant 5' % len(cad))
    print('1. port functions: %d of %d in .port_text (missing %s); reaching rand(): %s; callers %s' % (
        len(PORT_FUNCS | STATIC_FUNCS) - len(missing), len(PORT_FUNCS | STATIC_FUNCS), missing or 'none',
        rand_port or 'none', 'ok' if not bad else 'differ'))
    report('   port functions', (['missing ' + ' '.join(missing)] if missing else [])
           + (['reach rand: ' + ' '.join(rand_port)] if rand_port else []) + bad)

    # G0
    flow = flow_of('roundStart')
    g = gate_calls(flow, 'portBalanceLatch')
    prot = sites(flow, {'srand', 'rand'})
    free = flow.reach(flow.start, set(g))
    bad = ([] if g else ['no call of portBalanceLatch']) + ([] if prot else ['no srand'])
    bad += ['%s at %08X reachable without the latch' % (flow.calls[a], a) for a in prot if a in free]
    report('2. G0 latch: roundStart calls portBalanceLatch %dx before %d srand/rand' % (len(g), len(prot)), bad)

    # G1
    flow = flow_of('weaponLaunchProjectile')
    g = gate_calls(flow, 'portBalanceMissile')
    report('2. G1 missiles (bit 0): weaponLaunchProjectile calls portBalanceMissile %dx' % len(g),
           [] if len(g) == 2 else ['%d calls (want 2: homing, fire missile)' % len(g)])

    # G2
    flow = flow_of('weaponFireEnergyAttack')
    bad = guard(flow, 'portBalanceShieldRefused', {'weaponShieldSlotFind'}, dominate=False, reach_on=True)
    bad += guard(flow, 'portBalanceMineRefused', {'weaponDropItem'})
    report('2. G2 energy (bits 1, 2, 6): shield recast and mine refusals guard the pool scan / weaponDropItem', bad)

    # G3
    flow = flow_of('weaponFireSelected')
    bad = guard(flow, 'portBalanceBombRefused', {'weaponDropItem'}, dominate=False)
    report('2. G3 remote bomb (bit 6): portBalanceBombRefused guards the placement', bad)

    # G4
    flow = flow_of('weaponDropWrite')
    bad = ['weaponDropSlotFind called directly at %08X' % a for a in sites(flow, {'weaponDropSlotFind'})]
    for gate, prot in (('portBalanceMineSlot', {'weaponMineObjectFind'}), ('portBalanceBombSlot', {'weaponBombObjectFind'})):
        g = gate_calls(flow, gate)
        p = sites(flow, prot)
        if len(g) != 1 or not p:
            bad.append('%d calls of %s, %d of %s' % (len(g), gate, len(p), ' '.join(prot)))
            continue
        free = flow.reach(flow.start, set(g))
        bad += ['%s at %08X reachable without %s' % (flow.calls[a], a, gate) for a in p if a in free]
    report('2. G4 drop records (bit 2): weaponDropWrite takes its records from portBalanceMineSlot / BombSlot', bad)

    # G5
    flow = flow_of('weaponDropsUpdate')
    g = gate_calls(flow, 'portBalanceMineKeep')
    hit = sites(flow, {'weaponDropCheckHit'})
    bad = [] if len(g) == 1 and hit else ['%d calls of portBalanceMineKeep, %d of weaponDropCheckHit' % (len(g), len(hit))]
    if not bad:
        edges = flow.off_edge(g[0])
        if edges is None:
            bad.append('no branch on portBalanceMineKeep')
        else:
            for e in edges:
                r = flow.reach(e, set(g))
                bad += ['weaponDropCheckHit at %08X unreachable from an edge' % a for a in hit if a not in r]
    report('2. G5 permanent mines (bit 2): portBalanceMineKeep skips only the count-down', bad)

    # G6
    flow = flow_of('carCarCollision')
    report('2. G6 no mount (bits 4, 5, 11): portBalanceNoMount guards carCrashStart',
           guard(flow, 'portBalanceNoMount', {'carCrashStart'}))

    # G7
    flow = flow_of('carContactRespond')
    g = gate_calls(flow, 'portBalanceRam')
    applies = sites(flow, {'carApplyDamage'})
    bad = [] if len(g) == 1 else ['%d calls of portBalanceRam (want 1)' % len(g)]
    fed = None
    for x in g:
        at, name, good = feeds_a1(flow, x)
        if name != 'carApplyDamage' or not good:
            bad.append('portBalanceRam at %08X does not feed carApplyDamage $a1 (%s)' % (x, name))
        else:
            fed = at
    if fed is not None:
        for a in applies:
            if a != fed and (a in flow.reach(fed + 8, set()) or fed in flow.reach(a + 8, set())
                             or g[0] in flow.reach(a + 8, set()) or a in flow.reach(g[0] + 8, set())):
                bad.append('carApplyDamage at %08X shares a path with the scaled one at %08X' % (a, fed))
    body = c_body(ROOT / 'src/semantic/car_contacts.c', 'carContactRespond')
    m_if = body.find('    if (c->hit.f01) {')
    m_else = body.find('\n    } else {', m_if)
    m_deal = body.find('portBalanceRam(car, human, c->hit.other, c->hit.damage)')
    m_guard = body.find('c->f0A = 30 - c->hit.damage * 30 / 12;', m_deal)
    if not (0 <= m_if < m_else < m_deal < m_guard):
        bad.append('source: portBalanceRam not in the else of if (c->hit.f01) before the raw repeat guard')
    if re.search(r'c->hit\.damage\s*[-+*/]?=[^=]', body):
        bad.append('source: carContactRespond stores to c->hit.damage')
    report('2. G7 ram (bits 3-7): portBalanceRam -> carApplyDamage $a1 on the car-to-car branch only', bad)

    # G8
    flow = flow_of('carCrashStart')
    applies = sites(flow, {'carApplyDamage'})
    bad = ['%s called at %08X' % (flow.calls[a], a) for a in sites(flow, {'portRamCrush'})]
    fed = set()
    for x in sites(flow, {'carCrushDamageAmount'}):
        at, name, good = feeds_a1(flow, x)
        if name == 'carApplyDamage' and good:
            fed.add(at)
    if not applies or set(applies) - fed:
        bad.append('carApplyDamage not fed by carCrushDamageAmount at %s' % ' '.join(
            '%08X' % a for a in sorted(set(applies) - fed)))
    g = gate_calls(flow, 'portBalanceCrushStart')
    if len(g) != 1:
        bad.append('%d calls of portBalanceCrushStart (want 1)' % len(g))
    else:
        free = flow.reach(flow.start, set(g))
        bad += ['carApplyDamage at %08X reachable without portBalanceCrushStart' % a for a in applies if a in free]
    report('2. G8 crush (bit 3): the mount keeps retail\'s 15, portBalanceCrushStart before it', bad)

    # G9
    flow = flow_of('carCrushContactUpdate')
    top = gate_calls(flow, 'portBalanceCrushTop')
    end = gate_calls(flow, 'portBalanceCrushEnd')
    rnd = sites(flow, {'rand'})
    bad = [] if len(top) == 1 and len(end) == 1 and len(rnd) == 1 else [
        'calls: CrushTop %d, CrushEnd %d, rand %d (want 1 each)' % (len(top), len(end), len(rnd))]
    if not bad and top[0] in flow.reach(flow.start, set(rnd)):
        bad.append('portBalanceCrushTop reachable without the on-top branch')
    report('2. G9 ride (bit 3): portBalanceCrushTop only on top, portBalanceCrushEnd at the end', bad)

    # G10
    flow = flow_of('weaponTick')
    g = gate_calls(flow, 'portBalancePeriod')
    prot = sites(flow, {'weaponFireSelected'})
    bad = [] if len(g) == 1 and prot else ['%d calls of portBalancePeriod' % len(g)]
    if not bad:
        free = flow.reach(flow.start, set(g))
        bad += ['weaponFireSelected at %08X reachable without portBalancePeriod' % a for a in prot if a in free]
    # request 45: bit 8 split per car (source and header)
    pva_text = (ROOT / 'src/semantic/port_variant_arrays.c').read_text(encoding='utf-8')
    k = pva_text.find('int PORT_TEXT portBalancePeriod(')
    period = strip_comments(pva_text[k:pva_text.find('\n}\n', k)]) if k >= 0 else ''
    if not period:
        bad.append('source: portBalancePeriod not found')
    for typ, bit in (('OUTLAW2', 'OUTLAW2_RECHARGE'), ('GRIMM', 'GRIMM_RECHARGE'), ('THUMPER', 'THUMPER_RECHARGE')):
        m = re.search(r'case TM2_BAL_%s_TYPE:(.*?)break;' % typ, period, re.S)
        if not m or 'BAL(TM2_BAL_%s)' % bit not in m.group(1):
            bad.append('source: portBalancePeriod: the %s case does not test TM2_BAL_%s' % (typ, bit))
        if period.count('TM2_BAL_%s' % bit) != 2:     # the early-out mask and its own case
            bad.append('source: portBalancePeriod names TM2_BAL_%s %d times (want 2)' % (bit, period.count(
                'TM2_BAL_%s' % bit)))
    if re.search(r'TM2_BAL_RECHARGE\b', period):
        bad.append('source: portBalancePeriod still names TM2_BAL_RECHARGE (bit 8 shared)')
    hdr = strip_comments((ROOT / 'include/semantic/port_balance.h').read_text(encoding='utf-8'))
    vals = {n: int(v, 16) for n, v in re.findall(r'#define (TM2_BAL_[A-Z0-9_]+)\s+(0x[0-9A-Fa-f]+)\b', hdr)}
    bits = {n: v for n, v in vals.items() if n != 'TM2_BAL_ALL' and v and v & (v - 1) == 0 and v < 1 << 32
            and not n.endswith('_TYPE')}
    union = 0
    for v in bits.values():
        union |= v
    if len(set(bits.values())) != len(bits):
        bad.append('port_balance.h: two TM2_BAL_* bits share a value')
    opt_in = {n: bits.pop(n, None) for n in OPT_IN}
    union = 0
    for v in bits.values():
        union |= v
    if vals.get('TM2_BAL_ALL') != union or union != ((1 << 25) - 1) | 63 << 26:
        bad.append('port_balance.h: TM2_BAL_ALL %s, the bits OR to %X (want 0xFDFFFFFF, bits 0..24, 26..31)' % (
            hex(vals.get('TM2_BAL_ALL', 0)), union))
    for n, want in OPT_IN.items():
        if opt_in[n] != want:
            bad.append('port_balance.h: %s %s (want %s, not in TM2_BAL_ALL)' % (n, hex(opt_in[n] or 0), hex(want)))
    if vals.get('TM2_BAL_GRIMM_RECHARGE') != 1 << 21 or vals.get('TM2_BAL_THUMPER_RECHARGE') != 1 << 22 or \
            vals.get('TM2_BAL_RECHARGE') != 1 << 8 or \
            not re.search(r'#define TM2_BAL_OUTLAW2_RECHARGE TM2_BAL_RECHARGE\b', hdr):
        bad.append('port_balance.h: bits 8 / 21 / 22 not Outlaw 2 / Mr. Grimm / Thumper')
    report('2. G10 recharge (bits 3, 5, 6, 8, 21, 22): weaponTick reads the period through portBalancePeriod; '
           'one bit per car', bad)

    # G11
    flow = flow_of(leap)
    bad = []
    if flow is None:
        bad.append('no %s' % leap)
    else:
        dmg, touch, land, push = (gate_calls(flow, n) for n in ('portBalanceLeapDamage', 'portBalanceLeapTouch',
                                                                 'portBalanceLeapLand', 'portBalanceLeapPush'))
        if len(dmg) != 1 or len(touch) != 1 or len(land) != 1 or len(push) != 1:
            bad.append('calls: LeapDamage %d, LeapTouch %d, LeapLand %d, LeapPush %d (want 1 each)' % (
                len(dmg), len(touch), len(land), len(push)))
        else:
            at, name, good = feeds_a1(flow, dmg[0])
            if name != 'carApplyDamage' or not good:
                bad.append('portBalanceLeapDamage does not feed carApplyDamage $a1 (%s)' % name)
            elif land[0] in flow.reach(flow.start, {at}):
                bad.append('portBalanceLeapLand reachable without the hit')
            elif push[0] in flow.reach(flow.start, {at}):
                bad.append('portBalanceLeapPush reachable without the hit')
    bad += leap_push_run(out, link, sizes)
    report('2. G11 leap (bits 7, 13, 31): %s: damage, touch, landing, push; the push 300 less the mass%% along '
           'her flight, flat (MIPS run)' % leap, bad)

    # G12
    flow = flow_of('weaponProjectileUpdate')
    steer = sites(flow, {'weaponProjectileSteer'})
    query = sites(flow, {'hdpQueryPoint'})
    bad = list(flow.problems)
    if len(steer) != 1 or len(query) != 1:
        bad.append('calls: weaponProjectileSteer %d, hdpQueryPoint %d (want 1 each)' % (len(steer), len(query)))
    bad += ['%s called at %08X' % (c, a) for a, c in sorted(flow.calls.items())
            if c and c.startswith('portBalance')
            and c not in ('portBalanceBoomerangCatch', 'portBalancePickupPass',     # requests 95 (G25), 124 (G30)
                          'portBalanceBoomerangBack')]                          # request 135 (G35)
    bad += ['%s linked (the spiral is retail)' % f for f in sorted(sizes) if f.startswith('portBalanceSpiral')]
    report('2. G12 spiral (retail): weaponProjectileUpdate retail, no portBalance call but bit 28\'s catch and return '
           'damage and the second word\'s pickup pass', bad)

    # G13
    flow = flow_of('areaDamage')
    g = gate_calls(flow, 'portBalanceSplash')
    applies = sites(flow, {'carApplyDamage'})
    body = strip_comments(c_body(ROOT / 'src/semantic/area_damage.c', 'areaDamage'))
    raw = [m for m in re.findall(r'carApplyDamage\(([^;]*)\);', body) if 'SPLASH(' not in m]
    # the source has 4 calls; the compiler may merge the surface / off-surface pair of each loop into one call
    bad = [] if len(g) == len(applies) >= 1 else ['%d portBalanceSplash, %d carApplyDamage (want equal)' % (
        len(g), len(applies))]
    for x in g:
        at, name, good = feeds_a1(flow, x)
        if name == 'carApplyDamage' and not good:
            bad.append('portBalanceSplash at %08X does not feed carApplyDamage $a1' % x)
    bad += ['source: carApplyDamage(%s) without SPLASH' % m for m in raw]
    bad += splash_run(out, link, sizes)
    report('2. G13 Shadow (bit 10): every areaDamage carApplyDamage through portBalanceSplash; 25 at most for both '
           '(request 133; MIPS run)', bad)

    # G14
    flow = flow_of(bodies[TORNADO])
    bad = []
    if flow is None:
        bad.append('no %s' % bodies[TORNADO])
    else:
        g = gate_calls(flow, 'portBalanceTornadoThrow')
        ends = sites(flow, {'fxSmokeB24'})
        throws = sites(flow, {'carSpinOutById'})
        if len(g) != 1 or len(ends) != 1:
            bad.append('calls: portBalanceTornadoThrow %d, fxSmokeB24 %d (want 1 each)' % (len(g), len(ends)))
        elif g[0] in flow.reach(flow.start, set(ends)):
            bad.append('portBalanceTornadoThrow reachable without the end block (fxSmokeB24)')
        if len(throws) != 2:
            bad.append('%d carSpinOutById calls (want retail 2: the freeze_timer == 1 tests stay)' % len(throws))
    report('2. G14 Twister throw (bit 12): %s: portBalanceTornadoThrow only in the end block, retail throws kept'
           % bodies[TORNADO], bad)

    # G15
    flow = flow_of(leap)
    bad = []
    if flow is None:
        bad.append('no %s' % leap)
    else:
        bad += ['%s called at %08X (the leap hop is gone)' % (flow.calls[a], a) for a in sites(flow, set(RETIRED))]
        if len(sites(flow, {'carApplyDamage'})) != 1:
            bad.append('%d carApplyDamage calls (want the one hit)' % len(sites(flow, {'carApplyDamage'})))
    bad += ['%s linked (the leap hop is gone)' % f for f in RETIRED if f in sizes]
    src = strip_comments((ROOT / 'src/semantic/weapon_leap_homing_update.c').read_text(encoding='utf-8'))
    bad += ['source: weapon_leap_homing_update.c names %s' % f for f in RETIRED if f in src]
    report('2. G15 leap hop (removed): %s: no portBalanceLeapArmed / LeapHold, neither linked' % leap, bad)

    # G16
    bad = []
    flow = flow_of('weaponFireSelected')
    bad += guard(flow, 'portBalanceLocked', {'weaponFireSpecial', 'weaponLaunchProjectile', 'weaponRicochetSlotFind',
                                             'weaponLightningScan', 'weaponDropItem'})
    flow = flow_of('weaponFireEnergyAttack')
    bad += guard(flow, 'portBalanceEnergyLocked', {'weaponLaunchProjectile', 'weaponDropItem', 'weaponShieldSlotFind',
                                                   'carSpinOut', 'weaponFireFreezeMissile'})
    # request 46 item 3: the energy gate lets the shield (kind 103) through: its code tests the kind ($a2) against
    # the immediate 103 and calls portBalanceLocked; the source returns 0 for TM2_BAL_LOCK_FREE_KIND first
    if 'portBalanceEnergyLocked' in sizes:
        a0, n0 = sizes['portBalanceEnergyLocked']
        imms = [link.word(a0 + 4 * k) & 0xFFFF for k in range(n0 // 4)
                if (link.word(a0 + 4 * k) >> 26) in (8, 9, 10, 11, 13, 14)]      # addi(u), slti(u), ori, xori
        if 103 not in imms:
            bad.append('portBalanceEnergyLocked: no test of the kind against 103 (the shield)')
        body = strip_comments(c_body(ROOT / 'src/semantic/port_variant_arrays.c', 'portBalanceEnergyLocked'))
        if not re.search(r'kind\s*!=\s*TM2_BAL_LOCK_FREE_KIND\s*&&\s*portBalanceLocked\s*\(', body):
            bad.append('source: portBalanceEnergyLocked does not let TM2_BAL_LOCK_FREE_KIND through first')
        if not re.search(r'#define\s+TM2_BAL_LOCK_FREE_KIND\s+103\b',
                         (ROOT / 'include/semantic/port_balance.h').read_text(encoding='utf-8')):
            bad.append('port_balance.h: TM2_BAL_LOCK_FREE_KIND is not 103 (the shield)')
    flow = flow_of('weaponTick')
    g = gate_calls(flow, 'portBalanceGunsRefused')
    guns = sites(flow, {'UpdateGuns'})
    if len(g) != 1 or not guns:
        bad.append('weaponTick: %d calls of portBalanceGunsRefused, %d of UpdateGuns' % (len(g), len(guns)))
    else:
        bad += ['UpdateGuns at %08X reachable without portBalanceGunsRefused' % a for a in guns
                if a in flow.reach(flow.start, set(g))]
    bad += slam_lock_run(out, link, sizes)
    guns_src = strip_comments(c_body(ROOT / 'src/semantic/port_variant_arrays.c', 'portBalanceGunsRefused'))
    if 'TM2_BAL_SLAM_LOCK' in guns_src or 'balSlamRuns' in guns_src:
        bad.append('source: portBalanceGunsRefused names bit 26 (Mr. Slam keeps his machine guns)')
    report('2. G16 Twister lock (bit 15) and Mr. Slam lock (bit 26): portBalanceLocked guards every weapon dispatch, '
           'portBalanceEnergyLocked every energy dispatch (the shield, 103, let through: request 46), '
           'portBalanceGunsRefused the guns (bit 15 only); the Slam test run', bad)

    # G17
    flow = flow_of('weaponArcsDraw')
    g = gate_calls(flow, 'portBalanceTaserRetry')
    dmg = sites(flow, {'carApplyDamage'})
    bad = [] if len(g) == 1 and len(dmg) == 2 else ['%d calls of portBalanceTaserRetry, %d of carApplyDamage (want 1, 2)'
                                                   % (len(g), len(dmg))]
    if not bad:     # called on the no-target branch, in the loop before the arc's damage (both reachable after it)
        after = flow.reach(g[0] + 8, set())
        bad += ['carApplyDamage at %08X not reachable after portBalanceTaserRetry' % a for a in dmg if a not in after]
    report('2. G17 taser (bit 16): weaponArcsDraw calls portBalanceTaserRetry before the arc damage', bad)

    # G18
    bad = []
    flow = flow_of('projectileHitTest')
    if not gate_calls(flow, 'portBalanceFreeze'):
        bad.append('projectileHitTest does not call portBalanceFreeze')
    # (its #ifdef TM2_PORT_DT_PLAYER doubles an `if (...) {` line, so the text up to the next function, not c_body)
    text = (ROOT / 'src/semantic/weapon_slam_swing.c').read_text(encoding='utf-8')
    k = text.find(') projectileHitTest(')
    body = strip_comments(text[k:text.find('__attribute__((section(".text_', k + 1)])
    n_gate = len(re.findall(r'freeze_timer = portBalanceFreeze\(', body))
    n_raw = len(re.findall(r'freeze_timer = (?:300|FREEZE_TICKS);', body))   # request 73: FREEZE_TICKS is 300 in retail
    if n_gate != 4 or n_raw != 4:
        bad.append('source: %d freeze_timer writes through portBalanceFreeze, %d raw (#else) (want 4 and 4)' % (
            n_gate, n_raw))
    for fn in ('humanCarTick', 'aiCarDrive'):
        k = len(gate_calls(flow_of(fn), 'portBalanceFrozenTick'))
        if k != 1:
            bad.append('%s: %d calls of portBalanceFrozenTick (want 1)' % (fn, k))
    report('2. G18 freeze (bit 17): every ice freeze length through portBalanceFreeze, the frozen clock', bad)

    # G19
    bad = []
    flow = flow_of('weaponRicochetUpdate')
    g = gate_calls(flow, 'portBalanceRicochetOwner')
    if len(g) != 2:
        bad.append('%d calls of portBalanceRicochetOwner (want 2: the human and AI loops)' % len(g))
    body = strip_comments(c_body(ROOT / 'src/semantic/weapon_ricochet.c', 'weaponRicochetUpdate'))
    if re.search(r'SHOT\.owner \|\| SHOT\.life', body) or len(re.findall(r'OWNER_HIT\(', body)) != 2:
        bad.append('source: an owner test without OWNER_HIT')
    sel = strip_comments(c_body(ROOT / 'src/semantic/weapon_select.c', 'weaponFireSelected'))
    if 'left_owner = 0' not in sel:
        bad.append('source: weaponFireSelected does not clear left_owner at the launch')
    # request 45: no bounce off the owner's car box before the shot has left his box
    p = gate_calls(flow, 'portBalanceRicochetPass')
    hits = sites(flow, {'hdpCollideObject'})
    reflect = sites(flow, {'mathReflectHeading'})
    if len(p) != 2 or len(hits) != 2 or not reflect:
        bad.append('calls: portBalanceRicochetPass %d, hdpCollideObject %d, mathReflectHeading %d (want 2, 2, >= 1)'
                   % (len(p), len(hits), len(reflect)))
    else:
        free = flow.reach(flow.start, set(p))
        bad += ['mathReflectHeading at %08X reachable without portBalanceRicochetPass' % a for a in reflect
                if a in free]
        for h in hits:      # each hit pass is followed by a Pass call
            if not any(a in flow.reach(h + 8, set()) for a in p if a > h):
                bad.append('no portBalanceRicochetPass after hdpCollideObject at %08X' % h)
    passes = re.findall(r'hdpCollideObject\((.*?)if \(hit\.hit\) \{', body, re.S)
    if len(passes) != 2 or not all('portBalanceRicochetPass(&SHOT, (void *)hit.f18[0])' in s for s in passes):
        bad.append('source: not every hit pass is followed by portBalanceRicochetPass before `if (hit.hit) {`')
    report('2. G19 ricochet (bit 18): the owner tests through portBalanceRicochetOwner; no bounce off the owner '
           'before he is left (request 45)', bad)

    # G20
    flow = flow_of('weaponFireEnergyAttack')
    g = gate_calls(flow, 'portBalanceJumpFree')
    report('2. G20 free jump (bit 19): weaponFireEnergyAttack calls portBalanceJumpFree %dx' % len(g),
           [] if len(g) >= 2 else ['%d calls (want the 0-energy return, the cost test, the subtraction)' % len(g)])

    # G21
    bad = []
    flow = flow_of('bulletsMove')
    g = gate_calls(flow, 'portBalanceGunHit')
    applies = sites(flow, {'weaponApplyHit'})
    rnd = sites(flow, {'rand'})
    if len(g) != 1 or not applies or len(rnd) != 2:
        bad.append('calls: portBalanceGunHit %d, weaponApplyHit %d, rand %d (want 1, >= 1, retail 2)' % (
            len(g), len(applies), len(rnd)))
    else:
        free = flow.reach(flow.start, set(g))
        flip = [a for a in rnd if a not in free]
        if len(flip) != 1:
            bad.append('%d rand() calls after portBalanceGunHit (want 1: the coin flip)' % len(flip))
        bad += ['weaponApplyHit at %08X reachable without portBalanceGunHit' % a for a in applies if a in free]
        if flip and not any(a in flow.reach(g[0] + 8, set(flip)) for a in applies):
            bad.append('no path from portBalanceGunHit to weaponApplyHit without the coin flip')
    body = strip_comments(c_body(ROOT / 'src/semantic/weapon_bullets.c', 'bulletsMove'))
    if body.count('GUN_FLIP(') != 1 or body.count('GUN_POWER(') != 2 or 's->power, s->vel' in body:
        bad.append('source: the flip / powers not through GUN_FLIP / GUN_POWER')
    report('2. G21 guns (bit 20): bulletsMove: portBalanceGunHit before the coin flip and every weaponApplyHit', bad)

    # G22 (request 67)
    bad = []
    flow = flow_of('pickupRespawnTick')
    g = gate_calls(flow, 'portBalancePickupSlot') if flow else []
    rnd = sites(flow, {'rand'}) if flow else []
    vis = sites(flow, {'pickupSetVisible'}) if flow else []
    if len(g) != 1 or len(rnd) != 2 or not vis:
        bad.append('pickupRespawnTick: portBalancePickupSlot %d, rand %d, pickupSetVisible %d (want 1, 2, >= 1)' % (
            len(g), len(rnd), len(vis)))
    else:
        free = flow.reach(flow.start, set(g))
        bad += ['pickupSetVisible at %08X reachable without portBalancePickupSlot' % a for a in vis if a in free]
        first = min(rnd)
        if first > g[0] or any(first < a < g[0] for a in flow.calls):
            bad.append('the pick\'s rand() is not the call just before portBalancePickupSlot')
    bad += pickup_run(out, link, sizes)
    report('2. G22 pickups (bit 23): pickupRespawnTick\'s one pick through portBalancePickupSlot; the pick among the '
           'taken pickups that can show (MIPS run)', bad)

    # G24 (request 91 item 3)
    bad = []
    for fn, gate in (('aiUpdateStop', 'portBalanceJamStop'), ('aiPickLinkNode', 'portBalanceJamAvoid'),
                     ('aiShouldChaseDirect', 'portBalanceJamRound')):
        flow = flow_of(fn)
        n = len(gate_calls(flow, gate)) if flow else -1
        if n != 1:
            bad.append('%s: %s called %d times (want 1)' % (fn, gate, n))
    flow = flow_of('aiUpdateStop')
    if flow:
        g, rp = gate_calls(flow, 'portBalanceJamStop'), sites(flow, {'aiReplanRoute'})
        if len(g) != 1 or any(a in flow.reach(flow.start, set(g)) for a in rp):
            bad.append('aiUpdateStop: an aiReplanRoute not after portBalanceJamStop')
    bad += jam_run(out, link, sizes)
    report('2. G24 AI unjam (bit 27): aiUpdateStop counts the stops by cars, aiPickLinkNode leaves the jammed node out, '
           'aiShouldChaseDirect no direct chase while going round (MIPS run)', bad)

    # G25 (request 95)
    bad = []
    for fn, want in (('weaponProjectileSteer', 1), ('weaponProjectileUpdate', 1)):
        flow = flow_of(fn)
        n = len(gate_calls(flow, 'portBalanceBoomerangCatch')) if flow else -1
        if n != want:
            bad.append('%s: portBalanceBoomerangCatch called %d times (want %d)' % (fn, n, want))
    flow = flow_of('weaponProjectileSteer')
    if flow:
        g, fr = gate_calls(flow, 'portBalanceBoomerangCatch'), sites(flow, {'fxRecordFree'})
        if len(g) != 1 or len(fr) != 1 or fr[0] in flow.reach(flow.start, set(g)):
            bad.append('weaponProjectileSteer: its fxRecordFree reachable without portBalanceBoomerangCatch')
    bad += boomerang_run(out, link, sizes)
    report('2. G25 boomerang (bit 28): caught within the catch distance on its way back, in the steering, both '
           'sub-steps; nothing at a hit or its life\'s end; the charge once, capped (MIPS run)', bad)

    # G27 (request 102 item 3)
    bad = []
    for fn in ['fxExplosion6', 'fxExplosion12', 'fxExplosion24', 'fxExplosion48', 'fxExplosion96', 'fxExplosion192', 'fxSmokeBurstPink', 'fxSmokeBurstRed']:
        flow = flow_of(fn)
        n = len(gate_calls(flow, 'portBalanceBoomReady')) if flow else -1
        if n != 1:
            bad.append('%s: portBalanceBoomReady called %d times (want 1)' % (fn, n))
    bad += boom_run(out, link, sizes)
    report('2. G27 explosion sound (bit 30): retail\'s cooldown, and with the bit an explosion far from the last one '
           'that sounded; each explosion and smoke burst asks once; cleared at the round\'s start (MIPS run)', bad)

    # G26 (request 101)
    bad = []
    for fn, gate in (('carNearestRoutePoint', 'portBalanceRouteNearest'), ('aiFollowRouteTarget', 'portBalanceRouteNext'),
                     ('aiShouldChaseDirect', 'portBalanceRouteBlocked')):
        flow = flow_of(fn)
        n = len(gate_calls(flow, gate)) if flow else -1
        if n != 1:
            bad.append('%s: %s called %d times (want 1)' % (fn, gate, n))
    bad += route_run(out, link, sizes)
    report('2. G26 AI route (bit 29): the nearest node of any section, the graph\'s way past a bad table entry, no '
           'direct chase out of reach; Roof Tops\' nodes from the disc (MIPS run)', bad)

    # G23 (request 77)
    bad = []
    flow = flow_of('carStatsLoad')
    g = gate_calls(flow, 'portBalanceCarStats') if flow else []
    top = sites(flow, {'carStatsSetTopSpeed'}) if flow else []
    if len(g) != 1 or len(top) != 1 or g[0] > top[0]:
        bad.append('carStatsLoad: portBalanceCarStats %d, carStatsSetTopSpeed %d (want 1 before 1)' % (len(g), len(top)))
    bad += car_stats_run(out, link, sizes)
    report('2. G23 Hammerhead (bit 24): carStatsLoad sets his brakes 2 and slide speed 60 before the derived fields '
           '(MIPS run)', bad)

    # G28 (request 121 item 4)
    flow = flow_of('bulletSpawn')
    n = len(gate_calls(flow, 'portBalanceGunLife')) if flow else -1
    bad = [] if n == 1 else ['bulletSpawn: portBalanceGunLife called %d times (want 1)' % n]
    bad += gun_life_run(out, link, sizes)
    report('2. G28 gun range (bit 9): bulletSpawn\'s life through portBalanceGunLife, 12 -> 15 and 15 -> 19 '
           'with the bit (MIPS run)', bad)

    # G29 (request 121 item 5)
    flow = flow_of('weaponFireSelected')
    bad = guard(flow, 'portBalanceFlameLocked', {'weaponFireSpecial'}, dominate=False) if flow else ['no weaponFireSelected']
    bad += flame_lock_run(out, link, sizes)
    report('2. G29 Thumper lock (bit 14): weaponFireSelected refuses his special while a flame of his burns '
           '(MIPS run)', bad)

    # G30 (request 124)
    bad = []
    for fn, want in (('weaponRicochetUpdate', 2), ('weaponProjectileUpdate', 1), ('bulletsMove', 1)):
        flow = flow_of(fn)
        n = len(gate_calls(flow, 'portBalancePickupPass')) if flow else -1
        if n != want:
            bad.append('%s: portBalancePickupPass called %d times (want %d)' % (fn, n, want))
        if fn == 'weaponRicochetUpdate' and flow:
            p, hits = gate_calls(flow, 'portBalancePickupPass'), sites(flow, {'hdpCollideObject'})
            for h in hits:
                if not any(a > h and a in flow.reach(h + 8, set()) for a in p):
                    bad.append('no portBalancePickupPass after hdpCollideObject at %08X' % h)
    latch = strip_comments(c_body(ROOT / 'src/semantic/port_variant_arrays.c', 'portBalanceLatch'))
    if 'portBalanceLive2 = portBalance2;' not in latch:
        bad.append('portBalanceLatch does not copy portBalance2')
    bad += pickup_pass_run(out, link, sizes)
    report('2. G30 shots pass pickups (portBalance2 bit 0): both ricochet checks, the missiles\' and the bullets\' '
           'pass 401..480; the trapped bomb gets away (MIPS run)', bad)

    # G31 (request 125)
    bad = []
    for fn in ('aiDarkToothBossUpdate',) + ((dt_swoop,) if dt_swoop else ()):
        flow = flow_of(fn)
        if not flow:
            bad.append('no %s' % fn)
            continue
        bad += list(flow.problems)
        q, g = sites(flow, {'hdpQueryPoint'}), gate_calls(flow, 'portBalanceSwoopHit')
        if fn == dt_swoop and fn == 'portCarDtPlayerHead':
            ok = len(g) == len(q) >= 1      # the step inlined into the head's update
        else:
            ok = len(q) == 1 and len(g) == 1
        if not ok:
            bad.append('%s: hdpQueryPoint x%d, portBalanceSwoopHit x%d (want one each)' % (fn, len(q), len(g)))
        for h in q:
            if not any(a > h and a in flow.reach(h + 8, set()) for a in g):
                bad.append('%s: no portBalanceSwoopHit after hdpQueryPoint at %08X' % (fn, h))
    bad += swoop_hit_run(out, link, sizes)
    report('2. G31 swoop passes pickups (portBalance2 bit 1): the boss\'s (and a player Dark Tooth\'s) world test '
           'drops 401..480 (MIPS run)', bad)

    # G32 (request 127)
    bad = []
    flow = flow_of('weaponDropsUpdate')
    if not flow:
        bad.append('no weaponDropsUpdate')
    else:
        g = gate_calls(flow, 'portBalanceMineClock')
        hit = sites(flow, {'weaponDropCheckHit'})
        if len(g) != 1 or (hit and not g[0] < min(hit)):
            bad.append('weaponDropsUpdate: portBalanceMineClock x%d (want once, before the loop)' % len(g))
    slot = strip_comments(c_body(ROOT / 'src/semantic/port_variant_arrays.c', 'portBalanceMineSlot'))
    if slot.count('balMineClocksStart(') != 2:
        bad.append('portBalanceMineSlot: balMineClocksStart on %d paths (want 2)' % slot.count('balMineClocksStart('))
    bad += mine_clock_run(out, link, sizes)
    report('2. G32 mines\' clocks (portBalance2 bits 2, 3): a mine removed silently its seconds after it was laid / '
           'after its owner was destroyed, once a step (MIPS run)', bad)

    # G33 (request 131)
    bad = []
    flow = flow_of('carGroundEffects')
    if not flow:
        bad.append('no carGroundEffects')
    else:
        bad += list(flow.problems)
        g = gate_calls(flow, 'portBalanceAiBurns')
        if len(g) != 1:
            bad.append('carGroundEffects: portBalanceAiBurns x%d (want once)' % len(g))
    body = strip_comments(c_body(ROOT / 'src/semantic/car_wheels.c', 'carGroundEffects'))
    if not re.search(r'burns\s*=\s*portBalanceAiBurns\s*\(\s*type\s*,\s*AI\(car\)->f03A\s*\)', body):
        bad.append('carGroundEffects: burns not from portBalanceAiBurns(type, AI(car)->f03A)')
    if not re.search(r'if \(burns && !s->f0E && !portArenaOff\(TM2_ARENA_LAVA\)\)\s*#else\s*if \(burns && !s->f0E\)'
                     r'\s*#endif\s*st->hp -= 3;', body):
        bad.append('carGroundEffects: the hazards switch and the 3 HP not in the burn test')
    bad += ai_burns_run(out, link, sizes)
    report('2. G33 computer cars burn in lava (portBalance2 bit 4): as a human with the bit, Minion too; retail\'s '
           'range flag without it (MIPS run)', bad)

    # G34 (request 132)
    bad = []
    flow = flow_of('weaponFireSelected')
    if not flow:
        bad.append('no weaponFireSelected')
    else:
        bad += list(flow.problems)
        g, f = gate_calls(flow, 'portBalanceRicochetKeep'), sites(flow, {'weaponRicochetSlotFind'})
        if len(g) != 1 or len(f) != 1 or not f[0] < g[0]:
            bad.append('weaponFireSelected: weaponRicochetSlotFind x%d, portBalanceRicochetKeep x%d (want one each, '
                       'the gate after)' % (len(f), len(g)))
    body = strip_comments(c_body(ROOT / 'src/semantic/weapon_select.c', 'weaponFireSelected'))
    if not re.search(r'slot = weaponRicochetSlotFind\(\);\s*#ifdef TM2_PORT_BALANCE\s*if \(portBalanceRicochetKeep\(slot\)\) \{'
                     r'[^}]*ctl->fire = 0;\s*return;\s*\}\s*#endif\s*if \(slot >= 0\)', body):
        bad.append('weaponFireSelected: the ricochet gate is not between the slot search and the launch, returning')
    bad += ricochet_keep_run(out, link, sizes)
    report('2. G34 ricochet with no free slot (portBalance2 bit 5): refused at no cost with the bit, retail\'s '
           'lost ammo without it (MIPS run)', bad)

    # G35 (request 135)
    bad = []
    for fn, gate in (('weaponFireSpecial', 'portBalanceBoomerangOut'),
                     ('weaponProjectileUpdate', 'portBalanceBoomerangBack'),
                     ('weaponProjectileSteer', 'portBalanceBoomerangBack')):
        flow = flow_of(fn)
        if not flow:
            bad.append('no ' + fn)
            continue
        bad += list(flow.problems)
        if len(gate_calls(flow, gate)) != 1:
            bad.append('%s: %s x%d (want once)' % (fn, gate, len(gate_calls(flow, gate))))
    body = strip_comments(c_body(ROOT / 'src/semantic/weapon_basic.c', 'weaponFireSpecial'))
    if not re.search(r'#ifdef TM2_PORT_BALANCE\s*slot = \(short\)weaponFireRoadkillBoomerang\(id, effect, ang, pos, '
                     r'portBalanceBoomerangOut\(10\), lookup\);\s*#else\s*slot = \(short\)weaponFireRoadkillBoomerang\('
                     r'id, effect, ang, pos, 10, lookup\);\s*#endif', body):
        bad.append('weaponFireSpecial: case 0x90 does not throw with portBalanceBoomerangOut(10) (10 in the #else)')
    body = strip_comments(c_body(ROOT / 'src/semantic/projectile_hit.c', 'weaponProjectileUpdate'))
    if not re.search(r'p->target = p->victim->pos;\s*#ifdef TM2_PORT_BALANCE\s*p->damage = portBalanceBoomerangBack\('
                     r'p->damage\);\s*#else\s*p->damage <<= 2;\s*#endif\s*p->rate = 30;', body):
        bad.append('weaponProjectileUpdate: the type 51 turn does not take portBalanceBoomerangBack (<<= 2 in the '
                   '#else)')
    body = strip_comments(c_body(ROOT / 'src/semantic/car_contact_resolve.c', 'weaponProjectileSteer'))
    if not re.search(r'if \(rec->victim->pos\[0\] != rec->target\[0\]\) \{\s*#ifdef TM2_PORT_BALANCE\s*'
                     r'rec->count = portBalanceBoomerangBack\(rec->count\);\s*#else\s*rec->count <<= 2;\s*#endif\s*'
                     r'rec->rate = 30;', body):
        bad.append('weaponProjectileSteer: the type 0x33 turn does not take portBalanceBoomerangBack (<<= 2 in the '
                   '#else)')
    bad += boomerang_damage_run(out, link, sizes)
    report('2. G35 Roadkill\'s boomerang (bit 28): 12 going out, 40 coming back with the bit; retail\'s 10 and x 4 '
           'without it (MIPS run)', bad)

    # G36 (request 139)
    bad = []
    for fn, gate in (('weaponFireSpecial', 'portBalanceHopFire'), ('carWheelsUpdate', 'portBalanceHopLanded')):
        flow = flow_of(fn)
        if not flow:
            bad.append('no ' + fn)
            continue
        bad += list(flow.problems)
        if len(gate_calls(flow, gate)) != 1:
            bad.append('%s: %s x%d (want once)' % (fn, gate, len(gate_calls(flow, gate))))
    body = strip_comments(c_body(ROOT / 'src/semantic/weapon_basic.c', 'weaponFireSpecial'))
    if not re.search(r'case 0x60:\s*carSpinOut\(car, MODE, 7, 1\);\s*weaponHomingLeapInit\(car, MODE\);\s*'
                     r'#ifdef TM2_PORT_BALANCE\s*portBalanceHopFire\(car, MODE\);\s*#endif', body):
        bad.append('weaponFireSpecial: case 0x60 does not call portBalanceHopFire(car, MODE) after the hop and the leap')
    body = strip_comments(c_body(ROOT / 'src/semantic/car_wheels.c', 'carWheelsUpdate'))
    if not re.search(r'if \(s->any_touch\)\s*carBodySpinClear\(m\);\s*#ifdef TM2_PORT_BALANCE\s*else\s*'
                     r'portBalanceHopLanded\(car, human\);\s*#endif', body):
        bad.append('carWheelsUpdate: portBalanceHopLanded is not the else of if (s->any_touch)')
    bad += hop_run(out, link, sizes)
    report('2. G36 Grasshopper\'s special air time (bit 7): no ram damage from the fire until no wheel is in the air '
           '(MIPS run)', bad)

    # G37 (request 142)
    bad = []
    for fn, gate, want in (('mathBlendAngle', 'portBalancePCBlendAngle', 1), ('mathBlendValue', 'portBalancePCBlend', 1),
                           ('weaponRicochetUpdate', 'portBalanceRicochetPower', 1),
                           ('weaponHomingLeapInit', 'portBalancePCLeapPick', 2), (leap, 'portBalancePCLeapEnds', 2),
                           ('aiCarSetupProfile', 'portBalancePCAiFire', 1)):
        flow = flow_of(fn)
        if not flow:
            bad.append('no ' + fn)
            continue
        bad += list(flow.problems)
        if len(gate_calls(flow, gate)) != want:
            bad.append('%s: %s x%d (want %d)' % (fn, gate, len(gate_calls(flow, gate)), want))
    latch = strip_comments(c_body(ROOT / 'src/semantic/port_variant_arrays.c', 'portBalanceLatch'))
    if 'portBalancePCLive = portBalancePC;' not in latch or 'portBalancePCShieldLive =' not in latch:
        bad.append('portBalanceLatch does not copy portBalancePC and the shield')
    period = strip_comments(c_body(ROOT / 'src/semantic/port_variant_arrays.c', 'portBalancePeriod'))
    if not re.search(r'portBalancePCLive & TM2_BALPC_WARTHOG\)\s*\{\s*if \(TM2_SPECIAL_TYPE\([^;]*\) == 0x40\)\s*'
                     r'return 1200;', period):
        bad.append('portBalancePeriod: no Warthog 1200 with TM2_BALPC_WARTHOG')
    bad += pc_rules_run(out, link, sizes)
    report('2. G37 the PC release\'s rules (portBalancePC bits 0..14): every number with its bit only, the PC\'s '
           'smoothing step, the ricochet, the leap, the bullets (MIPS run)', bad)

    # 3. source
    bad = []
    pva = (ROOT / 'src/semantic/port_variant_arrays.c').read_text(encoding='utf-8')
    i = pva.find('#ifdef TM2_PORT_BALANCE\n/* ---- Vanilla Plus balancing')
    j = pva.find('#endif /* TM2_PORT_BALANCE */', i)
    if i < 0 or j < 0:
        bad.append('helpers block not found')
    elif re.search(r'\brand\s*\(', strip_comments(pva[i:j])):
        bad.append('rand( in the helpers block')
    if not re.search(r'#define PORT_DROPS TM2_MAX_DROPS\b', pva):
        bad.append('port_variant_arrays.c: PORT_DROPS is not TM2_MAX_DROPS')
    sized = re.compile(r'<\s*(?:25|23)\b|\b24\s*\*|POOL_FILL\([^,]+,\s*23\)')
    decl = re.compile(r'\b(?:weaponDrops|weaponMineObjects)\s*\[\s*(?:25|23)\s*\]')
    for unit, fn in SIZED:
        path = ROOT / 'src/semantic' / unit
        b = strip_comments(c_body(path, fn))
        lit = sized.findall(b)
        if lit:
            bad.append('%s %s: retail size literal %s' % (unit, fn, ' '.join(lit)))
        for line in strip_comments(path.read_text(encoding='utf-8')).splitlines():
            if decl.search(line) and '.tm2_' not in line:      # retail storage itself (#else of the raised one)
                bad.append('%s: %s' % (unit, line.strip()))
    report('3. source: helpers without rand(); drop / mine sizes by macro in %d functions' % len(SIZED), bad)
    ok = all(results)
    if not defined:
        print('negative control: %s' % ('FAIL as expected' if not ok else 'passed: the check is blind'))
    return ok


def boomerang_run(out, link, sizes):
    """G25, request 95: portBalanceBoomerangCatch in check_custom's LinkMips on a made-up boomerang record (type +0x02,
    life +0x04, target +0x38, thrower object +0x3C with its position at +0xA8, owner +0x42) and the thrower's record
    in humanCars[0] / aiCars[0] (state.dead +0x9C / +0x6C, weapons +0x7C8 / +0x808: max_specials +0x0B, selected
    +0x0D, ammo[0] +0x0E); carFindById and fxRecordFree stubbed."""
    need = ('humanCars', 'aiCars', 'humanCarTotal', 'aiCarTotal', 'portBalanceLive')
    if 'portBalanceBoomerangCatch' not in sizes or any(n not in link.symbols for n in need):
        return ['portBalanceBoomerangCatch or its storage not in the link']
    from check_rollback import Image
    from check_custom import LinkMips
    img = Image(out)
    hdr = (ROOT / 'include/semantic/port_balance.h').read_text(encoding='utf-8')
    num = lambda n: int(re.search(r'#define %s\s+(0x[0-9A-Fa-f]+|\d+)' % n, hdr).group(1), 0)
    bit, catch = num('TM2_BAL_BOOMERANG'), num('TM2_BAL_BOOMERANG_CATCH')
    sym = lambda n: link.symbols[n]['address']
    rec, obj, other, pt = 0x80A40000, 0x80A41000, 0x80A42000, 0x80A43000
    who = [1]
    freed = []

    def find(m):
        m.wr(m.r[5], 1, who[0])
        m.wr(m.r[6], 4, 0)
        return 1

    def free(m):
        freed.append(m.r[4] & 0xFFFF)
        m.wr(rec + 4, 2, 0xFFFF)
        return 0
    bad = []

    def run(human=1, live=None, life=50, d=catch * 8 - 1, back=True, dead=0, ammo=1, cap=5, sel=0):
        who[0] = human
        del freed[:]
        lm = LinkMips(img, {'carFindById': find, 'fxRecordFree': free})
        m = lm.m
        car = sym('humanCars') if human else sym('aiCars')
        st, wp = (0x9C, 0x7C8) if human else (0x6C, 0x808)
        for k in range(0, 0x900, 4):
            m.wr(car + k, 4, 0)
        for k in range(0, 0x100, 4):
            m.wr(rec + k, 4, 0)
            m.wr(obj + k, 4, 0)
            m.wr(other + k, 4, 0)
        m.wr(sym('humanCarTotal'), 4, 1)
        m.wr(sym('aiCarTotal'), 4, 1)
        m.wr(car + st, 1, dead)
        m.wr(car + wp + 0x0B, 1, cap)
        m.wr(car + wp + 0x0D, 1, sel)
        m.wr(car + wp + 0x0E, 2, ammo)
        m.wr(sym('portBalanceLive'), 4, bit if live is None else live)
        m.wr(rec, 1, 7)
        m.wr(rec + 2, 2, 51)
        m.wr(rec + 4, 2, life & 0xFFFF)
        m.wr(rec + 0x38, 4, obj + 0xA8 if back else other + 0xA8)
        m.wr(rec + 0x3C, 4, obj)
        m.wr(rec + 0x42, 2, 3 if human else 55)
        for k, v in enumerate((1000, -2000, 50)):
            m.wr(obj + 0xA8 + 4 * k, 4, v)
            m.wr(other + 0xA8 + 4 * k, 4, v)
            m.wr(pt + 4 * k, 4, (v + d if k == 1 else v) & 0xFFFFFFFF)
        got = lm.run('portBalanceBoomerangCatch', (rec, pt))
        return got, m.rd(car + wp + 0x0E, 2), m.rd(car + wp + 0x0D, 1), list(freed)
    cases = [
        ('caught (human)', dict(), (1, 2, 0, [7])),
        ('caught (computer car)', dict(human=0), (1, 2, 0, [7])),
        ('bit 28 clear', dict(live=0), (0, 1, 0, [])),
        ('at the catch distance', dict(d=catch * 8), (0, 1, 0, [])),
        ('not turned back', dict(back=False), (0, 1, 0, [])),
        ('thrower dead', dict(dead=1), (0, 1, 0, [])),
        ('timed out (life 0) at the car', dict(life=0), (0, 1, 0, [])),
        ('a dead record (life -1)', dict(life=-1), (0, 1, 0, [])),
        ('far away', dict(d=3000), (0, 1, 0, [])),
        ('the charge at its cap', dict(ammo=5), (1, 5, 0, [7])),
        ('nothing selected', dict(ammo=0, sel=8), (1, 1, 0, [7])),
    ]
    for name, kw, want in cases:
        got = run(**kw)
        if got != want:
            bad.append('%s: caught %d, charge %d, selected %d, freed %s (want %s)' % ((name,) + got + (want,)))
    return bad


def leap_push_run(out, link, sizes):
    """G11, request 103 (bit 31): portBalanceLeapPush in check_custom's LinkMips: homingLeapState's target id
    (+0x10) and her position pointer (+0x2C) made up, the target an AI record (aiCars[0]: motion.pos +0x6FC... read
    from the struct offsets below, stats.mass) or a human's; carFindById, VectorNormal (GTE) and carKnockBack stubbed: the push goes to the
    target's record, TM2_BAL_LEAP_PUSH less its mass%, the direction her to it, flat, length 4096; nothing with the
    bit clear or no car with the id."""
    need = ('portBalanceLive', 'homingLeapState', 'aiCars', 'humanCars', 'aiCarTotal', 'humanCarTotal')
    if 'portBalanceLeapPush' not in sizes or any(n not in link.symbols for n in need):
        return ['portBalanceLeapPush or its storage not in the link']
    from check_rollback import Image
    from check_custom import LinkMips
    hdr = (ROOT / 'include/semantic/port_balance.h').read_text(encoding='utf-8')
    num = lambda n: int(re.search(r'#define %s\s+(0x[0-9A-Fa-f]+|\d+)' % n, hdr).group(1), 0)
    bit, push = num('TM2_BAL_LEAP_PUSH_BIT'), num('TM2_BAL_LEAP_PUSH')
    a = lambda n: link.symbols[n]['address']
    leap, her = a('homingLeapState'), 0x80A40000
    POS = {1: 0x6DC + 0x20, 0: 0x71C + 0x20}  # motion.pos (cars.h: motion +0x6DC / +0x71C, pos +0x20)
    MASS = {1: 0x14C + 0x7A, 0: 0x4FC + 0x7A}  # stats (+0x14C / +0x4FC) .mass
    s32 = lambda v: v - (1 << 32) if v & 0x80000000 else v
    bad = []
    hdr_cars = (ROOT / 'include/semantic/cars.h').read_text(encoding='utf-8')

    def normal(m):
        v = [s32(m.rd(m.r[4] + 4 * k, 4)) for k in range(3)]
        n = max(1, int(round(sum(x * x for x in v) ** 0.5)))
        for k in range(3):
            m.wr(m.r[5] + 4 * k, 4, int(v[k] * 4096 / n) & 0xFFFFFFFF)
        return 0

    def run(live, human, mass, me, to, found=True):
        got = []
        lm = LinkMips(Image(out), {
            'carFindById': lambda m: (m.wr(m.r[5], 1, human), m.wr(m.r[6], 4, 0), 1 if found else 0)[2],
            'VectorNormal': normal,     # (the GTE's: out = in * 4096 / |in|)
            'carKnockBack': lambda m: got.append((m.r[4], m.r[5], [s32(m.rd(m.r[6] + 4 * k, 4)) for k in range(3)],
                                                  s32(m.r[7])))})
        m = lm.m
        m.wr(a('portBalanceLive'), 4, live)
        m.wr(a('humanCarTotal'), 4, 1)
        m.wr(a('aiCarTotal'), 4, 1)
        m.wr(leap + 0x10, 2, 51 if not human else 1)
        m.wr(leap + 0x2C, 4, her)
        car = a('humanCars') if human else a('aiCars')
        for k in range(3):
            m.wr(her + 4 * k, 4, me[k] & 0xFFFFFFFF)
            m.wr(car + POS[human] + 4 * k, 4, to[k] & 0xFFFFFFFF)
        m.wr(car + MASS[human], 2, mass)
        lm.run('portBalanceLeapPush', ())
        return got, car
    if not re.search(r'\bmass;\s*/\* \+0x7A', hdr_cars):
        bad.append('cars.h: stats.mass not at +0x7A')
    for human, mass in ((0, 5), (0, 35), (1, 10), (0, 60), (0, 100)):
        me, to = (1000, 2000, 300), (1300, 1600, 380)
        got, car = run(bit, human, mass, me, to)
        want = push - push * mass // 100
        if len(got) != 1:
            bad.append('human %d mass %d: carKnockBack called %d times' % (human, mass, len(got)))
            continue
        c, h, d, amt = got[0]
        if c != car or h != human or amt != want or d[2] != 0 or abs(d[0] * 4 + d[1] * 3) > 8 or \
                abs(d[0] - 2458) > 8 or abs(d[1] + 3277) > 8:
            bad.append('human %d mass %d: carKnockBack(%08X, %d, %s, %d) (want %08X, %d, ~[2458, -3277, 0], %d)' % (
                human, mass, c, h, d, amt, car, human, want))
    got, _ = run(bit, 0, 5, (500, 500, 0), (500, 500, 90))
    if len(got) != 1 or got[0][2][1] <= 0 or got[0][2][0] != 0:
        bad.append('the same place: %s (want straight ahead, +y)' % got)
    for name, kw in (('the bit clear', dict(live=0x7DFFFFFF, human=0, mass=5, me=(0, 0, 0), to=(100, 0, 0))),
                     ('no car with the id', dict(live=bit, human=0, mass=5, me=(0, 0, 0), to=(100, 0, 0), found=False))):
        got, _ = run(**kw)
        if got:
            bad.append('%s: pushed %s' % (name, got))
    return bad


def boom_run(out, link, sizes):
    """G27, request 102 item 3: portBalanceBoomReady in check_custom's LinkMips: the bit clear, retail's `ready`; with
    it the first sound, then near ones only when the cooldown has run, far ones (TM2_BAL_BOOM_APART or more) always;
    each played one is the new last; portBalanceLatch clears it."""
    need = ('portBalanceLive', 'portBalanceBoom', 'portBalance')
    if any(n not in sizes for n in ('portBalanceBoomReady', 'portBalanceLatch')) or \
            any(n not in link.symbols for n in need):
        return ['portBalanceBoomReady or its storage not in the link']
    from check_rollback import Image
    from check_custom import LinkMips
    hdr = (ROOT / 'include/semantic/port_balance.h').read_text(encoding='utf-8')
    num = lambda n: int(re.search(r'#define %s\s+(0x[0-9A-Fa-f]+|\d+)' % n, hdr).group(1), 0)
    bit, apart = num('TM2_BAL_BOOM_SOUND'), num('TM2_BAL_BOOM_APART')
    lm = LinkMips(Image(out), {})
    m = lm.m
    a = lambda n: link.symbols[n]['address']
    live, boom, pos = a('portBalanceLive'), a('portBalanceBoom'), 0x80A40000
    s32 = lambda v: v - (1 << 32) if v & 0x80000000 else v
    bad = []

    def ask(p, ready):
        for k in range(3):
            m.wr(pos + 4 * k, 4, p[k] & 0xFFFFFFFF)
        return lm.run('portBalanceBoomReady', (pos, ready))
    last = lambda: [s32(m.rd(boom + 4 * k, 4)) for k in range(4)]
    for k in range(4):
        m.wr(boom + 4 * k, 4, 0)
    m.wr(live, 4, 0)
    if ask((100, 200, 300), 0) != 0 or ask((100, 200, 300), 1) != 1 or any(last()):
        bad.append('the bit clear: not retail\'s cooldown (or the last sound written)')
    m.wr(live, 4, bit)
    p0 = (5000, -3000, 700)
    steps = [(p0, 0, 1, 'the first sound, the cooldown running'),
             ((5100, -3100, 750), 0, 0, 'a near one, the cooldown running'),
             ((p0[0] + apart - 1, p0[1], p0[2]), 0, 0, 'just inside the distance'),
             ((p0[0], p0[1] - apart, p0[2]), 0, 1, 'at the distance, the cooldown running'),
             ((p0[0], p0[1] - apart + 10, p0[2]), 1, 1, 'a near one, the cooldown run'),
             ((-8000, 9000, 0), 0, 1, 'far across the arena')]
    want_last = None
    for p, ready, want, name in steps:
        got = ask(p, ready)
        if got != want:
            bad.append('%s %s (ready %d): %d (want %d)' % (name, p, ready, got, want))
        if want:
            want_last = list(p) + [1]
        if last() != want_last:
            bad.append('%s: the last sound %s (want %s)' % (name, last(), want_last))
    m.wr(a('portBalance'), 4, bit)
    lm.run('portBalanceLatch', ())
    if any(last()):
        bad.append('portBalanceLatch: the last sound kept %s' % last())
    if ask((-8000, 9000, 0), 0) != 1:
        bad.append('after the latch: the first sound refused')
    return bad


def route_model(nodes, frm, pos, sec, near):
    """balRouteWay in Python: (the way's node, blocked)."""
    n = len(nodes)
    gap = lambda i: abs(pos[0] - nodes[i][0]) + abs(pos[1] - nodes[i][1]) + abs(pos[2] - nodes[i][2])

    def nearest(sec):
        for pas in ((0, 1) if sec >= 0 else (1,)):
            best, bi = None, 0
            for i in range(n):
                if pas == 0 and nodes[i][4] != sec:
                    continue
                if best is None or gap(i) < best:
                    best, bi = gap(i), i
            if best is not None:
                return bi
        return 0
    prev = {frm: frm}
    q = [frm]
    for v in q:
        for m in nodes[v][3]:
            if 0 <= m < n and m not in prev:
                prev[m] = v
                q.append(m)
    goal = nearest(sec)
    blocked = False
    if goal not in prev:
        goal = min(prev, key=lambda i: (gap(i), i))
        blocked = gap(goal) >= near
    while goal != frm and prev[goal] != frm:
        goal = prev[goal]
    return goal, blocked


def route_run(out, link, sizes):
    """G26, request 101: portBalanceRouteNearest / Next / Blocked in check_custom's LinkMips on Roof Tops' route nodes
    (TERRAIN/SROOF.PTS from the disc, 9 nodes, every one tagged section 6, the graph one-way west to east) against
    route_model: every node to targets at the port's stuck spots and on each roof, with the bit and without."""
    names = ('portBalanceRouteNearest', 'portBalanceRouteNext', 'portBalanceRouteBlocked')
    need = ('aiRouteNodes', 'aiRouteNodeCount', 'portBalanceLive')
    if any(n not in sizes for n in names) or any(n not in link.symbols for n in need):
        return ['the route functions or their storage not in the link']
    import struct
    from check_rollback import Image
    from check_custom import LinkMips
    try:
        from dmd_lod_dump import Disc, DEFAULT_BIN
        pts = Disc(DEFAULT_BIN).get('/TERRAIN/SROOF.PTS')
    except (OSError, KeyError, ValueError) as e:
        return ['SROOF.PTS from the disc: %s' % e]
    hdr = (ROOT / 'include/semantic/port_balance.h').read_text(encoding='utf-8')
    num = lambda n: int(re.search(r'#define %s\s+(0x[0-9A-Fa-f]+|\d+)' % n, hdr).group(1), 0)
    bit, near = num('TM2_BAL_AI_ROUTE'), num('TM2_BAL_ROUTE_NEAR')
    count = 9
    nodes = []
    for i in range(count):
        x, y, z = struct.unpack_from('<iih', pts, 24 * i)
        nx = struct.unpack_from('<4h', pts, 24 * i + 10)
        cnt, rt = struct.unpack_from('<bb', pts, 24 * i + 22)
        nodes.append((x, y, z, list(nx[:cnt]), rt))
    lm = LinkMips(Image(out), {})
    m = lm.m
    a = lambda n: link.symbols[n]['address']
    m.fill(a('aiRouteNodes'), pts[:0xD20])
    m.wr(a('aiRouteNodeCount'), 4, count)
    live, pos = a('portBalanceLive'), 0x80A40000
    s32 = lambda v: v - (1 << 32) if v & 0x80000000 else v
    bad = []

    def put(p):
        for k in range(3):
            m.wr(pos + 4 * k, 4, p[k] & 0xFFFFFFFF)
        return pos
    # the port's stuck spots (request 101) and a point on each roof, at roof height
    spots = [(4300, 8500, 6960), (6300, 4100, 7200), (2800, 7000, 6960), (1085, 9502, 7440), (12000, 2000, 7760),
             (3000, 2000, 7760), (9000, 6000, 8000), (7760, 10040, 7200)]
    m.wr(live, 4, 0)
    if s32(lm.run('portBalanceRouteNearest', (put(spots[0]), 5))) != 5 or \
            s32(lm.run('portBalanceRouteNext', (7, 5, 17, 6, 5, put(spots[1])))) != -2 or \
            lm.run('portBalanceRouteBlocked', (0, put(spots[3]), 6)):
        bad.append('the bit clear: not retail')
    m.wr(live, 4, bit)
    blocked_seen = reached_seen = 0
    for p in spots:
        want = route_model(nodes, 0, p, -1, near)
        got = s32(lm.run('portBalanceRouteNearest', (put(p), 0)))
        wn = min(range(count), key=lambda i: (abs(p[0] - nodes[i][0]) + abs(p[1] - nodes[i][1]) +
                                              abs(p[2] - nodes[i][2]), i))
        if got != wn:
            bad.append('nearest to %s: %d (want %d)' % (p, got, wn))
        for frm in range(count):
            for sec in (6, 5):
                w, blk = route_model(nodes, frm, p, sec, near)
                got = lm.run('portBalanceRouteBlocked', (frm, put(p), sec))
                if got != int(blk):
                    bad.append('blocked from node %d to %s (section %d): %d (want %d)' % (frm, p, sec, got, blk))
                blocked_seen += blk
                reached_seen += not blk
                want = -1 if w == frm and not blk else w
                got = s32(lm.run('portBalanceRouteNext', (frm, 5, 17, 6, sec, put(p))))
                if got != want:
                    bad.append('next from node %d to %s (section %d), the table\'s 17: %d (want %d)' % (
                        frm, p, sec, got, want))
            # a good table entry with the target elsewhere: retail's
            if s32(lm.run('portBalanceRouteNext', (frm, 5, 3, 6, 5, put(p)))) != -2:
                bad.append('a good table entry (3) replaced from node %d' % frm)
            # the target's section on the car's node, the car in another: the graph's
            w, blk = route_model(nodes, frm, p, 6, near)
            want = -1 if w == frm and not blk else w
            if s32(lm.run('portBalanceRouteNext', (frm, 5, -1, 6, 6, put(p)))) != want:
                bad.append('the target\'s section on node %d, the car elsewhere: not the graph\'s way' % frm)
            if s32(lm.run('portBalanceRouteNext', (frm, 6, -1, 6, 6, put(p)))) != -2:
                bad.append('the car in its node\'s section (6): not retail\'s')
    # east roof to the west roofs: out of reach (the graph is one-way west to east)
    if not lm.run('portBalanceRouteBlocked', (4, put((1085, 9502, 7440)), 6)):
        bad.append('east roof (node 4) to the west roof: not blocked')
    if lm.run('portBalanceRouteBlocked', (7, put((9000, 6000, 8000)), 6)):
        bad.append('west roof (node 7) to the east roof: blocked')
    if not blocked_seen or not reached_seen:
        bad.append('the cases: %d blocked, %d reached (want both)' % (blocked_seen, reached_seen))
    return bad


def jam_run(out, link, sizes):
    """G24, request 91 item 3: portBalanceJamStop / Avoid / Round in check_custom's LinkMips on a made-up AI record
    (slot +0x06, index +0x04, contact.last +0x0D8 + 0x0C, drive.f474 +0x474, node_next +0x466), the frame counter
    (GsGetWorkBase_0) and aiGetTargetCar stubbed (a computer car of index 9 as the target)."""
    names = ('portBalanceJamStop', 'portBalanceJamAvoid', 'portBalanceJamRound')
    if any(n not in sizes for n in names) or 'portBalanceJam' not in link.symbols:
        return ['the jam functions or portBalanceJam not in the link']
    from check_rollback import Image
    from check_custom import LinkMips
    img = Image(out)
    hdr = (ROOT / 'include/semantic/port_balance.h').read_text(encoding='utf-8')
    num = lambda n: int(re.search(r'#define %s\s+(0x[0-9A-Fa-f]+|\d+)' % n, hdr).group(1), 0)
    bit, stops, window, avoid = (num('TM2_BAL_AI_UNJAM'), num('TM2_BAL_JAM_STOPS'), num('TM2_BAL_JAM_WINDOW'),
                                 num('TM2_BAL_JAM_AVOID'))
    ai, tgt, slot = 0x80A40000, 0x80A42000, 3
    clock = [1000]

    def target(m):
        m.wr(m.r[5], 1, 0)
        return tgt
    lm = LinkMips(img, {'GsGetWorkBase_0': lambda m: clock[0], 'aiGetTargetCar': target})
    m = lm.m
    for k in range(0, 0x854, 4):
        m.wr(ai + k, 4, 0)
        m.wr(tgt + k, 4, 0)
    jam = link.symbols['portBalanceJam']['address'] + 12 * slot
    for k in range(0, 12, 4):
        m.wr(jam + k, 4, 0)
    m.wr(ai + 6, 2, slot)
    m.wr(ai + 4, 2, 2)
    m.wr(tgt + 4, 2, 9)
    m.wr(ai + 0x466, 2, 77)
    live = link.symbols['portBalanceLive']['address']
    bad = []

    def stop(last, f474=0, dt=10):
        clock[0] += dt
        m.wr(ai + 0xD8 + 0x0C, 2, last)
        m.wr(ai + 0x474, 2, f474)
        return lm.run('portBalanceJamStop', (ai,))
    m.wr(live, 4, 0)
    if any(stop(5) for _ in range(stops + 1)) or lm.run('portBalanceJamRound', (ai,)):
        bad.append('bit 27 clear: a jam')
    m.wr(live, 4, bit)
    got = [stop(5) for _ in range(stops)]
    if got != [0] * (stops - 1) + [1]:
        bad.append('stops by car 5: %s (want a jam at the %dth)' % (got, stops))
    if not lm.run('portBalanceJamRound', (ai,)) or not lm.run('portBalanceJamAvoid', (ai, 77)) or \
            lm.run('portBalanceJamAvoid', (ai, 78)):
        bad.append('after the jam: not going round node 77 only')
    clock[0] += avoid
    if lm.run('portBalanceJamRound', (ai,)) or lm.run('portBalanceJamAvoid', (ai, 77)):
        bad.append('the way round does not end after TM2_BAL_JAM_AVOID frames')
    if any(stop(9) for _ in range(stops + 1)):
        bad.append('ramming its target (index 9) counted')
    if any(stop(5, f474=1) for _ in range(stops + 1)):
        bad.append('stops with a wall bump counted')
    if any(stop(5, dt=window + 1) for _ in range(stops + 1)):
        bad.append('stops farther apart than the window counted as a jam')
    return bad


def gun_life_run(out, link, sizes):
    """G28, request 121 item 4: portBalanceGunLife in check_custom's LinkMips."""
    if 'portBalanceGunLife' not in sizes or 'portBalanceLive' not in link.symbols:
        return ['portBalanceGunLife or portBalanceLive not in the link']
    from check_rollback import Image
    from check_custom import LinkMips
    img = Image(out)
    hdr = (ROOT / 'include/semantic/port_balance.h').read_text(encoding='utf-8')
    bit = int(re.search(r'#define TM2_BAL_GUN_RANGE\s+(0x[0-9A-Fa-f]+)', hdr).group(1), 16)
    bad = []
    for life, live, want in ((12, bit, 15), (15, bit, 19), (12, 0, 12), (15, 0, 15), (12, 0xFFFFFFFF & ~bit, 12),
                             (15, 0xFFFFFFFF & ~bit, 15), (15, 0xFFFFFFFF, 19)):
        lm = LinkMips(img, {})
        lm.m.wr(link.symbols['portBalanceLive']['address'], 4, live)
        got = lm.run('portBalanceGunLife', (life,))
        if got != want:
            bad.append('portBalanceGunLife(%d), bits %X = %d (want %d)' % (life, live, got, want))
    return bad


def flame_lock_run(out, link, sizes):
    """G29, request 121 item 5: portBalanceFlameLocked in check_custom's LinkMips on made-up records (a human's
    player +0x00, slot +0x04, type +0x90; a computer car's index +0x04, slot +0x06, type +0x30), the car objects
    and the special's type (portCarSpecialType) stubbed, two flame emitters (timer +0x00, car object +0x1C)."""
    need = ('portBalanceFlameLocked', 'portBalanceLive', 'weaponFlameEmitters')
    if 'portBalanceFlameLocked' not in sizes or any(n not in link.symbols for n in need[1:]):
        return ['portBalanceFlameLocked, portBalanceLive or weaponFlameEmitters not in the link']
    from check_rollback import Image
    from check_custom import LinkMips
    img = Image(out)
    hdr = (ROOT / 'include/semantic/port_balance.h').read_text(encoding='utf-8')
    bit = int(re.search(r'#define TM2_BAL_THUMPER_LOCK\s+(0x[0-9A-Fa-f]+)', hdr).group(1), 16)
    car, objs, em = 0x80A40000, 0x80A50000, link.symbols['weaponFlameEmitters']['address']
    stubs = {'humanCarObject': lambda m: objs + 0x100 * (m.r[4] & 0xFF),
             'aiCarObject': lambda m: objs + 0x8000 + 0x100 * (m.r[4] & 0xFF),
             'portCarSpecialType': lambda m: m.r[5]}
    bad = []
    for human, typ_at, idx_at, slot_at, idx in ((1, 0x90, 0x00, 0x04, 1), (0, 0x30, 0x04, 0x06, 3)):
        mine = objs + (0 if human else 0x8000) + 0x100 * idx
        other = mine + 0x100
        for typ, live, timer, owner, want in ((0x70, bit, 10, mine, 1), (0x70, bit, 0, mine, 0),
                                              (0x70, bit, 10, other, 0), (0x70, 0xFFFFFFFF & ~bit, 10, mine, 0),
                                              (0x60, bit, 10, mine, 0), (0x70, 0xFFFFFFFF, 10, mine, 1)):
            lm = LinkMips(img, stubs)
            m = lm.m
            for k in range(0, 0x900, 4):
                m.wr(car + k, 4, 0)
            for k in range(0, 2 * 32, 4):
                m.wr(em + k, 4, 0)
            m.wr(car + typ_at, 4, typ)
            m.wr(car + idx_at, 2, idx)
            m.wr(car + slot_at, 2, 5)
            m.wr(em + 32, 2, timer)             # emitter 1: the flame being tested
            m.wr(em + 32 + 0x1C, 4, owner)
            m.wr(em + 0x1C, 4, other)           # emitter 0: another car's object, timer 0
            m.wr(link.symbols['portBalanceLive']['address'], 4, live)
            got = lm.run('portBalanceFlameLocked', (car, human))
            if got != want:
                bad.append('portBalanceFlameLocked(%s, type %02X, bits %X, timer %d, %s flame) = %d (want %d)' % (
                    'human' if human else 'AI', typ, live, timer, 'his' if owner == mine else 'another\'s', got,
                    want))
    return bad


def mine_clock_run(out, link, sizes):
    """G32, request 127: portBalanceLatch's limit, then portBalanceMineClock in check_custom's LinkMips on two made-up
    mines in records 0 and 1 (owners 1 and 2) and a remote bomb in record 2 (owner 1); GsGetWorkBase_0 gives the step,
    timerGetFrameTicks 3, portBalanceCarDown the owner's state."""
    need = ('portBalanceMineClock', 'portBalanceLatch', 'portBalanceLive2', 'portBalance2', 'portBalanceMineSeconds',
            'portBalanceMineTicks', 'portBalanceMineStep', 'portBalanceMineAge', 'portBalanceMineOrphan', 'weaponDrops')
    miss = [n for n in need if n not in sizes and n not in link.symbols]
    if miss:
        return ['not in the link: ' + ', '.join(miss)]
    from check_rollback import Image
    from check_custom import LinkMips
    img = Image(out)
    hdr = (ROOT / 'include/semantic/port_balance.h').read_text(encoding='utf-8')
    num = lambda n: int(re.search(r'#define %s\s+(0x[0-9A-Fa-f]+|\d+)' % n, hdr).group(1), 0)
    age, orphan, every = num('TM2_BAL2_MINE_AGE'), num('TM2_BAL2_MINE_ORPHAN'), num('TM2_BAL2_ALL')
    sym = lambda n: link.symbols[n]['address']
    bad = []
    if not every & orphan or every & age:
        bad.append('TM2_BAL2_ALL %X: want bit 3 (mode B) and not bit 2' % every)
    for secs, want in ((0, 900), (15, 900), (20, 1200), (-5, 900), (3600, 216000), (99999, 216000)):
        lm = LinkMips(img, {})
        lm.m.wr(sym('portBalanceMineSeconds'), 4, secs & 0xFFFFFFFF)
        lm.run('portBalanceLatch')
        got = lm.m.rd(sym('portBalanceMineTicks'), 4)
        if got != want:
            bad.append('portBalanceLatch: %d s -> %d ticks (want %d)' % (secs, got, want))
    drops, OBJ = sym('weaponDrops'), 0x80A70000

    def run(live2, steps, down, twice=False):
        """down(step, id) -> 1 when owner id is destroyed at that step; returns {record: removal step}"""
        state = {'step': 0}
        stubs = {'GsGetWorkBase_0': lambda m: state['step'],
                 'timerGetFrameTicks': lambda m: 3,
                 'portBalanceCarDown': lambda m: down(state['step'], m.r[4])}
        lm = LinkMips(img, stubs)
        m = lm.m
        m.wr(sym('portBalanceLive2'), 4, live2)
        m.wr(sym('portBalanceMineTicks'), 4, 900)
        m.wr(sym('portBalanceMineStep'), 4, 0xFFFFFFFF)
        for r, (kind, owner) in enumerate(((20, 1), (20, 2), (19, 1))):
            b = drops + 28 * r
            m.wr(b, 1, kind)
            m.wr(b + 1, 1, 1 if kind == 19 else 0)
            m.wr(b + 4, 2, owner)
            m.wr(b + 8, 2, 1 if kind == 20 else 0x7FFF)
            m.wr(b + 0x18, 4, OBJ + 0x100 * r)
            m.wr(OBJ + 0x100 * r + 8, 4, 1)
            m.wr(sym('portBalanceMineAge') + 4 * r, 4, 0)
            m.wr(sym('portBalanceMineOrphan') + 4 * r, 4, 0)
        gone = {}
        for s in range(1, steps + 1):
            state['step'] = s
            lm.run('portBalanceMineClock')
            if twice:
                lm.run('portBalanceMineClock')
            for r in range(3):
                b = drops + 28 * r
                if r not in gone and m.rd(b + 8, 2) == 0:
                    gone[r] = s
                    freed = (m.rd(b, 1), m.rd(b + 1, 1), m.rd(b + 0x18, 4), m.rd(OBJ + 0x100 * r + 8, 4))
                    if freed != (0, 0, 0, 0):
                        bad.append('record %d removed at step %d not freed: kind, held, object, +8 = %s' % (
                            r, s, freed))
        return gone

    alive = lambda s, i: 0
    cases = [
        ('bit 2', age, alive, False, {0: 300, 1: 300}),
        ('bit 2, two calls a step', age, alive, True, {0: 300, 1: 300}),
        ('bit 3, owner 1 down from 50', orphan, lambda s, i: int(i == 1 and s >= 50), False, {0: 349}),
        ('bit 3, owner 1 down 50..99 then back', orphan, lambda s, i: int(i == 1 and 50 <= s < 100), False, {0: 349}),
        ('bit 3, owners alive', orphan, alive, False, {}),
        ('bits 2 and 3, owner 1 down from 10', age | orphan, lambda s, i: int(i == 1 and s >= 10), False,
         {0: 300, 1: 300}),
        ('neither bit, owner 1 down', 0xFFFFFFFF & ~(age | orphan), lambda s, i: int(i == 1), False, {}),
    ]
    for label, live2, down, twice, want in cases:
        got = run(live2, 600, down, twice)
        if got != want:
            bad.append('%s: removed %s (want %s)' % (label, got, want))
    return bad


def splash_run(out, link, sizes):
    """G13, request 133: portBalanceSplash(damage, big) in check_custom's LinkMips: min(damage, 25) for Shadow's
    detonation (big 0) and a remote bomb (big 1) with bit 10, the damage itself without it."""
    need = ('portBalanceSplash', 'portBalanceLive')
    miss = [n for n in need if n not in sizes and n not in link.symbols]
    if miss:
        return ['not in the link: ' + ', '.join(miss)]
    from check_rollback import Image
    from check_custom import LinkMips
    img = Image(out)
    hdr = (ROOT / 'include/semantic/port_balance.h').read_text(encoding='utf-8')
    bit = int(re.search(r'#define TM2_BAL_SHADOW\s+(0x[0-9A-Fa-f]+)', hdr).group(1), 16)
    cap = int(re.search(r'#define TM2_BAL_SPLASH_CAP\s+(\d+)', hdr).group(1))
    bad = [] if cap == 25 else ['TM2_BAL_SPLASH_CAP %d (want 25)' % cap]
    sym = lambda n: link.symbols[n]['address']
    s32 = lambda v: v - (1 << 32) if v & 0x80000000 else v
    for damage in (0, 1, 12, 24, 25, 26, 37, 50):
        for big in (0, 1):
            for live in (bit, 0, 0xFFFFFFFF & ~bit, 0xFFFFFFFF):
                lm = LinkMips(img, {})
                lm.m.wr(sym('portBalanceLive'), 4, live)
                got = s32(lm.run('portBalanceSplash', (damage, big)))
                want = min(damage, 25) if live & bit else damage
                if got != want:
                    bad.append('portBalanceSplash(%d, big %d), word %X = %d (want %d)' % (damage, big, live, got, want))
    return bad


def hop_run(out, link, sizes):
    """G36, request 139: portBalanceHopFire, portBalanceRam (other -1: no dealer's factor) and portBalanceHopLanded in
    check_custom's LinkMips on humanCars[0] / aiCars[0] (slot +0x04 / +0x06, type +0x90 / +0x30) and homingLeapState
    (active +0x00, owner_id +0x0C)."""
    need = ('portBalanceHopFire', 'portBalanceHopLanded', 'portBalanceRam', 'portBalanceHop', 'portBalanceLive',
            'humanCars', 'aiCars')
    miss = [n for n in need if n not in sizes and n not in link.symbols]
    if miss:
        return ['not in the link: ' + ', '.join(miss)]
    from check_rollback import Image
    from check_custom import LinkMips
    img = Image(out)
    hdr = (ROOT / 'include/semantic/port_balance.h').read_text(encoding='utf-8')
    num = lambda n: int(re.search(r'#define %s\s+(0x[0-9A-Fa-f]+|\d+)' % n, hdr).group(1), 0)
    bit, gh, every = num('TM2_BAL_GRASSHOPPER'), num('TM2_BAL_GRASSHOPPER_TYPE'), num('TM2_BAL_ALL')
    air, grace = num('TM2_BAL_HOP_AIR'), num('TM2_BAL_HOP_GRACE')
    ticks = [2]
    sym = lambda n: link.symbols[n]['address']
    leap = sym('homingLeapState') if 'homingLeapState' in link.symbols else 0x80184DD4    # (tm2_absolute: retail's)
    hop = sym('portBalanceHop')
    bad = [] if every & bit else ['TM2_BAL_ALL lacks TM2_BAL_GRASSHOPPER']
    if (air, grace) != (0xFF, 30):
        bad.append('TM2_BAL_HOP_AIR / _GRACE %X / %d (want FF / 30: half a second, request 139)' % (air, grace))

    def setup(human, slot, ctype, live, mark=0, active=0, owner=0):
        lm = LinkMips(img, {'timerGetFrameTicks': lambda m: ticks[0]})
        m = lm.m
        car = sym('humanCars') if human else sym('aiCars')
        m.wr(sym('portBalanceLive'), 4, live)
        m.wr(car + (0x04 if human else 0x06), 2, slot)
        m.wr(car + (0x90 if human else 0x30), 4, ctype)
        m.wr(hop + slot, 1, mark)
        m.wr(leap, 1, active)
        m.wr(leap + 0x0C, 2, owner)
        return lm, car
    for human in (1, 0):
        for slot in (0, 3, 9):
            for live in (every, bit, every & ~bit, 0):
                on = bool(live & bit)
                lm, car = setup(human, slot, gh, live)
                lm.run('portBalanceHopFire', (car, human))
                if lm.m.rd(hop + slot, 1) != (air if on else 0):
                    bad.append('fire h%d slot %d word %X: mark %d (want %d)' % (human, slot, live, lm.m.rd(hop + slot, 1),
                                                                                  on))
                for ctype, mark in ((gh, air), (gh, grace), (gh, 1), (gh, 0), (0x10, air), (0x70, 5)):
                    lm, car = setup(human, slot, ctype, live, mark)
                    got = lm.run('portBalanceRam', (car, human, 0xFFFFFFFF, 10))
                    want = 0 if on and ctype == gh and mark else 10
                    if got != want:
                        bad.append('ram h%d slot %d type %X mark %d word %X: %d (want %d)' % (
                            human, slot, ctype, mark, live, got, want))
            # the landing: from the air the grace starts unless her leap flies; then the ticks come off, to 0
            for mark, active, owner, t, keep in ((air, 0, slot, 2, grace), (air, 1, slot, 2, air),
                                                 (air, 1, slot + 1, 2, grace), (air, 0, slot + 1, 2, grace),
                                                 (grace, 0, slot, 2, grace - 2), (grace, 1, slot, 1, grace - 1),
                                                 (grace, 0, slot, 4, grace - 4), (2, 0, slot, 2, 0), (1, 0, slot, 4, 0),
                                                 (0, 0, slot, 2, 0), (0, 1, slot, 2, 0)):
                ticks[0] = t
                lm, car = setup(human, slot, gh, every, mark, active, owner)
                lm.run('portBalanceHopLanded', (car, human))
                if lm.m.rd(hop + slot, 1) != keep:
                    bad.append('landing h%d slot %d mark %X leap %d owner %d ticks %d: mark %X (want %X)' % (
                        human, slot, mark, active, owner, t, lm.m.rd(hop + slot, 1), keep))
            ticks[0] = 2
            # from the fire: air until the landing, then 30 ticks (15 steps of 2) of grace, then 0
            lm, car = setup(human, slot, gh, every)
            lm.run('portBalanceHopFire', (car, human))
            seq = []
            for _ in range(17):
                lm.run('portBalanceHopLanded', (car, human))
                seq.append(lm.m.rd(hop + slot, 1))
            if seq != [grace - 2 * k for k in range(16)] + [0]:
                bad.append('h%d slot %d fire, then 17 frames on the ground: %s' % (human, slot, seq))
    return bad


def boomerang_damage_run(out, link, sizes):
    """G35, request 135: portBalanceBoomerangOut(retail) and portBalanceBoomerangBack(damage) in check_custom's
    LinkMips."""
    need = ('portBalanceBoomerangOut', 'portBalanceBoomerangBack', 'portBalanceLive')
    miss = [n for n in need if n not in sizes and n not in link.symbols]
    if miss:
        return ['not in the link: ' + ', '.join(miss)]
    from check_rollback import Image
    from check_custom import LinkMips
    img = Image(out)
    hdr = (ROOT / 'include/semantic/port_balance.h').read_text(encoding='utf-8')
    num = lambda n: int(re.search(r'#define %s\s+(0x[0-9A-Fa-f]+|\d+)' % n, hdr).group(1), 0)
    bit, every = num('TM2_BAL_BOOMERANG'), num('TM2_BAL_ALL')
    out_, back = num('TM2_BAL_BOOMERANG_OUT'), num('TM2_BAL_BOOMERANG_BACK')
    bad = [] if every & bit else ['TM2_BAL_ALL lacks TM2_BAL_BOOMERANG']
    if (out_, back) != (12, 40):
        bad.append('TM2_BAL_BOOMERANG_OUT / _BACK %d / %d (want 12 / 40, request 135)' % (out_, back))
    sym = lambda n: link.symbols[n]['address']
    for d in (10, 12, 1, 0, 100):
        for live in (bit, 0, 0xFFFFFFFF & ~bit, 0xFFFFFFFF):
            on = bool(live & bit)
            for fn, want in (('portBalanceBoomerangOut', out_ if on else d),
                             ('portBalanceBoomerangBack', back if on else d << 2)):
                lm = LinkMips(img, {})
                lm.m.wr(sym('portBalanceLive'), 4, live)
                got = lm.run(fn, (d,))
                if got != want:
                    bad.append('%s(%d), word %X = %d (want %d)' % (fn, d, live, got, want))
    return bad


def ricochet_keep_run(out, link, sizes):
    """G34, request 132: portBalanceRicochetKeep(slot) in check_custom's LinkMips."""
    need = ('portBalanceRicochetKeep', 'portBalanceLive2', 'portBalanceLive')
    miss = [n for n in need if n not in sizes and n not in link.symbols]
    if miss:
        return ['not in the link: ' + ', '.join(miss)]
    from check_rollback import Image
    from check_custom import LinkMips
    img = Image(out)
    hdr = (ROOT / 'include/semantic/port_balance.h').read_text(encoding='utf-8')
    bit = int(re.search(r'#define TM2_BAL2_RICO_KEEP\s+(0x[0-9A-Fa-f]+)', hdr).group(1), 16)
    every = int(re.search(r'#define TM2_BAL2_ALL\s+(0x[0-9A-Fa-f]+)', hdr).group(1), 16)
    bad = [] if every & bit else ['TM2_BAL2_ALL lacks TM2_BAL2_RICO_KEEP']
    sym = lambda n: link.symbols[n]['address']
    for slot in (-1, 0, 1, 9, 31, 63):
        for live2 in (bit, 0, 0xFFFFFFFF & ~bit, 0xFFFFFFFF):
            lm = LinkMips(img, {})
            lm.m.wr(sym('portBalanceLive2'), 4, live2)
            lm.m.wr(sym('portBalanceLive'), 4, 0xFFFFFFFF)
            got = lm.run('portBalanceRicochetKeep', (slot & 0xFFFFFFFF,))
            want = 1 if slot < 0 and live2 & bit else 0
            if got != want:
                bad.append('portBalanceRicochetKeep(%d), word 2 %X = %d (want %d)' % (slot, live2, got, want))
    return bad


def pc_rules_run(out, link, sizes):
    """G37, request 142: the PC rules' port functions in check_custom's LinkMips (timerGetFrameTicks and gameGetLevel
    stubbed): portBalancePCNum for every `what` (the bit alone, every other bit, clear), the latch, portBalancePCBlend
    and portBalancePCBlendAngle (k by p, the minimum step, a large difference, 3, 5 and 8 ticks, never past the
    target; the angle the short way round, request 148), portBalanceRicochetPower, portBalancePCLeapPick /
    Ends and portBalanceGunLife."""
    need = ('portBalancePCNum', 'portBalancePCAiFire', 'portBalancePCBlend', 'portBalancePCBlendK',
            'portBalancePCBlendAngle', 'portBalancePCStep',
            'portBalanceRicochetPower', 'portBalancePCLeapPick', 'portBalancePCLeapEnds', 'portBalanceGunLife',
            'portBalanceLatch', 'portBalancePC', 'portBalancePCLive', 'portBalancePCShield', 'portBalancePCShieldLive',
            'portBalanceLive')
    miss = [n for n in need if n not in sizes and n not in link.symbols]
    if miss:
        return ['not in the link: ' + ', '.join(miss)]
    from check_rollback import Image
    from check_custom import LinkMips
    img = Image(out)
    hdr = (ROOT / 'include/semantic/port_balance.h').read_text(encoding='utf-8')
    num = lambda n: int(re.search(r'#define %s\s+(0x[0-9A-Fa-f]+|\d+)' % n, hdr).group(1), 0)
    bit = {n: num('TM2_BALPC_' + n) for n in ('PHYSICS', 'FIRES', 'RICOCHET', 'WARTHOG', 'SHIELD', 'ARCS', 'LEAP',
                                             'GUNS', 'TORNADO', 'FLAME', 'COFFIN', 'INVIS', 'NAPALM', 'AI_FIRE',
                                             'AI_DOUSE')}
    bad = []
    if num('TM2_BALPC_ALL') != sum(bit.values()) - bit['PHYSICS']:
        bad.append('TM2_BALPC_ALL is not bits 1..14')
    sym = lambda n: link.symbols[n]['address']
    s32 = lambda v: v - (1 << 32) if v & 0x80000000 else v
    ticks, level = [3], [7]
    stubs = {'timerGetFrameTicks': lambda m: ticks[0], 'gameGetLevel': lambda m: level[0]}

    def lm_with(live, word=0, shield=180):
        lm = LinkMips(img, stubs)
        lm.m.wr(sym('portBalancePCLive'), 4, live)
        lm.m.wr(sym('portBalancePC'), 4, word)
        lm.m.wr(sym('portBalancePCShieldLive'), 4, shield)
        lm.m.wr(sym('portBalanceLive'), 4, 0)
        return lm

    # portBalancePCNum: (what, retail, bit, the PC's); the port's word for AI_DELAY
    cases = [('FIRE_AGE', 21, 'FIRES', 7), ('RICO_OWNER', 398, 'RICOCHET', 341), ('SHIELD', 60, 'SHIELD', 222),
             ('LEAP_CONE', 682, 'LEAP', 512), ('LEAP_AGE', 8, 'LEAP', 2), ('TORNADO', 0x53, 'TORNADO', 100),
             ('FLAME', 50, 'FLAME', 60), ('COFFIN_LIFE', 100, 'COFFIN', 80), ('COFFIN_SPEED', 0x42, 'COFFIN', 90),
             ('INVIS', 95, 'INVIS', 112), ('INVIS', 25, 'INVIS', 8), ('INVIS', 26, 'INVIS', 9),
             ('INVIS', 120, 'INVIS', 120), ('NAPALM', 7, 'NAPALM', 15), ('AI_DELAY', 50, 'AI_FIRE', 40),
             ('DOUSE', 120, 'AI_DOUSE', 40), ('DOUSE', 60, 'AI_DOUSE', 20), ('DOUSE', 30, 'AI_DOUSE', 20),
             ('GUN_STEPS', 4, 'GUNS', 8)]
    for what, retail, b, pc in cases:
        w = num('TM2_BALPC_N_' + what)
        mask = bit[b]
        for live, word, on in ((mask, 0, what != 'AI_DELAY'), (0xFFFFFFFF & ~mask, 0, False), (0, 0, False),
                               (0, mask, what == 'AI_DELAY'), (0xFFFFFFFF, 0xFFFFFFFF & ~mask, what != 'AI_DELAY')):
            got = s32(lm_with(live, word, 222).run('portBalancePCNum', (w, retail)))
            want = pc if on else retail
            if got != want:
                bad.append('portBalancePCNum(%s, %d), live %X word %X = %d (want %d)' % (what, retail, live, word,
                                                                                         got, want))
    got = s32(lm_with(0xFFFFFFFF).run('portBalancePCNum', (99, 1234)))
    if got != 1234:
        bad.append('portBalancePCNum(99, 1234) = %d (want 1234)' % got)

    # the latch: the word and the shield (0 -> 180, past 32767 -> 32767)
    for shield, want_s in ((0, 180), (90, 90), (-5, 180), (50000, 32767)):
        lm = LinkMips(img, stubs)
        lm.m.wr(sym('portBalancePC'), 4, 0x5A5A)
        lm.m.wr(sym('portBalancePCShield'), 4, shield & 0xFFFFFFFF)
        lm.run('portBalanceLatch', ())
        live, sl = lm.m.rd(sym('portBalancePCLive'), 4), s32(lm.m.rd(sym('portBalancePCShieldLive'), 4))
        if live != 0x5A5A or sl != want_s:
            bad.append('portBalanceLatch, shield %d: live %X, shield %d (want 5A5A, %d)' % (shield, live, sl, want_s))

    # bit 0: the blend
    def cdiv(a, b):
        q = abs(a) // abs(b)
        return q if (a < 0) == (b < 0) else -q
    ktab = {98: 1, 95: 3, 92: 4, 90: 5, 80: 9, 75: 11, 70: 13, 60: 3, 40: 20}

    def pc_step(value, target, d, k, t):     # PC 0x48CB04
        n = value + cdiv(d * k * t, 100)
        if n == value:
            return value if value == target else value + (1 if d > 0 else -1)
        if value < target:
            return min(n, target)
        return max(n, target)

    def pc_wrap(d):                          # PC 0x48CA54: by 4095s into -2047..2046
        while d >= 2047:
            d -= 4095
        while d < -2047:
            d += 4095
        return d
    outp = 0x801FE000
    for p in (98, 95, 92, 90, 85, 80, 75, 70, 60, 40, 50, 0, 100):
        k = s32(lm_with(bit['PHYSICS']).run('portBalancePCBlendK', (p,)))
        if k != ktab.get(p, 0):
            bad.append('portBalancePCBlendK(%d) = %d (want %d)' % (p, k, ktab.get(p, 0)))
    cases = [(f, v, tg, p, t) for f in ('portBalancePCBlend', 'portBalancePCBlendAngle')
             for v, tg, p, t in ((0, 1000, 90, 3), (1000, 0, 90, 3), (0, 10, 98, 3), (0, -10, 98, 3), (5, 5, 90, 3),
                                 (0, 1000, 40, 5), (0, 1000, 85, 3), (100, 99, 95, 3), (0, 100, 40, 8),
                                 (0, -100, 40, 8), (10, 0, 40, 9), (0, 1000, 92, 3))]
    cases += [('portBalancePCBlend', -2000000, 3000000, 70, 5)]
    cases += [('portBalancePCBlendAngle', v, tg, p, 3) for v, tg, p in (
        (-900, 1500, 90), (900, -1500, 90), (2000, -2000, 40), (-2000, 2000, 40), (0, 2047, 70), (0, -2047, 70),
        (0, 2046, 70), (100, 4200, 80), (-1500, 1500, 98), (1100, -1100, 95))]
    for fn, value, target, p, t in cases:
        ticks[0] = t
        for live in (bit['PHYSICS'], 0, 0xFFFFFFFF & ~bit['PHYSICS']):
            lm = lm_with(live)
            lm.m.wr(outp, 4, 0x12345678)
            r = s32(lm.run(fn, (value & 0xFFFFFFFF, target & 0xFFFFFFFF, p, outp)))
            k = ktab.get(p, 0) if live & bit['PHYSICS'] else 0
            if k == 0:
                if r != 0 or lm.m.rd(outp, 4) != 0x12345678:
                    bad.append('%s(%d, %d, %d), live %X: %d (want 0, out untouched)' % (
                        fn, value, target, p, live, r))
                continue
            d = target - value
            if fn == 'portBalancePCBlendAngle':
                d = pc_wrap(d)
            want = pc_step(value, target, d, k, t)
            got = s32(lm.m.rd(outp, 4))
            if r != 1 or got != want:
                bad.append('%s(%d, %d, %d) at %d ticks = %d, %d (want 1, %d)' % (
                    fn, value, target, p, t, r, got, want))
    ticks[0] = 3

    # bit 2: the ricochet's power
    for life in (400, 399, 380, 341, 200, 1, 0):
        for live in (bit['RICOCHET'], 0):
            got = s32(lm_with(live).run('portBalanceRicochetPower', (life,)))
            want = max(15, (400 - life) * 30 // 400) if live else max(7, (400 - life) // 20)
            if got != want:
                bad.append('portBalanceRicochetPower(%d), live %X = %d (want %d)' % (life, live, got, want))

    # bit 6: Hong Kong's pick and the contact byte
    posp = 0x801FE010
    for lvl, pos, live, want in ((8, (0, 0, 500), bit['LEAP'], 0), (8, (0, 0, 1065), bit['LEAP'], 1),
                                 (8, (3200, -3200, 0), bit['LEAP'], 0), (8, (3201, 0, 0), bit['LEAP'], 1),
                                 (8, (0, -3201, 0), bit['LEAP'], 1), (8, (0, 0, 1064), bit['LEAP'], 0),
                                 (7, (0, 0, 0), bit['LEAP'], 1), (8, (0, 0, 0), 0, 1),
                                 (8, (0, 0, 0), 0xFFFFFFFF & ~bit['LEAP'], 1)):
        level[0] = lvl
        lm = lm_with(live)
        for i, v in enumerate(pos):
            lm.m.wr(posp + 4 * i, 4, v & 0xFFFFFFFF)
        got = s32(lm.run('portBalancePCLeapPick', (posp,)))
        if got != want:
            bad.append('portBalancePCLeapPick(%s) level %d, live %X = %d (want %d)' % (pos, lvl, live, got, want))
    level[0] = 7
    for c in (0, 1, 2, 3):
        for live in (bit['LEAP'], 0):
            got = s32(lm_with(live).run('portBalancePCLeapEnds', (c,)))
            want = int(c >= 2) if live else int(c != 0)
            if got != want:
                bad.append('portBalancePCLeapEnds(%d), live %X = %d (want %d)' % (c, live, got, want))

    # bit 7 (and Vanilla Plus bit 9): the bullets' life
    hb = (ROOT / 'include/semantic/port_balance.h').read_text(encoding='utf-8')
    range9 = int(re.search(r'#define TM2_BAL_GUN_RANGE\s+(0x[0-9A-Fa-f]+)', hb).group(1), 16)
    for life in (12, 15):
        for live, v9, want in ((bit['GUNS'], 0, {12: 15, 15: 20}[life]), (0, range9, {12: 15, 15: 19}[life]),
                               (bit['GUNS'], range9, {12: 15, 15: 20}[life]), (0, 0, life)):
            lm = lm_with(live)
            lm.m.wr(sym('portBalanceLive'), 4, v9)
            got = s32(lm.run('portBalanceGunLife', (life,)))
            if got != want:
                bad.append('portBalanceGunLife(%d), PC %X, word %X = %d (want %d)' % (life, live, v9, got, want))
    return bad


def ai_burns_run(out, link, sizes):
    """G33, request 131: portBalanceAiBurns(type, flag) in check_custom's LinkMips."""
    need = ('portBalanceAiBurns', 'portBalanceLive2', 'portBalanceLive')
    miss = [n for n in need if n not in sizes and n not in link.symbols]
    if miss:
        return ['not in the link: ' + ', '.join(miss)]
    from check_rollback import Image
    from check_custom import LinkMips
    img = Image(out)
    hdr = (ROOT / 'include/semantic/port_balance.h').read_text(encoding='utf-8')
    bit = int(re.search(r'#define TM2_BAL2_AI_LAVA\s+(0x[0-9A-Fa-f]+)', hdr).group(1), 16)
    every = int(re.search(r'#define TM2_BAL2_ALL\s+(0x[0-9A-Fa-f]+)', hdr).group(1), 16)
    bad = [] if every & bit else ['TM2_BAL2_ALL lacks TM2_BAL2_AI_LAVA']
    sym = lambda n: link.symbols[n]['address']
    for typ in (0x10, 0x30, 0x70, 0xD0, 0xE0, 0xF0):
        for flag in (0, 1):
            for live2 in (bit, 0, 0xFFFFFFFF & ~bit, 0xFFFFFFFF):
                lm = LinkMips(img, {})
                lm.m.wr(sym('portBalanceLive2'), 4, live2)
                lm.m.wr(sym('portBalanceLive'), 4, 0xFFFFFFFF)
                got = lm.run('portBalanceAiBurns', (typ, flag))
                want = 1 if live2 & bit else (0 if typ == 0xE0 else flag)
                if got != want:
                    bad.append('portBalanceAiBurns(%02X, %d), word 2 %X = %d (want %d)' % (typ, flag, live2, got, want))
    return bad


def swoop_hit_run(out, link, sizes):
    """G31, request 125: portBalanceSwoopHit in check_custom's LinkMips on a made-up hdpQueryPoint result (+0 the
    hit word, +0x0A the volume's id)."""
    need = ('portBalanceSwoopHit', 'portBalanceLive2', 'portBalanceLive')
    miss = [n for n in need if n not in sizes and n not in link.symbols]
    if miss:
        return ['not in the link: ' + ', '.join(miss)]
    from check_rollback import Image
    from check_custom import LinkMips
    img = Image(out)
    hdr = (ROOT / 'include/semantic/port_balance.h').read_text(encoding='utf-8')
    bit = int(re.search(r'#define TM2_BAL2_SWOOP_PASS\s+(0x[0-9A-Fa-f]+)', hdr).group(1), 16)
    every = int(re.search(r'#define TM2_BAL2_ALL\s+(0x[0-9A-Fa-f]+)', hdr).group(1), 16)
    if not every & bit:
        return ['TM2_BAL2_ALL lacks TM2_BAL2_SWOOP_PASS']
    sym = lambda n: link.symbols[n]['address']
    res = 0x80A60000
    bad = []
    for kind in (400, 401, 404, 440, 441, 459, 480, 481, 500, 667, 3, -1):
        for word in (1, 0):
            for live2 in (bit, 0, 0xFFFFFFFF & ~bit, 0xFFFFFFFF):
                lm = LinkMips(img, {})
                lm.m.wr(sym('portBalanceLive2'), 4, live2)
                lm.m.wr(sym('portBalanceLive'), 4, 0xFFFFFFFF)
                lm.m.wr(res, 4, word)
                lm.m.wr(res + 8, 2, 0xFFFF)
                lm.m.wr(res + 0xA, 2, kind & 0xFFFF)
                got = lm.run('portBalanceSwoopHit', (res,))
                want = 0 if (live2 & bit) and 401 <= kind <= 480 else word
                if got != want:
                    bad.append('portBalanceSwoopHit(hit %d, kind %d), word 2 %X = %d (want %d)' % (
                        word, kind, live2, got, want))
    return bad


def pickup_pass_run(out, link, sizes):
    """G30, request 124: portBalancePickupPass, then weaponRicochetUpdate in check_custom's LinkMips on a made-up
    line along x (shot 0 alive, the others dead; hdpCollideObject, the matrix, the move, the reflection, the ground,
    the sounds and effects stubbed): a wall at x >= 1000 (normal +x, depth x - 1000) and a box of `kind` at
    960..999 beside it. The bomb starts at 800 heading +x at 100 a tick."""
    need = ('portBalancePickupPass', 'portBalanceLive2', 'portBalanceLive', 'weaponRicochetPool',
            'weaponRicochetUpdate')
    miss = [n for n in need if n not in sizes and n not in link.symbols]
    if miss:
        return ['not in the link: ' + ', '.join(miss)]
    from check_rollback import Image
    from check_custom import LinkMips
    img = Image(out)
    hdr = (ROOT / 'include/semantic/port_balance.h').read_text(encoding='utf-8')
    bit = int(re.search(r'#define TM2_BAL2_PICKUP_PASS\s+(0x[0-9A-Fa-f]+)', hdr).group(1), 16)
    every = int(re.search(r'#define TM2_BAL_ALL\s+(0x[0-9A-Fa-f]+)', hdr).group(1), 16)
    sym = lambda n: link.symbols[n]['address']
    s32 = lambda v: v - (1 << 32) if v & 0x80000000 else v
    bad = []
    for kind in (400, 401, 404, 440, 441, 459, 480, 481, 500, 667, 0, -1):
        for live2 in (bit, 0, 0xFFFFFFFF & ~bit, 0xFFFFFFFF):
            lm = LinkMips(img, {})
            lm.m.wr(sym('portBalanceLive2'), 4, live2)
            lm.m.wr(sym('portBalanceLive'), 4, 0xFFFFFFFF)
            got = lm.run('portBalancePickupPass', (kind,))
            want = 1 if (live2 & bit) and 401 <= kind <= 480 else 0
            if got != want:
                bad.append('portBalancePickupPass(%d), word 2 %X = %d (want %d)' % (kind, live2, got, want))
    report = json.loads((out / 'report.json').read_text(encoding='utf-8'))
    cars = [d.split('=', 1) for d in (report.get('port_variant') or {}).get('port_defines') or []]
    cars = [int(d[1]) for d in cars if d[0] == 'TM2_PORT_CARS' and len(d) == 2]
    per = re.search(r'#define TM2_MAX_RICOCHETS \((\d+) \* TM2_PORT_CARS\)',
                    (ROOT / 'include/semantic/players.h').read_text(encoding='utf-8'))
    n_shots = int(per.group(1)) * cars[0] if cars else 10     # players.h: 4 N since request 132
    pool = sym('weaponRicochetPool')
    shot = pool + 4 * n_shots
    obj, actors = 0x80A40000, 0x80A50000

    def ricochet(kind, live2, live, ticks=30):
        xs = []

        def collide(m):
            x, h = s32(m.rd(obj + 0xA8, 4)), m.r[5]
            for k in range(0, 0x24, 4):
                m.wr(h + k, 4, 0)
            if x >= 1000:
                m.wr(h + 4, 4, 1)
                m.wr(h + 8, 4, 4096)
                m.wr(h + 0x14, 4, x - 1000)
                m.wr(h + 0x22, 2, 3)            # a wall of the level
            elif 960 <= x < 1000:
                m.wr(h + 4, 4, 1)
                m.wr(h + 8, 4, -4096 & 0xFFFFFFFF)
                m.wr(h + 0x14, 4, 10)
                m.wr(h + 0x22, 2, kind & 0xFFFF)

        def move(m):                            # mathMulTransVec(matrix, offset, vel): along the heading
            rot = m.rd(obj + 0xA4, 2) & 4095
            m.wr(m.r[6], 4, (100 if rot < 1024 or rot >= 3072 else -100) & 0xFFFFFFFF)
            m.wr(m.r[6] + 4, 4, 0)
            m.wr(m.r[6] + 8, 4, 0)

        def reflect(m):                         # mathReflectHeading(vel, normal, &rot[2]): head-on
            m.wr(m.r[4], 4, (-s32(m.rd(m.r[4], 4))) & 0xFFFFFFFF)
            m.wr(m.r[6], 2, (m.rd(m.r[6], 2) + 2048) & 4095)

        def copy(m):
            for k in range(m.r[6]):
                m.wr(m.r[4] + k, 1, m.rd(m.r[5] + k, 1))
        stubs = {'hdpCollideObject': collide, 'mathMulTransVec': move, 'mathReflectHeading': reflect,
                 'memcpy': copy, 'RotMatrixYXZ': lambda m: 0, 'worldGroundHeightAt': lambda m: -16 & 0xFFFFFFFF,
                 'mathBlendValue': lambda m: m.r[5], 'humanCarCount': lambda m: 0, 'aiCarCount': lambda m: 0,
                 'targetActorsGet': lambda m: actors, 'lightFlickerStart': lambda m: 0,
                 'fxExplosion24': lambda m: 0, 'targetDamage': lambda m: 0, 'viewGetSplitMode': lambda m: 0,
                 'soundLocateForView0': lambda m: 0, 'soundLocateForView': lambda m: 0, 'PadChkMtap': lambda m: 0,
                 'soundGetListenerPan': lambda m: 0, 'soundPlayVariantEx': lambda m: 0,
                 'soundIsActive': lambda m: 0, 'soundStop': lambda m: 0}
        lm = LinkMips(img, stubs)
        m = lm.m
        for k in range(0, 52 * n_shots, 4):
            m.wr(pool + k, 4, 0)
        for k in range(0, 0x120, 4):
            m.wr(obj + k, 4, 0)
        for j in range(6):
            m.wr(actors + 60 * j + 4, 2, 0xFFFF)
        m.wr(obj + 8, 4, 1)
        m.wr(obj + 0x118, 4, 60)
        m.wr(obj + 0xA8, 4, 800)
        m.wr(shot + 0x00, 1, 7)
        m.wr(shot + 0x02, 2, 60)                # a computer car's: no scenery damage
        m.wr(shot + 0x04, 2, 400)
        m.wr(shot + 0x0C, 4, 100)
        m.wr(shot + 0x2C, 4, obj)
        m.wr(pool, 4, obj)
        m.wr(sym('portBalanceLive2'), 4, live2)
        m.wr(sym('portBalanceLive'), 4, live)
        for _ in range(ticks):
            lm.run('weaponRicochetUpdate', ())
            xs.append(s32(m.rd(obj + 0xA8, 4)))
        return xs, m.rd(shot + 6, 2)
    for kind, live2, live, escapes in ((404, 0, 0, False), (404, bit, 0, True), (404, 0xFFFFFFFF, every, True),
                                       (404, 0xFFFFFFFF & ~bit, every, False), (459, 0, 0, False),
                                       (459, bit, 0, True), (3, bit, 0, False), (3, 0xFFFFFFFF, every, False)):
        xs, b = ricochet(kind, live2, live)
        if escapes:                             # one bounce off the wall, then away through the box
            ok = b == 1 and xs[-1] < 0 and min(xs) == xs[-1]
        else:                                   # retail's trap (a box that is not a pickup: a wall, so with the
            ok = b >= 20 and all(x >= 960 for x in xs[2:])      # bit too): at the wall every tick to the end
        if not ok:
            bad.append('ricochet, box kind %d, word 2 %X, word 1 %X: %d bounces, x %s (want %s)' % (
                kind, live2, live, b, xs[:8] + ['..', xs[-1]],
                'one bounce off the wall, then away' if escapes else 'trapped at the wall'))
    return bad


def slam_lock_run(out, link, sizes):
    """G16, request 91 item 2: portBalanceLocked in check_custom's LinkMips on made-up records (a human's type at
    +0x90 and slam record pointer at +0x7C8 + 0x48, a computer car's at +0x30 and +0x808 + 0x48)."""
    if 'portBalanceLocked' not in sizes or 'portBalanceLive' not in link.symbols:
        return ['portBalanceLocked or portBalanceLive not in the link']
    from check_rollback import Image
    from check_custom import LinkMips
    img = Image(out)
    hdr = (ROOT / 'include/semantic/port_balance.h').read_text(encoding='utf-8')
    bit = lambda n: int(re.search(r'#define %s\s+(0x[0-9A-Fa-f]+)' % n, hdr).group(1), 16)
    slam, twister = bit('TM2_BAL_SLAM_LOCK'), bit('TM2_BAL_TWISTER_LOCK')
    car, rec = 0x80A40000, 0x80A41000
    bad = []
    for human, type_at, slam_at in ((1, 0x90, 0x7C8 + 0x48), (0, 0x30, 0x808 + 0x48)):
        for typ, live, has, active, want in ((0xC0, slam, 1, 1, 1), (0xC0, slam, 1, 0, 0), (0xC0, slam, 0, 1, 0),
                                             (0xC0, twister, 1, 1, 0), (0x30, slam, 1, 1, 0),
                                             (0xC0, slam | twister, 1, 1, 1)):
            lm = LinkMips(img, {})
            m = lm.m
            for k in range(0, 0x900, 4):
                m.wr(car + k, 4, 0)
            for k in range(0, 0x14, 4):
                m.wr(rec + k, 4, 0)
            m.wr(car + type_at, 4, typ)
            m.wr(car + slam_at, 4, rec if has else 0)
            m.wr(rec, 1, active)
            m.wr(link.symbols['portBalanceLive']['address'], 4, live)
            got = lm.run('portBalanceLocked', (car, human))
            if got != want:
                bad.append('portBalanceLocked(%s, type %02X, bits %X, record %s, active %d) = %d (want %d)' % (
                    'human' if human else 'AI', typ, live, 'yes' if has else 'none', active, got, want))
    return bad


def car_stats_run(out, link, sizes):
    """G23: carStatsLoad in check_custom's LinkMips (every function of the link; the frame timers stubbed to 60):
    Hammerhead with portBalance bit 24 set and clear, Outlaw 2 with it set."""
    if 'carStatsLoad' not in sizes or 'portBalance' not in link.symbols or 'portBalanceLive' not in link.symbols:
        return ['carStatsLoad or portBalance not in the link']
    from check_rollback import Image
    from check_custom import LinkMips
    img = Image(out)
    stubs = {n: (lambda m: 60) for n in ('timerGetFrameTicks', 'timerGetFrameRate', 'sub_8015531C', 'sub_8015532C')}
    stats = 0x80A40000
    hdr = (ROOT / 'include/semantic/port_balance.h').read_text(encoding='utf-8')
    bit = int(re.search(r'#define TM2_BAL_HH_MOVE\s+(0x[0-9A-Fa-f]+)', hdr).group(1), 16)
    bad = []
    for typ, word, live, want in ((0x20, bit, 0, (2, 60)), (0x20, 0, bit, (1, 25)), (0x30, bit, 0, (3, 103))):
        lm = LinkMips(img, stubs)
        m = lm.m
        for k in range(0, 0xE8, 4):
            m.wr(stats + k, 4, 0)
        m.wr(stats + 0x76, 2, 100)      # the speed multiplier (carStatsSetSpeedMult), as a human's
        m.wr(stats + 0x78, 2, 100)
        m.wr(link.symbols['portBalance']['address'], 4, word)
        m.wr(link.symbols['portBalanceLive']['address'], 4, live)
        lm.run('carStatsLoad', (stats, typ))
        brake, slide = m.rd(stats + 0x5C, 2), m.rd(stats + 0x56, 2)
        accel, decel = m.rd(stats + 0xAC, 4), m.rd(stats + 0xCC, 4)
        if (brake, slide) != want or decel != accel * brake:
            bad.append('type %02X portBalance %X live %X: brakes %d slide %d, braking %d (accel %d) (want %d %d, '
                       'accel x brakes)' % (typ, word, live, brake, slide, decel, accel, want[0], want[1]))
    return bad


def pickup_run(out, link, sizes):
    """G22: portBalancePickupSlot on a made-up level model and slot table in check_custom's FarMips."""
    bad = []
    need = ('portBalancePickupSlot', 'csGetRoot')
    syms = ('csRootObject', 'pickupSlots', 'pickupObjects', 'pickupRegisteredCount', 'portBalanceLive')
    if any(n not in sizes for n in need) or any(n not in link.symbols for n in syms):
        return ['portBalancePickupSlot or its storage not in the link']
    from check_rollback import Image
    from check_custom import FarMips, mips_load_port
    fm = FarMips(Image(out))
    m = fm.m
    mips_load_port(m, link)       # the switch's jump table in .port_rodata
    sym = lambda n: link.symbols[n]['address']
    base = 0x80A40000
    obj, root, sel, whole = base + 0x3000, base + 0x100, base + 0x200, base + 0x300
    pk = [base + 0x400 + 0x40 * i for i in range(6)]

    def group(addr, kids, nid=0, idx=0):
        m.fill(addr, bytes(24 + 4 * len(kids)))
        m.wr(addr, 1, 1)
        m.wr(addr + 2, 2, nid)
        m.wr(addr + 20, 1, len(kids))
        m.wr(addr + 22, 2, idx)
        for i, k in enumerate(kids):
            m.wr(addr + 24 + 4 * i, 4, k)
    m.fill(obj, bytes(0x120))
    m.wr(obj + 284, 4, root)
    m.wr(sym('csRootObject'), 4, obj)
    group(whole, [])
    ids = [401, 402, 403, 404, 417, 405]
    shown = [0, 1, 0, 0, 0, 0]          # slot 1 on the map
    active = [0, 0, 0, 1, 0, 0]         # slot 3 still active (taken but its slot not cleared: not counted)
    for i in range(6):
        if i == 5:          # a kind-4 pickup node: id +2, visible count +18, index +16
            m.fill(pk[i], bytes(24))
            m.wr(pk[i], 1, 4)
            m.wr(pk[i] + 2, 2, ids[i])
            m.wr(pk[i] + 16, 2, i)
            m.wr(pk[i] + 18, 1, shown[i])
        else:
            group(pk[i], [whole] if shown[i] else [], ids[i], i)
            m.wr(pk[i] + 20, 1, shown[i])
    # the select: child 0 the whole object, child 1 pickup 2 (shown only after the select switches)
    m.fill(sel, bytes(24))
    m.wr(sel, 1, 9)
    m.wr(sel + 6, 1, 2)
    m.wr(sel + 7, 1, 0)
    m.wr(sel + 16, 4, whole)
    m.wr(sel + 20, 4, pk[2])
    group(root, [pk[0], pk[1], sel, pk[3], pk[4], pk[5]])
    for i in range(6):
        a = sym('pickupSlots') + 16 * i
        m.wr(a, 2, ids[i])
        m.wr(a + 2, 2, active[i])
        m.wr(sym('pickupObjects') + 4 * i, 4, pk[i])
    m.wr(sym('pickupRegisteredCount'), 4, 6)
    before = dict(m.mem)

    def call(r):
        m.writes.clear()
        v = fm.run('portBalancePickupSlot', (r,))
        stray = [a for a in m.writes if not 0x801F0000 <= a < 0x801FF000]
        if stray:
            bad.append('portBalancePickupSlot(%d) wrote %d bytes outside its stack (first %08X)' % (r, len(stray),
                                                                                                 min(stray)))
        return v - (1 << 32) if v & 0x80000000 else v
    for live, want in ((0x800000, [0, 4, 5]), (0, None)):
        m.wr(sym('portBalanceLive'), 4, live)
        for r in range(40):
            got = call(r)
            exp = want[r % len(want)] if want else r % 6
            if got != exp:
                bad.append('bit %s, r %d: slot %d (want %d)' % ('set' if live else 'clear', r, got, exp))
                break
    m.wr(sym('portBalanceLive'), 4, 0x800000)
    m.wr(sel + 7, 1, 1)                 # the target blown up: its pickup can show
    for r in range(12):
        if call(r) != [0, 2, 4, 5][r % 4]:
            bad.append('select switched, r %d: slot %d (want %d)' % (r, call(r), [0, 2, 4, 5][r % 4]))
            break
    for i in (0, 2, 4, 5):              # every taken one back on the map: nothing to bring back
        m.wr(pk[i] + (18 if i == 5 else 20), 1, 1)
    if call(7) != -1:
        bad.append('nothing taken: slot %d (want -1)' % call(7))
    return bad


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('out', help='port variant link directory (build_source_only.py --output)')
    ap.add_argument('--expect-functions', action='store_true',
                    help='also compare the functions the port defines changed with EXPECTED')
    ap.add_argument('--negative-control', action='store_true',
                    help='run the checks on a build without %s (they must fail)' % DEFINE)
    a = ap.parse_args()
    out = Path(a.out) if Path(a.out).is_absolute() else ROOT / a.out
    report = json.loads((out / 'report.json').read_text(encoding='utf-8'))
    pv = report.get('port_variant') or {}
    names = {d.split('=')[0] for d in pv.get('port_defines') or []}
    defined = DEFINE in names
    if not defined and not a.negative_control:
        print('%s was built without %s (port defines %s): nothing to check; use --negative-control'
              % (a.out, DEFINE, sorted(names)))
        sys.exit(1)
    if not defined:
        print('note: no %s: the checks must fail (negative control)' % DEFINE)
        ok = not check(out, defined=False)
        print('CHECK BALANCE NEGATIVE CONTROL %s' % ('OK' if ok else 'FAILED'))
        sys.exit(0 if ok else 1)
    ok = check(out)
    if a.expect_functions:
        changed = {s['symbol'] for s in pv.get('changed_sections', []) if s.get('port_changed') and s['code']}
        others = sorted(names - {DEFINE})
        missing, extra = EXPECTED - changed, changed - EXPECTED
        if others:          # with TM2_PORT_CAR_SPECIALS the bodies are weaponHomingLeapUpdateOne / ...TornadoUpdateOne
            missing -= set(BODIES)
        good = not missing and (not extra or bool(others))
        print('4. port_changed functions: %d (expected %d)%s; missing %s; extra %s -> %s' % (
            len(changed), len(EXPECTED), ' with other port defines' if others else '', sorted(missing),
            sorted(extra) if not others else '%d (other defines)' % len(extra), 'ok' if good else 'FAIL'))
        ok = ok and good
    print('CHECK BALANCE %s' % ('OK' if ok else 'FAILED'))
    sys.exit(0 if ok else 1)


if __name__ == '__main__':
    main()
