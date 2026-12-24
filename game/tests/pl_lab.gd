extends Node3D
## Player lab: scripted input on the REAL player, filmed as a labelled strip and measured.
## --run=name,name (scenarios below) or --do="20 attack; 40-80 @0,1; 60-90 +guard; 10 lock" --w=ls|gs|kt --foe=2.0 --f=10,140 --n=12
## --view=back|front|side|side_l|q|ql|cam|top  --dist=3.4 --out=name --hitboxes --metrics      Times are in 1/60 s whatever --fixed-fps is.
const SC := {
	"idle": {"do": "", "f": [30, 200]}, "startstop": {"do": "20-80 @0,1", "f": [18, 110]}, "walk": {"do": "10-120 @0,1; 10-120 +walk", "f": [40, 104]}, "jog": {"do": "10-120 @0,1", "f": [60, 102]}, "sprint": {"do": "10-160 @0,1; 10-160 +sprint", "f": [60, 128]},
	"turn180": {"do": "10-60 @0,1; 60-110 @0,-1", "f": [54, 90]}, "turn90": {"do": "10-60 @0,1; 60-110 @1,0", "f": [54, 90]}, "zig": {"do": "10-50 @0,1; 50-90 @1,0.3; 90-130 @-1,0.3; 130-170 @0,1", "f": [40, 170]},
	"strafe": {"lock": 6.0, "do": "20-60 @1,0; 60-100 @-1,0; 100-140 @0,-1; 140-180 @1,1", "f": [20, 180]},
	"guard_str": {"lock": 6.0, "do": "10-200 +guard; 20-60 @1,0; 60-100 @-1,0; 100-140 @0,-1; 140-180 @1,1", "f": [20, 180]}, "circle": {"lock": 3.0, "do": "20-240 @1,0", "f": [30, 200]}, "turnidle": {"lock": 3.0, "do": "20 !orbit", "f": [20, 150]},
	"riposte": {"crit": "riposte", "do": "20 !open; 44 attack", "f": [40, 170]}, "backstab": {"crit": "backstab", "do": "41 !spawn; 44 attack", "f": [40, 170]}, "parry_real": {"crit": "riposte", "do": "", "f": [10, 200]},
	"combo": {"do": "20 attack; 46 attack; 78 attack", "f": [16, 170]}, "combo_foe": {"foe": 1.7, "do": "20 attack; 46 attack; 78 attack", "f": [16, 170]},
	"atk_roll": {"do": "20 attack; 60-64 @1,0; 60 dodge", "f": [16, 130]}, "roll_atk": {"do": "20-24 @0,1; 20 dodge; 50 attack", "f": [16, 130]}, "sprint_atk": {"do": "10-60 @0,1; 10-60 +sprint; 60 attack", "f": [54, 140]},
	"roll": {"do": "10-90 @0,1; 40 dodge", "f": [36, 100]}, "roll_side": {"do": "40-46 @1,0; 40 dodge", "f": [36, 100]}, "backstep": {"do": "20 dodge", "f": [16, 70]}, "guard_move": {"do": "10-150 @0,1; 50-110 +guard", "f": [44, 130]},
	"heavy": {"do": "20 heavy", "f": [16, 140]}, "charge": {"do": "20 heavy; 20-90 +heavy", "f": [16, 200]}, "art": {"do": "20 art", "f": [16, 190]}, "drink": {"do": "10-160 @0,1; 30 heal", "f": [26, 150]}, "drink_idle": {"do": "20 heal", "f": [16, 130]},
	"swap": {"do": "20 weapon_2", "f": [16, 80], "all": 1}, "swap_run": {"do": "10-100 @0,1; 30 weapon_2", "f": [26, 90], "all": 1}, "parry": {"do": "20 parry", "f": [16, 70]},
	"hit": {"do": "30 !hit", "f": [26, 70]}, "hit_run": {"do": "10-120 @0,1; 50 !hit", "f": [46, 100]}, "stagger": {"do": "30 !heavy", "f": [26, 100]}, "down": {"do": "30 !launch", "f": [26, 200]}, "die": {"do": "30 !kill", "f": [26, 220]}, "guard_hit": {"do": "10-120 +guard; 50 !blk", "f": [46, 90]}, "gbreak": {"do": "10-60 +guard; 50 !gb", "f": [46, 150]},
}
var A := {"w": "ls", "n": "12", "view": "back", "dist": "3.3", "out": "pl", "cols": "0"}; var p: Player; var cam: Camera3D; var lab: Label; var T := 0.0; var pt := -1.0; var foe: Combatant; var sheet: Array[Image] = []; var mt := {}
class Post extends Combatant:
	var hits: Array = []; var lab_: Node; var react := false
	func _ready() -> void:
		team = 1; collision_layer = 4; collision_mask = 1; var cs := CollisionShape3D.new(); var c := CapsuleShape3D.new(); c.radius = 0.35; c.height = 1.7; cs.shape = c; cs.position.y = 0.9; add_child(cs); max_hp = 99999; hp = 99999; max_poise = 1e9; poise = 1e9; body_radius = 0.36
		rig = ActorRig.new(); add_child(rig); var big: bool = lab_.A.get("foechar", "") == "boss"; rig.setup("boss" if big else "bones", ["boss1"] if big else ["ls", "bones"]); rig.set_loco({"idle": "idle", "walk_f": "walk", "jog_f": "run", "sprint": "run"} if not big else {"idle": "idle"}, 0.0); if big: hurt_radius = 2.0; body_radius = 0.7
	func _process(d: float) -> void: rig.tick(minf(d, 0.05)); velocity = Vector3.ZERO
	func on_hit(h: HitInfo, _b: bool) -> void:
		hits.append([lab_.T, h.point, h.damage]); var ld := global_basis.inverse() * h.dir; rig.mods.flinch(Vector3(ld.z, 0, -ld.x).normalized(), 5.0); Vfx.impact(h, HitInfo.Result.HIT, &"bone")
func _args() -> void:
	for a: String in OS.get_cmdline_user_args():
		if a.begins_with("--"): var i := a.find("="); A[a.substr(2, i - 2) if i > 0 else a.substr(2)] = a.substr(i + 1) if i > 0 else "1"
func stage() -> void:
	var fl := StaticBody3D.new(); var cs := CollisionShape3D.new(); cs.shape = WorldBoundaryShape3D.new(); fl.add_child(cs); add_child(fl)
	var we := WorldEnvironment.new(); var e := Environment.new(); e.background_mode = Environment.BG_COLOR; e.background_color = Color(0.09, 0.1, 0.13); e.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR; e.ambient_light_color = Color(0.62, 0.68, 0.8); e.ambient_light_energy = 1.1; e.tonemap_mode = Environment.TONE_MAPPER_AGX; e.ssao_enabled = true; we.environment = e; add_child(we)
	var k := DirectionalLight3D.new(); k.rotation_degrees = Vector3(-48, 35, 0); k.light_color = Color(1.0, 0.9, 0.78); k.light_energy = 1.9; k.shadow_enabled = true; k.directional_shadow_max_distance = 25.0; add_child(k); var r := DirectionalLight3D.new(); r.rotation_degrees = Vector3(-20, 200, 0); r.light_color = Color(0.6, 0.72, 1.0); r.light_energy = 1.3; add_child(r)
	var mi := MeshInstance3D.new(); var pm := PlaneMesh.new(); pm.size = Vector2(120, 120); mi.mesh = pm; var sh := Shader.new(); sh.code = "shader_type spatial; varying vec3 w; void vertex(){ w=(MODEL_MATRIX*vec4(VERTEX,1.0)).xyz; } void fragment(){ vec2 g=abs(fract(w.xz*2.0)-0.5); vec2 h=abs(fract(w.xz*0.5)-0.5); float l=step(0.48,max(g.x,g.y))*0.05+step(0.492,max(h.x,h.y))*0.12; ALBEDO=vec3(0.13+l); ROUGHNESS=0.85; }"; var mm := ShaderMaterial.new(); mm.shader = sh; mi.material_override = mm; add_child(mi)
func _ready() -> void:
	_args(); stage(); seed(7)
	p = Player.new(); add_child(p); Game.player = p; Game.state = Game.State.PLAYING; var c := SoulsCamera.new(); add_child(c); c.target = p; p.auto = {"world": true}; p.owned = ["ls", "gs", "kt"]
	cam = Camera3D.new(); cam.fov = float(A.get("fov", "38")); cam.near = 0.02; add_child(cam); if A.view != "cam": cam.make_current()
	lab = Label.new(); lab.add_theme_font_size_override("font_size", 40); lab.position = Vector2(16, 8); var cl := CanvasLayer.new(); cl.add_child(lab); add_child(cl)
	p.rig.pose_ready.connect(func() -> void: if A.has("metrics"): measure())
	if A.has("hitboxes"): HitDebug.show_all(true)
	var names: PackedStringArray = A.run.split(",") if A.has("run") else PackedStringArray(["cmd"]); var out: Array = []
	for w: String in String(A.w).split(","):
		for n: String in names:
			var s: Dictionary = (SC.get(n, {}) as Dictionary).duplicate(); if n == "cmd": s = {"do": A.get("do", ""), "f": [10, 120]}
			if A.has("f"): s.f = Array(String(A.f).split(",")).map(func(x: String) -> float: return float(x))
			if A.has("foe"): s["foe"] = float(A.foe)
			if A.has("lock"): s["lock"] = float(A.lock)
			await play(n, w, s)
			if not sheet.is_empty(): out.append(sheet.duplicate())
	if not out.is_empty():
		var W: int = out[0][0].get_width(); var H: int = out[0][0].get_height(); var cols: int = int(A.cols) if int(A.cols) > 0 else out[0].size(); var rows := 0
		for r: Array in out: rows += ceili(float(r.size()) / cols)
		var S := Image.create(W * cols, H * rows, false, Image.FORMAT_RGB8); var y := 0
		for r: Array in out:
			for i in r.size(): S.blit_rect(r[i], Rect2i(0, 0, W, H), Vector2i((i % cols) * W, (y + i / cols) * H))
			y += ceili(float(r.size()) / cols)
		DirAccess.make_dir_recursive_absolute("user://shots"); S.save_jpg("user://shots/%s.jpg" % A.out, 0.9); print("saved ", A.out, " ", S.get_size())
	get_tree().quit()
func reset(w: String, s: Dictionary) -> void:
	Game.cam.set_lock(null)
	if is_instance_valid(foe): foe.free()
	foe = null; p.revive(Transform3D(Basis(), Vector3(0, 0.02, 0))); p.equip(w, true); p.sp = 100.0; p.fp = 60.0; p.auto = {"world": true}
	if s.has("foe") or s.has("lock"): foe = Post.new(); foe.lab_ = self; foe.position = Vector3(0, 0.02, float(s.get("foe", s.get("lock", 3.0)))); foe.rotation.y = PI; add_child(foe)
	if s.has("lock"): Game.cam.lock = foe
	crit = s.get("crit", "")
	if crit == "riposte": spawn_()
	T = 0.0; pt = -1.0; mt = {}; sheet = []; orbit = false
var crit := ""
func spawn_() -> void: foe = Enemy.spawn(A.get("enemy", "bones"), Transform3D(Basis(Vector3.UP, PI if crit == "riposte" else 0.0), Vector3(0.1, 0.02, 1.6)), self); foe.max_hp = 400.0; foe.hp = 400.0
var orbit := false
func hurt(kind: String) -> void:
	if kind == "orbit": orbit = true; return
	if kind == "spawn": spawn_(); return
	if kind == "open": foe.call("on_parried", p); return
	var a: Combatant = foe if foe else Post.new(); if not foe: a.lab_ = self; a.position = p.global_position + p.global_basis.z * 1.5; add_child(a); foe = a; a.visible = false; a.team = 1; a.invulnerable = true
	var h := HitInfo.make(a, {"damage": 12.0, "poise": 40.0, "dir": -p.global_basis.z, "point": p.global_position + Vector3(0, 1.2, 0.2), "normal": p.global_basis.z, "knockback": 0.7})
	if kind == "heavy": h.heavy = true; h.poise = 80; h.knockback = 1.6
	elif kind == "launch": h.launch = true; h.heavy = true; h.poise = 80; h.knockback = 1.6
	elif kind == "kill": h.damage = 9999
	elif kind == "gb": h.stamina = 999
	print("  hurt ", kind, " -> ", p.receive_hit(h))
func play(n: String, w: String, s: Dictionary) -> void:
	reset(w, s); await get_tree().process_frame; var ev: Array = []
	for q: String in String(s.do).split(";", false):
		var t := q.strip_edges().split(" ", false); var ab := t[0].split("-"); ev.append([float(ab[0]), float(ab[1]) if ab.size() > 1 else -1.0, t[1]])
	var f0 := float(s.f[0]); var f1 := float(s.f[1]); var N := int(A.n); var got := 0; var render := DisplayServer.get_name() != "headless" and not A.has("noshot"); var foc := p.global_position; p.hp = p.max_hp
	while T <= f1 + 1.0:
		var a := {"world": true, "move": Vector2.ZERO, "press": {}, "hold": {}}
		for e: Array in ev:
			if e[1] < 0.0:
				if e[0] > pt and e[0] <= T:
					if String(e[2]).begins_with("!"): hurt(String(e[2]).substr(1))
					elif e[2] == "lock": Game.cam.lock = foe
					else: a.press[e[2]] = true; if e[2] in ["dodge"]: a["release"] = {"dodge": true}
			elif T >= e[0] and T < e[1]:
				var v: String = e[2]
				if v.begins_with("@"): var m := v.substr(1).split(","); a.move = Vector2(float(m[0]), float(m[1]))
				elif v.begins_with("+"): a.hold[v.substr(1)] = true
		if orbit: var an := minf((T - 20.0) / 60.0 * 1.3, 2.4); foe.global_position = p.global_position + Vector3(sin(an), 0, cos(an)) * 3.0
		p.auto = a; pt = T; var foot := p.global_position; foc = foot if A.view != "cam" else foc
		if A.view != "cam":
			var off: Vector3 = {"back": Vector3(0.35, 0.35, -1), "front": Vector3(0.3, 0.2, 1), "side": Vector3(-1, 0.2, 0.05), "side_l": Vector3(1, 0.2, 0.05), "q": Vector3(-0.8, 0.3, 0.8), "ql": Vector3(0.8, 0.3, 0.8), "bq": Vector3(-0.8, 0.3, -0.8), "top": Vector3(0.01, 1.0, -0.02)}[A.view].normalized() * float(A.dist); var at: Vector3 = p.rig.bone_pos(StringName(A.at)) if A.has("at") else foc + Vector3.UP * 0.95; if A.has("rel"): off = p.global_basis * off
			cam.position = at + off; cam.look_at(at)
		lab.text = "%s %s f%d\n%s %.2f%s" % [w, n, int(T), p.rig.clip if p.rig.clip else &"loco %.1f" % p._speed, p.rig.time if p.rig.clip else 0.0, " +" + p.rig.up_clip if p.rig.up_clip else ""]
		if render: await RenderingServer.frame_post_draw # always resume at the end of a frame, or a press right after a picture is lost
		else: await get_tree().process_frame
		if render and got < N and T >= f0 + (f1 - f0) * got / maxf(1.0, N - 1) - 0.01:
			var im := get_viewport().get_texture().get_image(); im.convert(Image.FORMAT_RGB8); sheet.append(im); got += 1
		T += minf(get_process_delta_time(), 0.1) * 60.0
	report(n, w)
# ---------- metrics ----------
var _P := {}; var _V := {}; var _last := &""; var _since := 0; var _from := &""
const JB := [&"hand_r", &"hand_l", &"foot_l", &"foot_r", &"Head", &"spine_03", &"pelvis"]
func measure() -> void:
	var d := get_process_delta_time(); if d <= 0.0: return
	var c: StringName = p.rig.clip if p.rig.clip else (&"loco" if p._speed > 0.2 else &"idle")
	if c != _last: _from = _last; _last = c; _since = 0
	_since += 1; var key := "%s>%s" % [_from, c] if _since * d < 0.2 else "in " + String(c)
	var m: Dictionary = mt.get_or_add(key, {"jerk": 0.0, "jb": "", "slide": 0.0, "blade": 9.0, "gap": 0.0, "elbow": 0.0, "sf": 0.0}); var root := p.global_position
	for b: StringName in JB:
		var x := p.rig.bone_pos(b); var y := x - root
		if _P.has(b):
			var v: Vector3 = (y - _P[b][0]) / d
			if _V.has(b) and T > 8.0: var j: float = (v - _V[b]).length(); if j > m.jerk: m.jerk = j; m.jb = "%s@%d" % [b, int(T)]
			_V[b] = v
		_P[b] = [y, x]
	for b: StringName in [&"ball_l", &"ball_r"]: # planted ball of the foot: world slide
		var x := p.rig.bone_pos(b); var hi: float = p.rig.mods._rest_ball + 0.018
		if _P.has(b) and x.y - root.y < hi and (_P[b][1] as Vector3).y - root.y < hi and T > 8.0: var sl := ((x - _P[b][1]) as Vector3).slide(Vector3.UP).length(); m.sf += sl; m.slide = maxf(m.slide, sl / d)
		_P[b] = [x - root, x]
	if A.has("trace") and T >= float(A.trace.split("-")[0]) and T <= float(A.trace.split("-")[1]):
		var o := "  t%d p=%s cam=%s v=%s dir=%.0f ph=%.2f st=%.2f w=%s " % [int(T), p.global_position.snapped(Vector3.ONE * 0.001), cam.position.snapped(Vector3.ONE * 0.01), p.rig.loco_vel.snapped(Vector2.ONE * 0.1), rad_to_deg(p.rig._dir), p.rig.phase, p.rig.stride, p.rig._w.snapped(Vector3.ONE * 0.1)]
		for k in 2: var f: BodyMods.Foot = p.rig.mods._f[k]; var bx := p.rig.bone_pos([&"ball_l", &"ball_r"][k]) - root; var fx := p.rig.bone_pos([&"foot_l", &"foot_r"][k]); o += " | %s ball %s ank %s held=%d step=%.2f off=%s" % ["LR"[k], bx.snapped(Vector3.ONE * 0.01), (fx - root).snapped(Vector3.ONE * 0.01), int(f.held), f.step, f.off.snapped(Vector3.ONE * 0.01)]
		print(o)
	var tip := p.trace.tip(); m.blade = minf(m.blade, tip.y)
	if p.W.two and p.rig.mods._oh_w > 0.5: var g: Vector3 = (p.wnode.global_transform * Vector3(0, p.rig.mods.offhand_y, 0)); var hl: Vector3 = p.rig.bone_xf(&"weapon_l").origin; m.gap = maxf(m.gap, g.distance_to(hl))
	for sd: String in ["_l", "_r"]:
		var a := p.rig.bone_pos("upperarm" + sd); var b := p.rig.bone_pos("lowerarm" + sd); var h := p.rig.bone_pos("hand" + sd); m.elbow = maxf(m.elbow, 180.0 - rad_to_deg((a - b).angle_to(h - b)))
		m["min_el"] = minf(m.get("min_el", 180.0), 180.0 - rad_to_deg((a - b).angle_to(h - b)))
func report(n: String, w: String) -> void:
	if foe and foe is Post and not (foe as Post).hits.is_empty(): print("%s %s hits " % [w, n], (foe as Post).hits.map(func(h: Array) -> String: return "%.0f@%s" % [h[0], (h[1] as Vector3).snapped(Vector3.ONE * 0.01)]))
	if not A.has("metrics"): return
	for k: String in mt: var m: Dictionary = mt[k]; print("%s %-10s %-26s pop %5.1f %-16s slide %.2f m/s sum %.3f  blade_y %.2f  gap %.3f  elbow_bend %.0f..%.0f" % [w, n, k, m.jerk, m.jb, m.slide, m.sf, m.blade, m.gap, m.get("min_el", 0.0), m.elbow])
