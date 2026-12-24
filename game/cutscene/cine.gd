class_name Cine extends RefCounted
## One scene as data: shots (camera splines) and cues (callables) on a single clock in seconds. The Director plays it; nothing in here waits.
##   var c := Cine.new("opening", 80.0)
##   c.shot(0.0, {"k": [[pos, look, fov], [pos, look, fov]], "focus": 4.0, "blur": 0.08, "hand": 0.3, "env": env, "sets": [node]})
##   c.at(3.0, func() -> void: ...); c.say(3.0, "n01"); c.fade(0.0, 1.0, 0.0); c.done = func(skipped: bool) -> void: ...
## Camera key = [position, look point, vertical fov, roll in degrees, absolute time]; the last three are optional. Position and look point may be Callables (evaluated every frame).
var name := ""; var length := 1.0; var shots: Array[Shot] = []; var cues: Array = []; var _n := 0; var done := Callable(); var state_after: int = 3 ## Game.State.PLAYING
var music := ""; var music_at := 0.0; var music_from := 0.0; var skippable := true; var letterbox := true; var fade_in_after_skip := 0.7; var tick := Callable() ## tick(T, d) every frame before the camera
class Shot:
	var t0 := 0.0; var t1 := 0.0; var keys: Array = []; var ease_ := 1.0; var hand := 0.25; var focus: Variant = null; var blur := 0.0; var env: Environment = null; var xfade := 0.0; var sets: Array = []; var world := false; var begin := Callable(); var over := 0.0; var seed_ := 0.0; var near := 0.05; var exposure := 1.0
	## Position in the move 0..1. `over` = seconds the shot keeps living under the next one's crossfade.
	func u(t: float) -> float:
		var x := clampf((t - t0) / maxf(t1 + over - t0, 0.001), 0.0, 1.0); return lerpf(x, x * x * x * (x * (x * 6.0 - 15.0) + 10.0) if ease_ > 1.0 else x * x * (3.0 - 2.0 * x), minf(ease_, 1.0))
	static func _v(a: Variant) -> Vector3: return a if a is Vector3 else (a as Callable).call()
	static func _cr(a: Vector3, b: Vector3, c: Vector3, d: Vector3, t: float) -> Vector3: return b.cubic_interpolate(c, a, d, t)
	static func _foc(k: Array) -> float: return log(1.0 / tan(deg_to_rad(float(k[2]) if k.size() > 2 else 36.0) * 0.5))
	static func _roll(k: Array) -> float: return float(k[3]) if k.size() > 3 else 0.0
	func eval(t: float) -> Array: ## [Transform3D, fov]
		var n := keys.size(); var p: Vector3; var l: Vector3; var q: float; var r: float
		if n == 1: p = _v(keys[0][0]); l = _v(keys[0][1]); q = _foc(keys[0]); r = _roll(keys[0])
		elif (keys[0] as Array).size() > 4: # keys with absolute times: one continuous move (Hermite, tangents from the neighbours), soft at both ends
			var i := 0
			while i < n - 2 and t >= float(keys[i + 1][4]): i += 1
			var ta := float(keys[i][4]); var tb := float(keys[i + 1][4]); var h := maxf(0.001, tb - ta); var x := clampf((t - ta) / h, 0.0, 1.0); var x2 := x * x; var x3 := x2 * x; var e0 := (1.0 - ease_) if i == 0 else 1.0; var e1 := (1.0 - ease_) if i == n - 2 else 1.0
			var A: Array = keys[i]; var B: Array = keys[i + 1]; var P: Array = keys[maxi(i - 1, 0)]; var N: Array = keys[mini(i + 2, n - 1)]; var ka := h / maxf(0.001, tb - float(P[4])) * e0; var kb := h / maxf(0.001, float(N[4]) - ta) * e1
			var c := [2.0 * x3 - 3.0 * x2 + 1.0, x3 - 2.0 * x2 + x, 3.0 * x2 - 2.0 * x3, x3 - x2]
			var a0 := _v(A[0]); var b0 := _v(B[0]); var a1 := _v(A[1]); var b1 := _v(B[1])
			p = a0 * c[0] + (b0 - _v(P[0])) * ka * c[1] + b0 * c[2] + (_v(N[0]) - a0) * kb * c[3]; l = a1 * c[0] + (b1 - _v(P[1])) * ka * c[1] + b1 * c[2] + (_v(N[1]) - a1) * kb * c[3]
			q = _foc(A) * c[0] + (_foc(B) - _foc(P)) * ka * c[1] + _foc(B) * c[2] + (_foc(N) - _foc(A)) * kb * c[3]; r = lerpf(_roll(A), _roll(B), x2 * (3.0 - 2.0 * x))
		else:
			var g := u(t) * (n - 1); var i := mini(int(g), n - 2); var f := g - i; var A: Array = keys[i]; var B: Array = keys[i + 1]; p = _v(A[0]); l = _v(A[1])
			if n == 2: p = p.lerp(_v(B[0]), f); l = l.lerp(_v(B[1]), f)
			else: var P: Array = keys[maxi(i - 1, 0)]; var N: Array = keys[mini(i + 2, n - 1)]; p = _cr(_v(P[0]), p, _v(B[0]), _v(N[0]), f); l = _cr(_v(P[1]), l, _v(B[1]), _v(N[1]), f)
			q = lerpf(_foc(A), _foc(B), f); r = lerpf(_roll(A), _roll(B), f)
		var z := (p - l); z = z.normalized() if z.length() > 0.0001 else Vector3.BACK; var up := Vector3.UP if absf(z.y) < 0.995 else Vector3.FORWARD; var xx := up.cross(z).normalized(); var b := Basis(xx, z.cross(xx), z)
		return [Transform3D(b * Basis(Vector3.BACK, deg_to_rad(r)), p), rad_to_deg(2.0 * atan(exp(-q)))]
	func focus_at(t: float, x: Transform3D) -> float: ## metres along the lens axis, <= 0: everything sharp
		if focus == null: return -1.0
		var v: Variant = focus
		if v is Array:
			var a: Array = v; var i := 0
			while i < a.size() - 1 and t >= float(a[i + 1][0]): i += 1
			if i >= a.size() - 1: return _d(a[-1][1], x)
			var f := smoothstep(float(a[i][0]), float(a[i + 1][0]), t); return exp(lerpf(log(maxf(0.05, _d(a[i][1], x))), log(maxf(0.05, _d(a[i + 1][1], x))), f))
		return _d(v, x)
	static func _d(v: Variant, x: Transform3D) -> float: return float(v) if v is float or v is int else maxf(0.05, -(x.affine_inverse() * _v(v)).z)
func _init(n := "", len_ := 1.0) -> void: name = n; length = len_
func shot(t: float, o: Dictionary) -> Shot:
	var s := Shot.new(); s.t0 = t; s.t1 = length; s.keys = o.get("k", []); s.ease_ = o.get("ease", 1.0); s.hand = o.get("hand", 0.25); s.focus = o.get("focus"); s.blur = o.get("blur", 0.06); s.env = o.get("env"); s.xfade = o.get("xfade", 0.0); s.sets = o.get("sets", []); s.world = o.get("world", s.sets.is_empty()); s.begin = o.get("begin", Callable()); s.near = o.get("near", 0.05); s.exposure = o.get("exposure", 1.0); s.seed_ = t * 13.7
	if not shots.is_empty(): shots[-1].t1 = t; shots[-1].over = s.xfade
	shots.append(s); return s
func at(t: float, c: Callable) -> void: cues.append([t, _n, c]); _n += 1
## Seconds until the last word is spoken; the files ring on in the reverb, the subtitle should not.
const SPOKEN := {"n01": 4.76, "n02": 10.2, "n03": 11.28, "n04": 7.48, "n05": 5.7, "n06": 7.17, "n07": 5.96, "b01": 4.7, "b02": 10.51, "b03": 3.69, "b04": 8.51, "b05": 6.74, "b30": 6.39, "b31": 8.46, "e01": 3.79, "e02": 4.83, "e03": 7.77, "s06": 6.87}
func say(t: float, id: String, from: Node3D = null, tail := 0.7) -> void: at(t, func() -> void: Voice.say(id, from, float(SPOKEN[id]) - Voice.dur(id) + tail if SPOKEN.has(id) else tail))
func sfx(t: float, key: String, pos: Variant = null, db := 0.0, pitch := 1.0) -> void:
	at(t, func() -> void: if pos == null: Sfx.play(key, db, pitch) else: Sfx.play_at(key, Shot._v(pos), db, pitch))
func fade(t: float, alpha: float, time: float, c := Color.BLACK) -> void: at(t, func() -> void: Events.fade.emit(alpha, time, c))
func ready() -> void: cues.sort_custom(func(a: Array, b: Array) -> bool: return a[0] < b[0] if a[0] != b[0] else a[1] < b[1])
func shot_at(t: float) -> int:
	var i := shots.size() - 1
	while i > 0 and t < shots[i].t0: i -= 1
	return i
