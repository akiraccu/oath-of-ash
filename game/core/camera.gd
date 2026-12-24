class_name SoulsCamera extends Node3D
## Third-person souls camera: soft follow, orbit, sphere-cast collision, lock-on framing (taller framing for giants), target switching, trauma shake, punch.
var cam: Camera3D; var target: Player; var lock: Combatant
var yaw := 0.0; var pitch := -0.16; var dist := 4.0; var _d := 4.0; var _piv := Vector3.ZERO; var _trauma := 0.0; var _tt := 0.0
var _fov := 55.0; var fov_kick := 0.0; var _punch := Vector3.ZERO; var _punchv := Vector3.ZERO; var _flick := 0.0; var _flick_cd := 0.0; var _lost := 0.0
var cine := false                 ## cutscenes own `cam` while true
var _idle_look := 0.0; var _noise := FastNoiseLite.new(); var _shape := SphereShape3D.new()
func _ready() -> void:
	process_priority = 50; cam = Camera3D.new(); cam.near = 0.06; cam.far = 1500.0; cam.fov = _fov; add_child(cam); cam.make_current(); top_level = true; _noise.frequency = 1.0; _shape.radius = 0.22; Game.cam = self
	Events.shake.connect(func(t: float, o: Vector3) -> void: _trauma = clampf(_trauma + t * (1.0 if o == Vector3.INF else clampf(1.25 - cam.global_position.distance_to(o) / 26.0, 0.0, 1.0)), 0.0, 1.0))
func _unhandled_input(e: InputEvent) -> void:
	if not Game.can_control() or target and not target.auto.is_empty(): return # a scripted hero looks where the script looks
	if e is InputEventMouseMotion:
		var s: float = 0.0022 * float(Settings.v.sens)
		if lock: _flick += e.relative.x
		else: yaw -= e.relative.x * s; pitch = clampf(pitch - e.relative.y * s * (-1.0 if Settings.v.invert_y else 1.0), -1.15, 0.75); _idle_look = 0.0
	if e.is_action_pressed("lock"): toggle_lock()
func toggle_lock() -> void:
	if lock: set_lock(null)
	else:
		var t := find_target(0)
		if t: set_lock(t)
		elif target: _recentre = 0.35
var _recentre := 0.0
func set_lock(t: Combatant) -> void:
	if t == lock: return
	lock = t; _lost = 0.0; _flick = 0.0; _bear = INF; Events.lock_on_changed.emit(t)
	if t == null: _phi = 0.0
	if t: Sfx.play("menu_move", -8.0, 1.3)
func find_target(side: int) -> Combatant: ## side 0 best, -1/+1 = next one to the left/right of the current lock on screen
	var best: Combatant = null; var bs := INF; var f := -cam.global_basis.z; var o := target.global_position + Vector3.UP * 1.4
	for c: Combatant in Combat.actors:
		if c.team == target.team or c.dead or c.invulnerable or c == lock or not c.visible: continue
		var p := c.lock_point(); var to := p - cam.global_position; var d := o.distance_to(p)
		if d > 24.0 or to.normalized().dot(f) < 0.35: continue
		var ray := PhysicsRayQueryParameters3D.create(cam.global_position, p, 1)
		if get_world_3d().direct_space_state.intersect_ray(ray): continue
		var sx := cam.global_basis.x.dot(to.normalized()); var s := absf(sx) * 14.0 + d * 0.6
		if side != 0:
			var cx := cam.global_basis.x.dot((lock.lock_point() - cam.global_position).normalized())
			if signf(sx - cx) != side: continue
			s = absf(sx - cx) * 14.0 + d * 0.25
		if s < bs: bs = s; best = c
	return best
func punch(dir_world: Vector3, k: float) -> void: _punchv += cam.global_basis.inverse() * dir_world * k * float(Settings.v.shake)
func snap() -> void: ## place behind the player instantly
	yaw = target.rotation.y + PI; pitch = -0.14; _tilt = 0.0; _hi = 0.0; _esc = 0.0; _cw = 0.0; _yaw0 = yaw; _phi = 0.0; _lift = 0.0; _wide = 0.0; _bear = INF; _piv = target.global_position + Vector3.UP * HEAD; _head = _piv; _d = dist; _yawt = INF; _punch = Vector3.ZERO; _punchv = Vector3.ZERO; _process(0.0)
const HEAD := 1.58
var _tilt := 0.0; var _hi := 0.0   ## the lens stays above the ground and only looks up after a foe in the air (_hi 0..1), instead of sinking to the floor behind the hero
var _esc := 0.0                    ## 0..1 a wall behind the hero: rise above his shoulders and look down instead of creeping into his neck
var ghosts: Array[RID] = []        ## small stones and the like (world.gd): the lens passes them and they turn to glass
var _yaw0 := 0.0
## Lock-on view. Straight behind the hero his own back hides the man he fights, so the lens swings a little round him (_phi), rises over his shoulder (_lift)
## and steps back when several foes are near (_wide). All of it grows as the foe comes close and fades with distance.
var _phi := 0.0; var _sgn := 1.0; var _sgn_t := 0.0; var _lift := 0.0; var _wide := 0.0; var _crowd := 0.0; var _crowd_t := 0.0; var _bear := INF
## What "forward" on the stick means: straight at the foe while locked on, wherever the lens happens to stand.
func move_yaw() -> float: return _bear if lock and _bear != INF else yaw
func _count_crowd() -> float: ## other foes around the hero, 0..2
	var n := 0
	for t: Combatant in Combat.actors:
		if t != lock and t.team != target.team and not t.dead and t.visible and t.global_position.distance_squared_to(target.global_position) < 64.0: n += 1
	return minf(n, 2.0)
var _head := Vector3.INF; var _yawt := INF; var _side := 0.18; var _faded := 0.0
## Exact response of a first-order follower to a goal that moves in a straight line during the frame. The usual lerp(1 - exp(-k d)) lags by a different
## amount whenever the frame time changes, which reads as a shivering character; this does not, at any (or a varying) frame rate.
static func follow(x: float, g0: float, g1: float, k: float, d: float) -> float:
	if d < 1e-5: return x
	var lag := (g1 - g0) / (d * k); return g1 - lag + (x - g0 + lag) * exp(-k * d)
func _process(d: float) -> void:
	if target == null or not is_instance_valid(target): return
	d = minf(d, 0.05); var real := d / maxf(Engine.time_scale, 0.01)
	if cine: return
	if not is_instance_valid(lock) and lock != null: lock = null; Events.lock_on_changed.emit(null) # freed under our eyes
	elif lock and lock.dead: # the next one, if he is near; a dead boss just lets go
		var was_big := lock.hurt_radius > 1.6; var n := find_target(0) if not was_big else null; set_lock(null)
		if n and n.global_position.distance_to(target.global_position) < 9.0: set_lock(n)
	var tight := 0.0; var big := lock != null and lock.hurt_radius > 1.6; var look := Input.get_vector("look_l", "look_r", "look_u", "look_d", 0.18) if Game.can_control() and target.auto.is_empty() else Vector2.ZERO
	var ps: float = 3.1 * float(Settings.v.pad_sens); _flick_cd -= real; var feet := target.global_position
	if lock:
		_flick *= exp(-5.0 * real); var sw := 0
		if absf(_flick) > 110.0: sw = int(signf(_flick)); _flick = 0.0
		elif absf(look.x) > 0.75: sw = int(signf(look.x))
		if sw != 0 and _flick_cd <= 0.0:
			var n := find_target(sw); _flick_cd = 0.35
			if n: set_lock(n); big = n.hurt_radius > 1.6
		var to := lock.lock_point() - feet; var flat := to.slide(Vector3.UP); var L := flat.length(); _lost = _lost + d if L > 30.0 else 0.0
		if _lost > 1.0: set_lock(null)
		else:
			# yaw: behind the player, facing the foe; lazy when they are on top of each other so that a sidestep does not whip the view
			var near := 1.0 - smoothstep(1.5, 6.0 if not big else 9.0, L); tight = 1.0 - smoothstep(1.6, 3.6, L) if not big else 0.0; _swing(near, big, d)
			if L > 0.15:
				var wy := atan2(-flat.x, -flat.z)
				if L > 0.5 or _bear == INF: _bear = wy
				wy += _phi; var g1 := yaw + wrapf(wy - yaw, -PI, PI); var g0 := g1 + (wrapf(_yawt - wy, -PI, PI) if _yawt != INF else 0.0); yaw = follow(yaw, g0 if absf(g1 - g0) < 0.5 else g1, g1, 9.0 * clampf(L / 2.5, 0.2, 1.0), d); _yawt = wy
			# pitch: a calm look over the shoulder that keeps the horizon in the upper third; tilted up as far as a giant's head needs, down for a foe below
			var top := lock.rig.bone_pos(&"Head") + Vector3.UP * 0.3 * lock.rig.body_scale if lock.rig and lock.rig.ready_ok else lock.lock_point() + Vector3.UP * 0.5; _hi = lerpf(_hi, smoothstep(3.9, 5.2, top.y - feet.y) if big else 0.0, 1.0 - exp(-10.0 * d))
			if _hi > 0.01 and lock.has_method("crown"): var cr: Vector3 = lock.call("crown"); if cr.y > top.y: top = cr # the raised blade tells when it falls: keep it in the picture
			var eye := cam.global_position; var up := atan2(top.y - eye.y, maxf(0.5, (top - eye).slide(Vector3.UP).length())); var base := lerpf(-0.21, lerpf(-0.33, -0.27, tight), near) - 0.02 * _wide if not big else -0.15
			var full := clampf(base, up - (0.39 if not big else lerpf(0.33, 0.39, _hi)), up + 0.12); pitch += (clampf(full, -0.6, 0.08) - pitch) * (1.0 - exp(-3.6 * d)); _tilt += (clampf(full - pitch, 0.0, 0.75) * float(full > 0.08) - _tilt) * (1.0 - exp(-lerpf(4.0, 11.0, _hi) * d))
	else:
		_tilt = lerpf(_tilt, 0.0, 1.0 - exp(-4.0 * d)); _hi = lerpf(_hi, 0.0, 1.0 - exp(-4.0 * d)); _lift = lerpf(_lift, 0.0, 1.0 - exp(-3.0 * d)); _wide = lerpf(_wide, 0.0, 1.0 - exp(-1.5 * d)); _yawt = INF; yaw -= look.x * absf(look.x) * ps * real; pitch = clampf(pitch - look.y * absf(look.y) * ps * 0.7 * real * (-1.0 if Settings.v.invert_y else 1.0), -1.15, 0.75)
		if _recentre > 0.0: _recentre -= d; yaw += wrapf(target.rotation.y + PI - yaw, -PI, PI) * (1.0 - exp(-14.0 * d)); pitch = lerpf(pitch, -0.15, 1.0 - exp(-10.0 * d))
		_idle_look += d
		if Settings.using_pad and _idle_look > 1.2 and target.loco_speed() > 2.5 and look.length() < 0.1: # gentle auto-follow while running
			var side := wrapf(target.rotation.y + PI - yaw, -PI, PI)
			if absf(side) < 2.4: yaw += side * 0.55 * d
		if look.length() > 0.1: _idle_look = 0.0
	# pivot: just behind the head, never through a corner
	var head := feet + Vector3.UP * (HEAD if not big else 1.8)
	if _head == Vector3.INF or _piv.distance_to(head) > 4.0: _piv = head; _head = head
	_piv.x = follow(_piv.x, _head.x, head.x, 15.0, d); _piv.z = follow(_piv.z, _head.z, head.z, 15.0, d); _piv.y = follow(_piv.y, _head.y, head.y, 9.0, d); _head = head
	var b := Basis.from_euler(Vector3(pitch, yaw, 0)); var back := b.z; _side = lerpf(_side, 0.18 if lock == null else (lerpf(0.36, 0.6, tight) if not big else 0.5) * _sgn, 1.0 - exp(-3.5 * d))
	var core := feet + Vector3.UP * (_piv.y - feet.y); var arm := _piv + b.x * _side + Vector3.UP * _lift - core; var piv := core + arm * _cast(core, arm)
	var want := dist + (0.0 if lock == null else (1.7 + 1.8 * _hi if big else 0.15 + 0.1 * tight)) + _wide * 0.45 + clampf((target.loco_speed() - 5.0) * 0.12, 0.0, 0.4); var free := want * _cast(piv, back * want)
	if lock and _cw <= 0.0: _pick_side(piv, back, want, free, d)
	_esc = lerpf(_esc, 1.0 - smoothstep(1.2, 2.4, free), 1.0 - exp(-6.0 * d)); var vp := pitch + _tilt; var vy := yaw
	if _esc > 0.01: # over his head, looking down on both
		vp = maxf(vp - 0.34 * _esc, minf(vp, -1.1)); var hop := Vector3.UP * 0.8 * _esc; piv += hop * _cast(piv, hop); back = Basis.from_euler(Vector3(clampf(pitch - 0.22 * _esc, -1.15, 0.75), yaw, 0)).z
	_critical(d)
	if _cw > 0.0: # the one thrust of the fight is watched from the side
		var w := smoothstep(0.0, 1.0, _cw); piv = piv.lerp(_c_piv, w); want = lerpf(want, _c_d, w); vy = yaw + wrapf(_c_yaw - yaw, -PI, PI) * w; vp = lerpf(vp, _c_pitch, w); back = Basis.from_euler(Vector3(lerpf(pitch, _c_pitch, w), vy, 0)).z
	free = want * _cast(piv, back * want); var turn := clampf(wrapf(vy - _yaw0, -PI, PI) / maxf(d, 0.001), -4.0, 4.0) * 0.12; _yaw0 = vy
	var soon := minf(free, want * _cast(piv + target.velocity.limit_length(7.0) * 0.12, back.rotated(Vector3.UP, turn) * want)) if free > 0.6 else free # what will be in the way in a moment: start early, arrive softly
	_d = lerpf(_d, soon, 1.0 - exp(-(20.0 if soon < _d else (4.5 if _cw <= 0.0 else 16.0)) * d)); _d = maxf(minf(_d, free + 0.1), 0.24)
	b = Basis.from_euler(Vector3(vp, vy, 0)); var lens := piv + back * _d; var body := Geometry3D.get_closest_point_to_segment(lens, feet + Vector3.UP * 0.9, feet + Vector3.UP * 1.65)
	var fade := clampf((1.05 - lens.distance_to(body)) / 0.5, 0.0, 0.85) # squeezed against a wall: see through him instead of into him
	if absf(fade - _faded) > 0.01:
		_faded = fade
		for m in target.rig.meshes: m.transparency = fade
	var n0 := maxi(1, ceili(real / 0.0084)); var h := minf(real, 0.05) / n0
	for i in n0: _punchv += (-_punch * 220.0 - _punchv * 22.0) * h; _punch += _punchv * h
	_trauma = maxf(0.0, _trauma - real * 1.35); _tt += real * 24.0; var sh := _trauma * _trauma * float(Settings.v.shake)
	var n := Vector3(_noise.get_noise_2d(_tt, 0), _noise.get_noise_2d(_tt, 40), _noise.get_noise_2d(_tt, 80)) * sh
	cam.global_transform = Transform3D(b * Basis.from_euler(Vector3(n.x * 0.10, n.y * 0.10, n.z * 0.11)), lens + b * (_punch * 0.02 + n * 0.18))
	fov_kick = lerpf(fov_kick, 0.0, 1.0 - exp(-6.0 * real)); var wf := 55.0 + clampf((target.loco_speed() - 5.0) * 1.6, 0.0, 3.5) + (2.0 if big else 0.0) + _wide * 1.5; _fov = lerpf(_fov, wf, 1.0 - exp(-4.0 * d)); cam.fov = _fov + fov_kick
func _swing(near: float, big: bool, d: float) -> void:
	_crowd_t -= d
	if _crowd_t <= 0.0: _crowd_t = 0.2; _crowd = _count_crowd()
	_wide = lerpf(_wide, _crowd, 1.0 - exp(-1.4 * d)); var goal := deg_to_rad(lerpf(8.0 if not big else 5.0, 42.0 if not big else 14.0, near) + 14.0 * _esc) * _sgn
	_phi = lerpf(_phi, goal, 1.0 - exp(-(3.4 if not big else 2.4) * d)); _lift = lerpf(_lift, lerpf(0.16, 0.26, near) if not big else 0.3, 1.0 - exp(-(3.4 if not big else 2.4) * d))
## A wall on the lens' side of the hero: look over the other shoulder if there is clearly more room.
func _pick_side(piv: Vector3, back: Vector3, want: float, free: float, d: float) -> void:
	_sgn_t -= d
	if free > want * 0.62 or _sgn_t > 0.0: return
	_sgn_t = 0.4; var other := back.rotated(Vector3.UP, -2.0 * _phi)
	if want * _cast(piv, other * want) > free + want * 0.25: _sgn = -_sgn; _sgn_t = 2.0
## A critical thrust: chest height, from the free side (rather his right: the shield hangs on the left), until the blade is out again.
var _cw := 0.0; var _c_piv := Vector3.ZERO; var _c_yaw := 0.0; var _c_pitch := -0.06; var _c_d := 2.6; var _c_foe: Combatant
func _critical(d: float) -> void:
	var on := target.st == Player.S.CRIT and is_instance_valid(target._crit_target) and target.rig.time < 1.42
	if on:
		var f := target._crit_target; var giant := f.hurt_radius > 1.6; var a := target.global_position; var z := f.global_position; var flat := (z - a).slide(Vector3.UP); var mid := a.lerp(z, 0.55 if not giant else 0.62) + Vector3.UP * (1.2 if not giant else 1.55)
		if _c_foe != f or _cw <= 0.0:
			_c_foe = f; _c_piv = mid; var wy := atan2(-flat.x, -flat.z); var best := -1.0; _c_d = 2.7 if not giant else 4.1; _c_pitch = -0.08 if not giant else 0.02
			for q: Array in [[64.0, 0.5], [-64.0, 0.1], [48.0, 0.3], [-48.0, 0.0], [34.0, 0.0], [-34.0, -0.1]]:
				var y: float = wy + deg_to_rad(q[0]); var r := _c_d * _cast(mid, Basis.from_euler(Vector3(_c_pitch, y, 0)).z * _c_d); var s := minf(r, _c_d) * 1.2 + float(q[1]) - 0.25 * absf(wrapf(y - yaw, -PI, PI)); if s > best: best = s; _c_yaw = y
		_c_piv = _c_piv.lerp(mid, 1.0 - exp(-8.0 * d))
	else: _c_foe = null
	_cw = move_toward(_cw, 1.0 if on else 0.0, d / (0.22 if on else 0.42))
func _cast(from: Vector3, motion: Vector3) -> float: ## free share 0..1 of a move of the camera ball
	if motion.length_squared() < 1e-6: return 1.0
	var q := PhysicsShapeQueryParameters3D.new(); q.shape = _shape; q.collision_mask = 1 | 8; q.exclude = ghosts; q.transform = Transform3D(Basis(), from); q.motion = motion; return get_world_3d().direct_space_state.cast_motion(q)[0]
