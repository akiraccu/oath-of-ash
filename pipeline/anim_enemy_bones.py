"""Hollow Bones: a rattling marionette. Limbs are hauled up by invisible strings, hang there, and are dropped. Sword (one hand) + round shield."""
from anim_enemy_kit import *
U = {k: common(v) for k, v in ual().items()}
SH = lambda **k: {**dict(weapon=wpath('bonesword', '-') if os.path.exists(f'{ROOT}/game/weapons/bonesword.glb') else None, blade=.8, off=OUT+'proxy/shield.glb', off_bone='shield_l', half=1.2), **k}
ER = {}; CLIPS = {}; import anim_enemy_kit as K; BL = .8
def clip(f): CLIPS[f.__name__] = f; return f
_memo = {}
def get(n):
    if n not in _memo: K.TIP[0] = BL; c = CLIPS[n](); _memo[n] = c if c.loop or n == 'idle' else bookend(c, get('guard' if n == 'guard_hit' else 'idle'), 0 if n == 'rise' else .10, 0 if n == 'death' else .30)
    return _memo[n]
def rep_loop(c, k): F = c.frames-1; ix = np.concatenate([np.arange(F)]*k+[[0]]); return Clip(c.name, SK, c.rot[ix], {b: v[ix] for b, v in c.pos.items()}, c.fps, True, {})
HANG = (-.12, -.50, .86), (0, -.86, -.5)     # sword hanging in front, point low, edge down
@clip
def idle():
    b = retime(U['Zombie_Idle_Loop'], [(0, 0), (1.3333, 1.3333)]); r = Rig(rep_loop(b, 3), 'idle'); t = r.ts; r.loop = True
    jerk = lambda t0, h, k: ease(t, t0, t0+.07)*(1-ease(t, t0+h, t0+h+k))
    j1, j2, j3 = jerk(1.05, .55, .10), jerk(2.55, .22, .16), jerk(3.05, .30, .22)
    r.pelvis(d=np.stack([.018*np.sin(2*np.pi*t/4), -.02+.0*t, 0*t], 1), rot=np.stack([-10+0*t, 0*t, 1.5*np.sin(2*np.pi*t/4)], 1))
    r.spine(np.stack([-4+5*j2, -4-5*j3, -3*j2], 1))
    r.head(np.stack([10+14*j1, -20-8*j1+5*j3, 6+22*j1-10*j2], 1)+rattle(t, [(1.12, 5), (1.72, 6), (2.6, 4), (3.6, 4)], 3))
    r.clav('r', np.stack([0*t, 0*t, -11*j2], 1)); r.clav('l', np.stack([0*t, 0*t, 9*j3], 1))
    r.carry('l', np.array([.02, -.17, .36])+np.stack([.03*j3, .07*j3-.03*j1, .02*j3], 1)+rattle(t, [(3.4, .012), (1.7, .008)], 4), face=(.45, .15, .85))
    q = r.orient([(0, *HANG), (2.5, *HANG), (2.64, (-.2, -.28, .94), (0, -.95, -.3)), (2.9, (-.14, -.55, .82), (0, -.82, -.55)), (3.2, *HANG), (4, *HANG)]); r.weapon((r.grip_path([(0, (.0, .02, .05)), (2.5, (0, .02, .05)), (2.64, (0, .09, .06)), (2.9, (0, .0, .05)), (3.2, (0, .02, .05)), (4, (0, .02, .05))]), q))
    return r.clip()
DROOP = np.array([.02, -.15, .36]); FACE = (.45, .15, .85)
def idle0(dur=1.): return trim(get('idle'), 0, 0.02)
def hunch_on(gait, k=1.):
    """legs + pelvis travel of a gait under the slumped trunk of the idle"""
    g = common(gait); i = get('idle'); f = np.arange(g.frames); i2 = Clip('i', SK, np.repeat(i.rot[:1], g.frames, 0), {k: np.repeat(v[:1], g.frames, 0) for k, v in i.pos.items()}, 60, True, {}); return mix(g, i2, k, UPPER)

@clip
def walk():
    r = Rig(U['Zombie_Walk_Fwd_Loop'], 'walk'); r.loop = True; t = r.ts; w = 2*np.pi/t[-1]
    r.pelvis(d=(0, -.02, 0), rot=np.stack([-6+0*t, 2+0*t, 4*np.sin(w*t+.6)], 1)); r.spine(np.stack([-4+6*np.sin(w*t+.3), 2+2*np.sin(2*w*t), -3*np.sin(w*t)], 1)); r.head(np.stack([4+0*t, -12+0*t, 9*np.sin(w*t-.5)], 1)); r.lag(['Head'], 2.6, .22, 1.)
    r.carry('l', DROOP+np.stack([.03*np.sin(w*t), .02*np.sin(2*w*t+1), .02*np.cos(w*t)], 1), face=FACE); sw = np.sin(w*t+.8)[:, None]
    r.weapon((r.grip_path((-.02, .0, .04)), R.concatenate([frame(np.array([-.18, -.50-.08*a, .80])+np.array([0, 0, .1])*a, (0, -.85, -.5)) for a in sw[:, 0]])))
    return r.clip(speed=1.0)
@clip
def run():
    c = retime(U['Jog_Fwd_Loop'], [(0, 0), (.8, .9333)]); c.loop = True; r = Rig(hunch_on(c, .8), 'run'); r.loop = True; t = r.ts; w = 2*np.pi/t[-1]; redirect(r, 0, .6, 0, .02)
    r.pelvis(d=np.stack([0*t, -.03+0*t, 0*t], 1), rot=np.stack([0*t, 6+0*t, 5*np.sin(w*t)], 1)); r.spine(np.stack([12*np.sin(w*t+.4), 6+4*np.sin(2*w*t), -4*np.sin(w*t)], 1)); r.head(np.stack([-10*np.sin(w*t+.4), -20+0*t, 10*np.sin(w*t)], 1)); r.lag(['Head'], 3.2, .25, 1.)
    r.carry('l', np.array([.05, -.06, .38])+np.stack([.04*np.sin(w*t), .04*np.sin(2*w*t+.6), .03*np.cos(w*t)], 1), face=(.35, .2, .9))
    pos = np.array([-.37, .84, -.03])+np.stack([.02*np.sin(w*t), .045*np.sin(2*w*t+.4), .07*np.sin(w*t+.2)], 1); q = R.concatenate([frame((-.42+.08*np.sin(a), -.22+.10*np.sin(2*a+.2), -.88), (-.2, -.95, .1)) for a in w*t]); r.weapon((pos, q)); return r.clip(speed=0)
def _strafe(sg, n):
    r = Rig(hunch_on(U['Walk_Loop']), n); r.loop = True; t = r.ts; w = 2*np.pi/t[-1]; redirect(r, 90*sg, .56, 22*sg, .055); lean = np.stack([0*t, 3*np.sin(2*w*t), -4*sg+3*np.sin(w*t)], 1)
    r.pelvis(d=(0, -.055, 0), rot=np.stack([0*t, 4+0*t, 2.5*np.sin(w*t)], 1)); r.spine(lean); r.head(np.stack([-6*sg+0*t, -8+0*t, 10*np.sin(w*t+.5)], 1)); r.lag(['Head'], 2.8, .22, 1.); r.look(.35)
    r.carry('l', np.array([.03, -.08, .37])+np.stack([.02*np.sin(w*t), .025*np.sin(2*w*t+1), 0*t], 1), face=(.3, .1, .95)); r.weapon((r.grip_path(np.stack([-.03+0*t, .10+.03*np.sin(2*w*t), .10+0*t], 1)), R.concatenate([frame((-.22, -.15+.07*np.sin(2*a+.4), .95), (0, -.95, -.2)) for a in w*t]))); return r.clip(speed=0)
@clip
def strafe_l(): return _strafe(1, 'strafe_l')
@clip
def strafe_r(): return _strafe(-1, 'strafe_r')
@clip
def walk_b():
    """gives ground without taking its eye sockets off you, shield up"""
    f = U['Walk_Loop']; c = sample(f, np.linspace(f.frames-1, 0, 73)); c.loop = True; r = Rig(hunch_on(c), 'walk_b'); r.loop = True; redirect(r, 0, .62, 0, .035); t = r.ts; w = 2*np.pi/t[-1]; z = 0*t
    r.pelvis(d=(0, -.05, 0), rot=np.stack([z, 1+z, 3*np.sin(w*t)], 1)); r.spine(np.stack([5*np.sin(w*t+.4), -5+3*np.sin(2*w*t), -3*np.sin(w*t)], 1)); r.head(np.stack([z, -6+z, 9*np.sin(w*t+.5)], 1)); r.lag(['Head'], 2.8, .22, 1.); r.look(.35)
    r.carry('l', np.array([.01, -.04, .38])+np.stack([.02*np.sin(w*t), .025*np.sin(2*w*t+1), 0*t], 1), face=(.2, .1, .95)); r.weapon((r.grip_path(np.stack([-.04+z, .06+.02*np.sin(2*w*t), .06+z], 1)), R.concatenate([frame((-.26, -.30+.07*np.sin(2*a+.4), .90), (0, -.92, -.3)) for a in w*t]))); return r.clip(speed=0)
def own_feet(r):
    """the pro feet skate in the slow parts: stand on the idle's feet instead and take real steps from there"""
    b = Rig.still(get('idle'), r.ts[-1], 0, 'f'); r.foot = {k: {n: (v if isinstance(v, R) else v.copy()) for n, v in b.foot[k].items()} for k in 'lr'}; r.heels = True; return r

@clip
def a1():
    """telegraphed diagonal chop: the arm is hauled up in two jerks, jams on the string (delayed), then the whole skeleton is thrown behind the blade"""
    z = U['Zombie_Scratch']; i = get('idle')
    r = splice('a1', [(i, [(0, 0), (.12, .05)]), (z, [(.0, .0), (.22, .27), (.30, .33), (.50, .47), (.60, .50), (1.0, .53), (1.14, .57), (1.31, .72), (1.55, .92), (1.70, 1.10), (2.2, 1.8)]), (i, [(1.8, 0), (2.25, .0)])]); t = r.ts; r.rp = np.repeat(r.rp[:1], r.F, 0); own_feet(r)
    r.move([(0, (0, 0)), (.5, (0, -.10)), (.98, (0, -.13), 's'), (1.28, (0, .56)), (1.5, (0, .64), 's'), (2.25, (0, .70))]); r.step('l', [(1.0, 1.24, 0, .70, .07)]); r.step('r', [(1.16, 1.42, .02, .34, .05), (1.70, 1.96, -.02, .36, .05)])
    trem = bump(t, .58, .64, .95, 1.04)[:, None]*np.stack([1.2*np.sin(2*np.pi*13*t), 1.5*np.sin(2*np.pi*11*t+1), 1.4*np.sin(2*np.pi*12*t+2)], 1)
    r.pelvis(d=[(0, (0, 0, 0)), (.98, (0, -.02, -.02)), (1.3, (0, -.04, .05)), (1.6, (0, -.02, .02)), (2.25, (0, 0, 0))]); r.spine(trem+r.cv([(0, (0, 0, 0)), (.55, (-10, -6, 0)), (1.0, (-18, -9, 0)), (1.28, (14, -16, 0)), (1.6, (12, -18, 0)), (1.85, (4, -8, 0)), (2.25, (0, 0, 0))])); r.head(rattle(t, [(.3, 7), (.55, 8), (1.31, 10), (1.72, 5)], 7))
    r.look(bump(t, .2, .5, 1.05, 1.2)*.8, roll=12.)
    r.carry('l', [(0, DROOP), (.55, (.20, .02, .36)), (1.02, (.24, .04, .34)), (1.3, (.36, -.12, .12)), (1.6, (.33, -.16, .16)), (2.25, DROOP)], face=[(0, FACE), (1.02, (.5, .1, .85)), (1.3, (.90, .25, .35)), (1.6, (.88, .25, .42)), (2.25, FACE)])
    g = r.grip_path([(0, (0, .02, .05)), (.6, (.04, .0, .0)), (1.0, (.05, .02, .0)), (1.3, (0, .10, .10)), (1.6, (0, .10, .05)), (2.25, (0, .02, .05))]); q = r.orient([(0, *HANG), (.22, (-.6, -.3, .3), (0, -.7, -.7)), (.5, (.05, .55, -.83), (-.2, .8, .5)), (1.0, (.20, .30, -.93), (-.2, .9, .35)), (1.12, (-.1, .82, -.56), (.1, .5, .85)), (1.20, (-.22, .72, .65), (.35, -.55, .75)), (1.27, (.12, -.05, 1.), (.45, -.9, 0)), (1.34, (.40, -.42, .82), (.4, -.8, -.5), 's'), (1.56, (.38, -.44, .82), (.4, -.8, -.5), 's'), (1.85, (-.1, -.5, .85), (0, -.8, -.6)), (2.25, *HANG)])
    g, q = r.autoroll(g, q, 1-bump(t, .95, 1.08, 1.5, 1.7))
    r.weapon((g, q), floor=(.8, [(0, .1), (1.2, .1), (1.32, -.01), (1.6, -.01), (1.75, .06), (2.25, .06)]), erefR=(1., -.35, -.35)); r.wrists((62, 32, 100)); return finish(r, .8, 26, post=lambda c: bridge(c, [(0, .47, 14)]), keep=[(1.0, 1.5)], steps=[1.24, 1.96], cancel=1.75, track=[[0, .95, 260], [.95, 1.16, 60]], fx=[dict(t=1.33, id='spark_ground')])
@clip
def a2():
    """two quick cuts: a rising scoop dragged up from the hip, a twitch on the string, then a flat backhand that spins the loose ribcage further than it should go"""
    r = stand('a2', 2.05); t = r.ts; z = 0*t; r.heels = True; r.move([(0, (0, 0)), (.34, (0, -.06)), (.60, (0, .26)), (.90, (0, .34)), (1.14, (0, .68)), (1.45, (0, .74)), (2.05, (0, .78))])
    r.step('l', [(.38, .56, .02, .42, .06, 6), (1.52, 1.72, -.02, .36, .04, -6)]); r.step('r', [(.10, .30, -.05, -.05, .04, -10), (.92, 1.12, .05, .74, .07, 10), (1.74, 1.92, 0, .09, .03)])
    r.pelvis(d=[(0, (0, 0, 0)), (.32, (-.03, -.07, -.04)), (.42, (-.03, -.08, -.04), 's'), (.58, (.02, -.09, .05)), (.74, (.03, -.02, .03)), (.92, (.03, -.03, .02)), (1.10, (-.02, -.09, .05)), (1.32, (-.03, -.06, .02)), (2.05, (0, 0, 0))], rot=[(0, (0, 0, 0)), (.32, (-24, 4, 0)), (.42, (-26, 4, 0), 's'), (.56, (8, 2, 0)), (.70, (24, -4, 0)), (.92, (26, -2, 0)), (1.08, (0, 4, 0)), (1.26, (-24, 2, 0)), (1.42, (-22, 0, 0)), (2.05, (0, 0, 0))])
    up = -34*bump(t, .06, .40, 1.45, 1.95); r.spine(r.cv([(0, (0, 0, 0)), (.33, (-26, 0, -4)), (.43, (-30, 0, -4), 's'), (.57, (8, 2, 0)), (.72, (34, -8, 5)), (.93, (36, -6, 5)), (1.10, (0, 4, 0)), (1.27, (-42, 4, -5)), (1.36, (-50, 6, -8)), (1.52, (-34, 2, -3)), (2.05, (0, 0, 0))])+bump(t, .76, .80, .84, .92)[:, None]*np.array([-7, 4, 5])+np.stack([z, up, z], 1))
    # the idle hangs face down, so its chest has no useful heading: the weapon path is keyed round the heading the waist gives it
    H = r.cv([(0, -20), (.33, -58), (.43, -62, 's'), (.57, 8), (.72, 48), (.93, 50), (1.10, -4), (1.27, -66), (1.36, -72), (1.52, -52), (2.05, -20)])[:, 0]
    r.head([(0, (0, 0, 0)), (.38, (26, -4, 0)), (.70, (-20, -2, -8)), (.93, (-24, -4, -8)), (1.12, (6, 0, 10)), (1.34, (44, 0, 16)), (1.55, (22, 0, -8)), (2.05, (0, 0, 0))]); r.head(rattle(t, [(.62, 7), (1.20, 9)], 11)); r.lag(['Head'], 3.5, .28, .5)
    r.carry('l', [(0, DROOP), (.35, (.08, -.06, .38)), (.60, (.30, -.02, .24)), (.92, (.24, -.04, .32)), (1.14, (.34, .02, .16)), (1.40, (.30, -.06, .22)), (2.05, DROOP)], face=[(0, FACE), (.35, (.35, .1, .92)), (.60, (.8, .2, .5)), (.92, (.6, .15, .75)), (1.16, (.85, .2, .4)), (1.5, (.7, .15, .7)), (2.05, FACE)])
    h, d, y, a, e = polar0(r); X = r.solve_pos()[0, IX['spine_03']]; o = r.grip_path((0, .02, .05))[0]-X; dd = np.array(HANG[0]); h = np.degrees(np.arctan2(o[0], o[2]))+20; a = np.degrees(np.arctan2(dd[0], dd[2]))+20
    p, q = r.polar([(0, h, d, y, a, e, 0), (.17, -66, .40, -.30, -50, -40, 40), (.31, -58, .50, -.22, -92, -14, 80), (.42, -56, .50, -.20, -100, -8, 84, 's'), (.50, -36, .52, -.20, -62, -14, 88), (.555, -18, .52, -.12, -22, -4, 92), (.61, -2, .49, .0, 16, 14, 96), (.70, 6, .42, .10, 46, 36, 80), (.92, 10, .42, .14, 62, 46, 10, 's'), (1.01, 4, .47, .09, 48, 22, -48), (1.08, -8, .52, .0, 14, 2, -72), (1.15, -28, .54, -.05, -30, -6, -86), (1.28, -50, .52, -.08, -68, -8, -88), (1.42, -56, .49, -.14, -72, -18, -76), (1.72, -56, .40, -.32, -30, -38, -30), (2.05, h, d, y, a, e, 0)], yaw=H)
    w0 = 1-bump(t, 0, .14, 1.72, 2.05); q = q*powr(q.inv()*R.from_quat(np.tile(frame(*HANG).as_quat(), (r.F, 1))), w0); g = r.grip_path((0, .02, .05)); p = p*(1-w0)[:, None]+g*w0[:, None]
    p, q = r.autoroll(p, q, 1-np.maximum(bump(t, .42, .49, .58, .68), bump(t, .98, 1.05, 1.16, 1.30))); r.weapon((p, q), floor=(.8, .05), erefR=(1., -.35, -.35)); r.wrists((62, 32, 100))
    return finish(r, .8, 26, keep=[(.42, .72), (.96, 1.30)], steps=[.56, .30, 1.72, 1.12], cancel=1.52, track=[[0, .44, 260], [.70, .98, 200]])
@clip
def a3():
    """leaping lunge: folds down on itself, shivers, is yanked into the air and comes down blade first"""
    i = get('idle'); k = U['Sword_Regular_C']
    r = splice('a3', [(i, [(0, 0), (.90, 0)]), (k, [(.50, .44), (.92, .455), (1.04, .485), (1.18, .535), (1.30, .59), (1.42, .665), (1.54, .76), (1.90, 1.08), (2.25, 1.45), (2.6, 1.8)]), (i, [(2.2, 0), (2.65, 0)])], order='lr'); t = r.ts; r.plant()
    E = 1.55*ease(t, .82, 1.42)**.95; El = 1.55*ease(t, .80, 1.34); Er = 1.55*ease(t, .86, 1.36); x = np.clip((t-.94)/(1.34-.94), 0, 1); h = .24*4*x*(1-x); z = 0*t
    r.rp = r.rp+np.stack([z, z, E], 1); r.pelvis(d=np.stack([z, h, z], 1)); r.footadd('l', np.stack([z, h, El], 1)); r.footadd('r', np.stack([z, h*1.15, Er], 1), pitch=35*bump(t, .92, 1.0, 1.2, 1.4))
    trem = bump(t, .36, .5, .66, .76)[:, None]*np.stack([1.5*np.sin(2*np.pi*12*t), 1.2*np.sin(2*np.pi*10*t+1), 1.6*np.sin(2*np.pi*13*t+2)], 1); cr = bump(t, .04, .42, .70, .92)
    r.pelvis(d=np.stack([z, -.20*cr, -.05*cr], 1), rot=np.stack([-14*cr, 16*cr, z], 1)); r.spine(trem+np.stack([-20*cr, 14*cr, z], 1)); r.head(rattle(t, [(.42, 7), (1.45, 12)], 5)+np.stack([24*cr, -30*cr, 14*cr], 1))
    r.carry('l', [(0, DROOP), (.45, (.14, .02, .36)), (.75, (.14, .03, .36)), (1.02, (.32, .16, .22)), (1.25, (.42, .02, .05)), (1.48, (.35, -.08, .10)), (1.95, (.25, -.15, .2)), (2.65, DROOP)], face=[(0, FACE), (.75, (.35, .1, .9)), (1.25, (.9, .3, .3)), (1.48, (.88, .25, .4)), (2.65, FACE)])
    # the sword is drawn back low while he folds up, then the pro arm takes over
    w = 1-ease(t, .70, 1.10); g = r.grip_path(); X = r.solve_pos()[:, IX['spine_03']]; back = X+np.array([-.42, -.46, -.20]); u = ease(t, .05, .45)[:, None]; pos = g*(1-u)+back*u; q = r.orient([(0, *HANG), (.45, (-.45, -.35, -.80), (-.1, -.9, .3)), (.9, (-.5, -.2, -.85), (-.1, -.9, .3)), (2.65, (-.5, -.2, -.85), (-.1, -.9, .3))])
    pos, q = r.autoroll(pos, q, ends=(1., 0.)); r.weapon((pos, q), wr=w, floor=(.8, .06), erefR=(1., -.35, -.35)); r.wrists((62, 32, 100)); return finish(r, .8, 26, post=lambda c: bridge(c, [(0, .38, 10)]), keep=[(1.22, 1.6)], steps=[1.34, 1.50, 2.30, 2.45], cancel=2.1, track=[[0, .92, 260], [.92, 1.25, 70]], fx=[dict(t=1.40, id='land_dust')])

# ---------------------------------------------------------------- defence and reactions
def polar0(r):
    """idle grip as a polar key"""
    X = r.solve_pos()[0, IX['spine_03']]; f = r.D['spine_03'][0].apply([0, 0, 1.]); y = np.degrees(np.arctan2(f[0], f[2])); o = r.grip_path((0, .02, .05))[0]-X; d = unit(np.array(HANG[0])); return np.degrees(np.arctan2(o[0], o[2]))-y, float(np.hypot(o[0], o[2])), o[1], np.degrees(np.arctan2(d[0], d[2]))-y, np.degrees(np.arcsin(d[1]))
def stand(name, dur, loop=False): return Rig.still(get('idle'), dur, 0, name, loop)
GUARD = np.array([-.078, .182, .374])
def _guard_body(r, w):
    """crouch behind the shield, sword cocked low beside the hip. w (F,) weight"""
    z = 0*r.ts; r.pelvis(d=np.stack([z, -.07*w, z], 1), rot=np.stack([-16*w, 4*w, z], 1)); r.spine(np.stack([40.2*w, -28.7*w, -42.5*w], 1)); r.head(np.stack([10.2*w, 31.8*w, -5.4*w], 1)); return r
def _guard_arms(r, w, shp=None, extra=None):
    w3 = w[:, None]; off = DROOP*(1-w3)+GUARD*w3+(0 if shp is None else shp); f = np.array(FACE)*(1-w3)+np.array([.02, .05, 1.])*w3; r.carry('l', off, face=f, swivel=59.5*w, space=.5*(1-w))
    X = r.solve_pos()[:, IX['spine_03']]; p1 = X+np.array([-.36, -.34, -.12]); g = r.grip_path((0, .02, .05)); pos = g*(1-w3)+p1*w3; a, b = frame(*HANG), frame((.02, .12, .98), (0, -.99, .1)); q = R.concatenate([a*R.from_rotvec((a.inv()*b).as_rotvec()*x) for x in w]); 
    if extra is not None: q = E3(extra)*q
    r.weapon((pos, q)); return r
@clip
def guard():
    r = stand('guard', 2.0, True); t = r.ts; w = 2*np.pi/2; o = 0*t+1; _guard_body(r, o); r.pelvis(d=np.stack([.012*np.sin(w*t), .010*np.sin(w*t*1+1), 0*t], 1)); tw = bump(t, .85, .90, .98, 1.12)
    r.spine(np.stack([2*np.sin(w*t), 1.5*np.sin(w*t+.6)-3*tw, 0*t], 1)); r.head(np.stack([6*tw, 0*t, 5*np.sin(w*t)+14*tw], 1)+rattle(t, [(.90, 5), (1.12, 5)], 9)); return _guard_arms(r, o, np.stack([.01*np.sin(w*t+1), .012*np.sin(w*t)+.02*tw, 0*t], 1), np.stack([2*np.sin(w*t), 3*np.sin(w*t+.8)-7*tw, 0*t], 1)).clip()
@clip
def guard_hit():
    r = Rig.still(get('guard'), .55, 0, 'guard_hit'); t = r.ts; k = bump(t, -.015, .075, .11, .5); k2 = bump(t, .01, .11, .15, .55); z = 0*t; r.move(np.stack([z, -.16*ease(t, 0, .16)], 1)); r.step('r', [(.05, .22, 0, -.16, .04)]); r.step('l', [(.20, .42, 0, -.16, .04)])
    r.pelvis(d=np.stack([z, -.05*k2, -.05*k], 1), rot=np.stack([8*k, -9*k, z], 1)); r.spine(np.stack([14*k, -8*k+10*k2, -4*k], 1)); r.head(np.stack([-10*k, 16*k2, 18*k2], 1)+rattle(t, [(.05, 12)], 2)); X = r.solve_pos(); C = r.D['spine_03']
    ro = rattle(t, [(.05, .022)], 6, 10, 9); r.reach('l', X[:, IX['hand_l']]+C.apply(np.stack([-.03*k, .03*k, -.12*k], 1)+ro)); r.arm('r', np.stack([-14*k2, 10*k2, -16*k2], 1)+rattle(t, [(.05, 9)], 8)); return r.clip(steps=[.42, .22])
def _flail(r, t, amp=1., seed=0):
    r.lag(['Head'], 3.0, .22, 1.); r.lag(['upperarm_r', 'upperarm_l'], 3.2, .35, .7*amp); r.lag(['lowerarm_r', 'lowerarm_l'], 4., .3, .6*amp); return r
@clip
def hit():
    r = stand('hit', .55); t = r.ts; z = 0*t; k = bump(t, -.015, .085, .11, .50); k2 = bump(t, .03, .14, .17, .55); r.move([(0, (0, 0)), (.14, (0, -.10)), (.55, (0, -.12))]); r.step('r', [(.04, .24, 0, -.12, .05)]); r.step('l', [(.26, .46, 0, -.12, .03)])
    r.pelvis(d=np.stack([z, -.04*k2, -.06*k], 1), rot=np.stack([24*k, -14*k, 5*k], 1)); r.spine(np.stack([26*k, -30*k+8*k2, 10*k], 1)); r.head(np.stack([-34*k2, -26*k+22*k2, -20*k], 1)+rattle(t, [(.06, 14), (.2, 6)], 4)); r.clav('l', np.stack([z, z, 14*k], 1))
    r.arm('r', np.stack([-22*k, 30*k, -52*k], 1)); r.arm('l', np.stack([14*k, 16*k, 34*k], 1)); r.fore('r', 12*k2); r.fore('l', -18*k); return _flail(r, t, .6).keep_tip_up(.8).clip(cancel=.42, steps=[.46, .24])
@clip
def stagger():
    """poise break: thrown back over its heels, knees fold, the strings haul it upright again"""
    r = stand('stagger', 1.15); t = r.ts; z = 0*t; k = bump(t, 0, .09, .22, .55); s2 = bump(t, .22, .42, .55, .85); u = bump(t, .70, .80, .84, 1.1)
    r.move([(0, (0, 0)), (.18, (.02, -.28)), (.45, (.03, -.52)), (.8, (0, -.60)), (1.15, (0, -.60))]); r.step('l', [(.02, .20, .05, -.50, .10), (.62, .84, -.05, -.10, .05)]); r.step('r', [(.18, .40, -.03, -.60, .09, -8), (.88, 1.06, .03, 0, .03, 8)])
    r.pelvis(d=np.stack([.03*k-.03*s2, -.07*k-.15*s2+.05*u, -.07*k+.02*s2], 1), rot=np.stack([18*k-10*s2, -18*k+16*s2, 6*k-7*s2], 1)); r.spine(np.stack([24*k-16*s2, -30*k+22*s2-14*u, 12*k-12*s2], 1)); r.head(np.stack([-20*k+20*s2, -34*k+26*s2-20*u, -18*k+22*s2], 1)+rattle(t, [(.09, 12), (.42, 10), (.8, 12)], 5))
    r.arm('r', np.stack([-26*k-10*s2, 28*k-16*s2, -66*k-24*s2-20*u], 1)); r.arm('l', np.stack([12*k, 22*k-12*s2, 54*k+6*s2+16*u], 1)); r.fore('l', -30*k+10*s2); r.fore('r', 22*k+16*u); return _flail(r, t, .7).keep_tip_up(.8, .11).clip(cancel=.95, steps=[.20, .40, .84, 1.06])
@clip
def parried():
    """the sword arm is flung up and wide, the chest is open for the riposte until ~1.25 s"""
    r = stand('parried', 1.8); t = r.ts; z = 0*t; k = bump(t, .0, .10, .30, .75); o = bump(t, .02, .16, 1.15, 1.72); wob = bump(t, .3, .5, 1.1, 1.4)*np.sin(2*np.pi*1.7*(t-.3)); c = bump(t, .22, .50, 1.1, 1.6)
    r.move([(0, (0, 0)), (.20, (-.05, -.26)), (.50, (-.06, -.42)), (1.2, (-.05, -.45)), (1.8, (0, -.45))]); r.step('r', [(.02, .22, -.10, -.42, .09, -14), (1.40, 1.62, .10, -.03, .04, 14)]); r.step('l', [(.26, .50, .05, -.45, .06), (1.60, 1.76, -.05, 0, .03)])
    r.pelvis(d=np.stack([-.03*o+.025*wob, -.04*o-.05*c, -.07*k], 1), rot=np.stack([-30*o, -12*k+3*c, 3*wob], 1)); r.spine(np.stack([-26*o+4*wob, -20*k-34*o+8*c, 6*o+5*wob], 1)); r.head(np.stack([46*o-8*wob, -14*k+18*c, -12*k+16*wob], 1)+rattle(t, [(.1, 12), (.5, 8)], 5))
    r.carry('l', DROOP+np.stack([.30*o, .02*o-.12*c, -.26*o], 1)+np.stack([z, .02*wob, z], 1), face=np.array(FACE)*(1-o[:, None])+np.array([.95, .3, -.1])*o[:, None])
    p, q = r.polar([(0, *polar0(r), 0), (.09, -58, .42, .10, -50, 44, 20), (.18, -46, .46, .42, -36, 74, 20), (.33, -48, .50, .32, -74, 38, 20), (.62, -44, .50, -.04, -58, -56, 6), (.86, -47, .50, .02, -66, -46, 8), (1.15, -44, .49, -.05, -58, -60, 6), (1.8, *polar0(r), 0)]); w0 = 1-bump(t, 0, .10, 1.35, 1.8); g = r.grip_path((0, .02, .05)); q = q*powr(q.inv()*R.from_quat(np.tile(frame(*HANG).as_quat(), (r.F, 1))), w0); p = p*(1-w0)[:, None]+g*w0[:, None]
    p, q = r.autoroll(p, q); r.weapon((p, q), floor=(.8, .05), erefR=(1., -.35, -.35)); r.wrists((62, 32, 100)); return finish(r, .8, 32, post=lambda c: bridge(c, [(0, .17, 10), (.30, .68), (1.14, 1.64, 6)]), hits=False, cancel=1.45, steps=[.50, .22, 1.76, 1.62])

# ---------------------------------------------------------------- the heap: strings cut / strings pulled
def _heap(r, wl, ws, wa, wh, ln=None):
    """weights (F,) of the collapsed pose: legs+pelvis, spine, arms, head"""
    t = r.ts; z = 0*t; py = r.pp[:, 1]; r.pelvis(d=np.stack([-.05*wl, (.155-py)*wl, -.06*wl], 1), rot=np.stack([-6*wl, 12*wl, 7*wl], 1))
    for sd, sg in (('l', 1), ('r', -1)):
        f = r.foot[sd]; f['pole'] = unit(f['pole']*(1-wl[:, None])+np.array([sg*1., .25, .35 if sg > 0 else .1])*wl[:, None]); r.footadd(sd, np.stack([sg*(-.02 if sg > 0 else .04)*wl, z, (.10 if sg > 0 else .26)*wl], 1), yaw=sg*34*wl); f['q'] = R.from_rotvec(f['q'].apply([0, 0, 1.])*np.radians(-sg*38*wl)[:, None])*f['q']; f['p'] = f['p']+np.stack([z, .0*wl, z], 1)
    r.spine(np.stack([12*ws, 62*ws, 10*ws], 1), w=(.34, .7, 1.)); r.head(np.stack([-24*wh, 26*wh, 26*wh], 1)); return r
def _heap_arms(r, wa, g0=None):
    X = r.solve_pos(); w = wa[:, None]; F = r.F; gl = lambda y: np.maximum(y, .055)
    p = np.stack([np.full(F, -.44), np.full(F, .055), np.full(F, .20)], 1); g = r.grip_path((0, .02, .05)); pos = g*(1-w)+p*w; pos[:, 1] = gl(pos[:, 1]); a, b = frame(*HANG), frame((-.55, -.015, .83), (.2, -.3, .1)); r.weapon((pos, R.concatenate([a*R.from_rotvec((a.inv()*b).as_rotvec()*x) for x in wa])), floor=(.8, .015), elR=-20)
    h = X[:, IX['spine_03']]+powr(r.D['spine_03'], .5).apply(DROOP); hl = np.array([.40, .24, .22]); r2 = h*(1-w)+hl*w; r2[:, 1] = np.maximum(r2[:, 1], .24*np.clip(3*wa, 0, 1)); C = powr(r.D['spine_03'], .5); r.carry('l', C.inv().apply(r2-X[:, IX['spine_03']]), face=np.array(FACE)*(1-w)+np.array([.75, .62, .2])*w, swivel=0.); return r
def _drop(t, t0, T, b=.05):
    """free fall 0->1 with one small bounce"""
    x = (t-t0)/T; y = np.where(x <= 0, 0, np.where(x < 1, np.clip(x, 0, 1)**2, 1)); tb = .10; xb = (t-t0-T)/tb; return y-b*np.where((xb > 0)&(xb < 1), 4*xb*(1-xb), 0)
def _death_pose(r):
    t = r.ts; return r
@clip
def death():
    r = stand('death', 1.6); t = r.ts; z = 0*t; k = bump(t, 0, .08, .30, .80); up = bump(t, .10, .24, .30, .62)
    r.move([(0, (0, 0)), (.18, (0, -.14)), (1.6, (0, -.16))]); r.step('r', [(.03, .2, 0, -.15, .05)]); r.step('l', [(.32, .56, 0, -.10, .02)]); r.pelvis(d=np.stack([z, .055*up, -.03*k], 1), rot=np.stack([16*k, -12*k-8*up, z], 1)); r.spine(np.stack([18*k, -30*k-26*up, 8*k], 1)); r.head(np.stack([-20*k, -20*k-26*up, -14*k], 1))
    wl, ws, wa, wh = _drop(t, .28, .36, .05), _drop(t, .33, .42, .07), _drop(t, .33, .46, .09), _drop(t, .42, .46, .10); _heap(r, wl, ws, wa, wh); r.head(rattle(t, [(.05, 12), (.64, 8), (.88, 14)], 21)); r.spine(rattle(t, [(.64, 7), (.78, 5)], 22)); _heap_arms(r, wa)
    r.arm('r', np.stack([z, 24*k, -34*k-24*up], 1)); r.arm('l', np.stack([z, 14*k, 34*k+24*up], 1)); r.keep_tip_up(.8, .015); return r.clip(steps=[.56, .20], fx=[dict(t=.28, id='strings_cut'), dict(t=.64, id='bones_clatter')])
@clip
def rise():
    r = stand('rise', 2.35); t = r.ts; z = 0*t; d = get('death'); tr = np.clip((t-.05)/.6, 0, 1)*(1-ease(t, .85, 1.3)); os = lambda a, b, o=.10: 1-ease(t, a, b)-o*bump(t, b-.06, b+.02, b+.04, b+.26)
    wl, ws, wa, wh = os(.62, 1.02, .07), os(1.08, 1.42, .16), os(.74, 1.36, .0), os(1.62, 1.80, .5); r.move(np.stack([z, -.16*(1-ease(t, .7, 1.1))+.16*0], 1)*0); r.step('l', [(.70, .95, 0, 0, .06)]); r.step('r', [(.86, 1.10, 0, 0, .07)])
    _heap(r, wl, ws, wa, wh); T = tr[:, None]; r.spine(T*np.stack([2.*np.sin(2*np.pi*11*t), 1.6*np.sin(2*np.pi*13*t+1), 2.2*np.sin(2*np.pi*9*t+2)], 1)+rattle(t, [(1.04, 6), (1.44, 9)], 31)); r.head(T*np.stack([4*np.sin(2*np.pi*8*t), 3*np.sin(2*np.pi*10*t), 5*np.sin(2*np.pi*12*t)], 1)+rattle(t, [(1.44, 14), (1.82, 16)], 32)+np.stack([z, 38*bump(t, .95, 1.3, 1.62, 1.72)-16*bump(t, 1.64, 1.74, 1.82, 2.1), 30*bump(t, .95, 1.3, 1.62, 1.72)-26*bump(t, 1.62, 1.76, 1.88, 2.15)], 1))
    _heap_arms(r, wa); cl = bump(t, 1.18, 1.40, 1.50, 1.85); r.clav('r', np.stack([z, z, -16*cl], 1)); r.clav('l', np.stack([z, z, 14*cl], 1)); r.arm('r', np.stack([z, z, -26*cl], 1)); r.arm('l', np.stack([z, z, 22*cl], 1)); r.keep_tip_up(.8, .015); return r.clip(fx=[dict(t=.05, id='bones_rattle'), dict(t=.66, id='assemble'), dict(t=1.72, id='head_snap')], cancel=2.05, steps=[.95, 1.10])
@clip
def alert():
    """the skull snaps to the intruder first, the body is hauled after it, blade raps twice on the shield"""
    r = stand('alert', 1.45); t = r.ts; z = 0*t; h = bump(t, .02, .10, 1.0, 1.4); u = bump(t, .18, .34, .98, 1.4); r1, r2 = bump(t, .50, .58, .58, .70), bump(t, .76, .84, .84, 1.0); hit = r1+r2
    r.pelvis(d=np.stack([z, .045*u, z], 1), rot=np.stack([6*u, -10*u, z], 1)); r.spine(np.stack([6*u+7*hit, -24*u+7*hit, z], 1)); r.head(np.stack([-14*h, -14*h+12*u, -20*h+10*u], 1)+rattle(t, [(.10, 14), (.36, 7), (.58, 6), (.84, 6)], 41))
    sh = np.array([.02, .10, .40]); w = u[:, None]; r.carry('l', DROOP*(1-w)+sh*w+np.stack([z, z, -.035*hit], 1), face=np.array(FACE)*(1-w)+np.array([.25, .2, .95])*w)
    X = r.solve_pos()[:, IX['spine_03']]; g = r.grip_path((0, .02, .05)); a = X+np.array([-.34, .02, .26]); b = X+np.array([-.24, .02, .40]); H = np.clip(hit, 0, 1)[:, None]; p = a*(1-H)+b*H; pos = g*(1-w)+p*w
    q = r.orient([(0, *HANG), (.18, *HANG), (.40, (-.35, .85, .35), (.6, -.1, .8)), (.50, (-.40, .88, .2), (.6, 0, .8)), (.58, (.62, .55, .56), (.7, -.5, -.2)), (.70, (-.30, .88, .3), (.6, 0, .8)), (.76, (-.40, .88, .2), (.6, 0, .8)), (.84, (.62, .55, .56), (.7, -.5, -.2)), (1.0, (-.15, .7, .7), (.3, -.7, .6)), (1.40, *HANG), (1.45, *HANG)]); r.weapon((pos, q)); return r.clip(fx=[dict(t=.10, id='head_snap'), dict(t=.58, id='shield_rap'), dict(t=.84, id='shield_rap')], cancel=1.1)

SPEED = dict(walk=1.0, run=4.4, strafe_l=.55, strafe_r=.55, walk_b=.6)
ORDER = ['idle', 'walk', 'run', 'strafe_l', 'strafe_r', 'walk_b', 'a1', 'a2', 'a3', 'guard', 'guard_hit', 'hit', 'stagger', 'parried', 'death', 'rise', 'alert']
FIT = lambda: fitter('bones', 'bonesword', 1.75/1.82, two=False)
def build(): return write_lib('bones', [get(n) for n in ORDER], SPEED, BL, fit=FIT())
def show(names, out, **k): sheet_([get(n) for n in names], out, **SH(**k))
