class_name BossMoves extends RefCounted
## Valzein's move list: pure data. Timing (hit windows, tracking, combo points) always comes from the clip event sheets; this file only says what a blow is worth,
## from how far it is meant to land, and how the blows are strung together.
##   d damage, p poise damage, s stamina drained from a guard, f flags: h heavy, l launches (knock-down), p can be parried
##   gap  distance (m) between him and you at which the blade really lands; root motion is stretched or shortened towards it
##   rs   [min, max] stretch of the clip's root motion      lead  seconds of your running he aims ahead
##   pace fixed clip speed: the two fastest answers to hugging never speed up with his temper, a tell must stay readable
##   open the same, but only when the clip opens a string: standing still he must announce it longer than in the flow of a combo
##   aim  per blow: he turns this many degrees to HIS LEFT of you, because the cut lands on his right side (measured with tests/boss_geo)
const M := {
	"a_sweep_r": {"d": 32.0, "p": 50.0, "s": 40.0, "f": "hp", "gap": 3.1, "rs": [0.35, 1.8], "lead": 0.0, "aim": [0.0]},
	"a_sweep_l": {"d": 30.0, "p": 46.0, "s": 36.0, "f": "hp", "gap": 3.0, "rs": [0.35, 1.7], "lead": 0.0, "aim": [-6.0], "open": 0.88},
	"a_slam": {"d": 42.0, "p": 90.0, "s": 60.0, "f": "hl", "gap": 3.6, "rs": [0.3, 1.8], "lead": 0.0, "aim": [0.0]},
	"a_thrust": {"d": 38.0, "p": 60.0, "s": 46.0, "f": "hp", "gap": 3.4, "rs": [0.15, 1.35], "lead": 0.12, "aim": [2.0]},
	"a_spin": {"d": 34.0, "p": 60.0, "s": 42.0, "f": "h", "gap": 3.1, "rs": [0.3, 1.6], "lead": 0.0, "aim": [0.0]},
	"a_upper": {"d": 36.0, "p": 70.0, "s": 46.0, "f": "hl", "gap": 2.8, "rs": [0.3, 1.8], "lead": 0.0, "aim": [30.0], "open": 0.92},
	"a_leap": {"d": 44.0, "p": 90.0, "s": 62.0, "f": "hl", "gap": 3.5, "rs": [0.2, 1.4], "lead": 0.22, "aim": [0.0]},
	"a_stomp": {"d": 22.0, "p": 50.0, "s": 30.0, "f": "h", "gap": 1.8, "rs": [1.0, 1.0], "lead": 0.0, "aim": [10.0], "pace": 0.69},
	"a_wings": {"d": 28.0, "p": 80.0, "s": 46.0, "f": "hl", "gap": 3.0, "rs": [0.0, 1.0], "lead": 0.0, "aim": [0.0]},
	"a_back": {"d": 26.0, "p": 40.0, "s": 32.0, "f": "p", "gap": 3.0, "rs": [1.0, 1.0], "lead": 0.0, "aim": [0.0], "pace": 0.76},
	"b_flurry": {"d": 25.0, "p": 40.0, "s": 25.0, "f": "p", "gap": 3.0, "rs": [0.05, 2.1], "lead": 0.1, "aim": [0.0, -30.0, 0.0, 30.0, 0.0]},
	"b_spin2": {"d": 32.0, "p": 60.0, "s": 38.0, "f": "h", "gap": 3.0, "rs": [0.25, 1.9], "lead": 0.05, "aim": [0.0, 10.0]},
	"b_dash_1": {"d": 32.0, "p": 50.0, "s": 34.0, "f": "p", "gap": 3.1, "rs": [0.2, 1.0], "lead": 0.12, "aim": [0.0]},
	"b_dash_2": {"d": 32.0, "p": 50.0, "s": 34.0, "f": "p", "gap": 2.7, "rs": [0.2, 1.0], "lead": 0.12, "aim": [-18.0]},
	"b_dash_3": {"d": 38.0, "p": 80.0, "s": 46.0, "f": "hl", "gap": 3.1, "rs": [0.2, 1.0], "lead": 0.12, "aim": [0.0]},
	"b_dive": {"d": 46.0, "p": 120.0, "s": 78.0, "f": "hl", "gap": 1.9, "rs": [0.0, 3.2], "lead": 0.2, "aim": [0.0]},
	"b_fissure": {"d": 32.0, "p": 80.0, "s": 50.0, "f": "hl", "gap": 3.0, "rs": [1.0, 1.0], "lead": 0.0, "aim": [0.0]},
	"b_nova": {"d": 32.0, "p": 90.0, "s": 50.0, "f": "hl", "gap": 3.0, "rs": [1.0, 1.0], "lead": 0.0, "aim": []},
}
## Strings in which the next clip starts inside its own wind-up (s), because he is already standing tall.
const LINK := {"a_upper>a_slam": 0.27, "b_dash_2>b_dash_3": 0.045, "a_upper>a_leap": 0.12, "b_dash_1>b_dash_3": 0.128, "a_back>b_dash_3": 0.128, "a_wings>b_dash_3": 0.128, "a_wings>b_dash_1": 0.196, "a_sweep_l>b_dash_3": 0.128, "b_ring>b_dash_1": 0.12}
## Settle time (s) of the pose where the usual quarter of a second would whip his wings or cross his feet (tests/qa_boss --do=meter).
const BLEND := {"a_upper>a_slam": 0.6, "a_sweep_l>a_spin": 0.34, "b_dash_2>b_dash_3": 0.17, "a_back>a_thrust": 0.34, "a_leap>a_sweep_l": 0.32, "a_sweep_r>a_slam": 0.4, "b_spin2>a_slam": 0.4, "a_stomp>b_spin2": 0.36, ">a_sweep_l": 0.36, "a_thrust>b_spin2": 0.32, "b_dash_1>b_spin2": 0.3, "a_wings>a_sweep_r": 0.3, "a_wings>a_thrust": 0.3}
## The clip second at which the visible blade first enters a hero who stands where the blow is meant to land, per blow (measured: tests/qa_boss --do=touch).
const TOUCH := {"a_sweep_r": [1.28], "a_sweep_l": [0.945], "a_slam": [1.98], "a_thrust": [1.33], "a_spin": [1.22], "a_upper": [1.165], "a_leap": [1.9], "a_back": [0.7], "a_stomp": [0.58], "a_wings": [1.78], "b_flurry": [0.97, 1.69, 2.405, 3.25, 4.655], "b_spin2": [1.08, 2.13], "b_dash_1": [0.655], "b_dash_2": [0.54], "b_dash_3": [0.705], "b_dive": [1.31], "b_fissure": [1.4]}
## Hazards that travel on their own: [damage, poise, stamina, launch, kind]
const Z := {"wave": [20.0, 60.0, 36.0, false, &"fire"], "crescent": [24.0, 50.0, 34.0, false, &"fire"], "feather": [15.0, 20.0, 14.0, false, &"fire"], "sword": [16.0, 20.0, 16.0, false, &"spectral"], "rip": [26.0, 70.0, 40.0, true, &"fire"]}

## Openers: sequence, [nearest, farthest] distance, weight, cooldown (s), extra opening granted afterwards (s), phase health above which it stays unused.  "?" branches on where you are.
const P1 := [
	[["a_sweep_r", "a_sweep_l", "?"], [0.0, 5.4], 3.4, 0.0, 0.1, 1.0], [["a_sweep_r", "a_slam"], [0.0, 5.2], 1.3, 9.0, 0.2, 0.75], [["a_sweep_l", "a_slam"], [0.0, 5.0], 1.6, 7.0, 0.2, 1.0],
	[["a_upper", "a_slam"], [0.0, 4.8], 1.3, 9.0, 0.25, 0.9], [["a_upper"], [0.0, 4.8], 1.0, 7.0, 0.0, 1.0],
	[["a_thrust"], [4.6, 10.0], 2.6, 4.5, 0.2, 1.0], [["a_thrust", "a_sweep_l", "?"], [4.6, 9.5], 1.5, 9.0, 0.1, 0.85],
	[["a_leap"], [6.4, 14.5], 2.2, 7.0, 0.25, 1.0], [["a_leap", "a_sweep_l", "a_slam"], [6.4, 13.5], 1.1, 15.0, 0.3, 0.7],
	[["a_wings"], [0.0, 8.0], 0.9, 16.0, 0.5, 0.92], [["a_back"], [0.0, 3.6], 1.0, 8.0, 0.1, 1.0], [["a_back", "a_thrust"], [0.0, 3.6], 0.9, 13.0, 0.25, 0.85], [["a_back", "a_leap"], [0.0, 4.2], 1.2, 16.0, 0.3, 0.8], [["a_spin"], [0.0, 4.6], 0.9, 8.0, 0.2, 1.0]]
const P2 := [
	[["b_flurry"], [0.0, 5.6], 2.6, 10.0, 0.9, 1.0], [["b_dash_1", "b_dash_2", "b_dash_3"], [2.5, 19.0], 2.6, 9.0, 0.75, 1.0], [["b_dash_1", "b_dash_3"], [2.5, 19.0], 1.5, 8.0, 0.6, 1.0],
	[["b_spin2", "?"], [0.0, 6.5], 1.8, 8.0, 0.3, 1.0], [["AIR"], [0.0, 21.0], 2.2, 20.0, 0.4, 0.95], [["b_fissure"], [0.0, 13.0], 2.0, 15.0, 0.2, 0.9], [["b_ring"], [0.0, 20.0], 1.9, 28.0, 0.0, 0.97],
	[["a_sweep_r", "a_sweep_l", "a_spin"], [0.0, 5.4], 2.0, 6.0, 0.35, 1.0], [["a_sweep_l", "a_slam"], [0.0, 5.0], 1.5, 7.0, 0.35, 1.0], [["a_sweep_r", "a_slam"], [0.0, 5.2], 1.1, 9.0, 0.35, 1.0],
	[["a_thrust", "b_spin2"], [4.6, 10.0], 1.7, 9.0, 0.4, 1.0], [["a_leap", "a_wings"], [6.4, 14.5], 1.2, 15.0, 0.4, 1.0], [["a_upper", "a_slam"], [0.0, 4.8], 1.1, 10.0, 0.35, 1.0], [["a_back", "b_dash_3"], [0.0, 4.0], 1.4, 10.0, 0.5, 1.0]]

## The instant of a blow at which the blade crosses his front (clip seconds). Long multi-turn windows connect early in the first turn.
static func contact(h: Array) -> float:
	var a := float(h[0]); var b := float(h[1]); return (a + b) * 0.5 if b - a < 0.55 else a + 0.17
static func touch(clip: String, i: int, h: Array) -> float: var o: Array = TOUCH.get(clip, []); return float(o[i]) if i < o.size() else contact(h)
static var POWER := 1.36 ## one dial for the damage of the whole fight (tests/qa_boss --do=sim)
static func info(who: Combatant, clip: String, fire: bool, k := 1.0) -> HitInfo:
	var m: Dictionary = M.get(clip, M["a_sweep_r"]); var f: String = m.f
	return HitInfo.make(who, {"damage": float(m.d) * k * POWER, "poise": m.p, "stamina": m.s, "heavy": f.contains("h"), "launch": f.contains("l"), "parryable": f.contains("p"), "knockback": 3.2 if f.contains("l") else 1.6, "kind": &"fire" if fire else &"slash"})
static func hazard(who: Combatant, id: String, k := 1.0) -> HitInfo:
	var z: Array = Z[id]; return HitInfo.make(who, {"damage": float(z[0]) * k * POWER, "poise": z[1], "stamina": z[2], "heavy": float(z[1]) >= 50.0, "launch": z[3], "knockback": 2.6 if z[3] else 1.6, "kind": z[4]})
