"""Gaits: exact ground contact (a planted foot moves at precisely -speed), biomechanical swing paths, hips/ribcage counter-rotation, and one carried upper body per stance."""
from anim_loco_rig import *
from scipy.interpolate import CubicSpline, PchipInterpolator
PI2 = 2*np.pi; ANK = REST['foot_l'][1]; RB = REST['ball_l']-REST['foot_l']; HEEL = np.array([0, -ANK, -.055])
class DT:
    """dense per-frame track (array or Rotation) that quacks like animkit.Track"""
    def __init__(s, v): s.v = v
    def eval(s, ts, loop=False): return s.v
def pper(k, v):
    """periodic (0..1) monotone curve through keys"""
    k = np.asarray(k, float); v = np.asarray(v, float); K = np.r_[k-1, k, k+1]; V = np.r_[v, v, v]; f = PchipInterpolator(K, V); return lambda x: f(np.mod(x, 1.))
# keys: stance = [(fraction of stance, pitch)], swing = [(fraction of swing, along, ankle height, outward bulge)], spitch = [(fraction of swing, pitch)], toe = [(fraction of swing, bend)]
GAIT = {
 'walk': dict(F=64, V=1.40, D=.60, z0=.345, stance=[(0, -20), (.10, -9), (.19, 0), (.52, 0), (.66, 9), (.82, 28), (1, 52)],
    swing=[(.17, -.415, .262, .0), (.42, -.055, .205, .004), (.68, .255, .150, .004), (.88, .372, .146, .0)], spitch=[(.10, 60), (.28, 42), (.5, 12), (.7, -9), (.88, -19)], toe=[(.18, 14), (.5, 4), (.8, 14)], vy=-.25,
    pel=dict(y=-.049, ay=.018, py=.30, sway=.026, yaw=6.5, roll=3.8, proll=.13, pitch=4, apitch=.8, z=.016), chest=dict(yaw=5.5, pitch=4, apitch=1.0)),
 'jog': dict(F=42, V=4.10, D=.285, z0=.292, stance=[(0, -9), (.12, 0), (.36, 0), (.62, 17), (.82, 38), (1, 57)],
    swing=[(.13, -.60, .345, .0), (.31, -.485, .475, .0), (.50, -.115, .405, .0), (.68, .245, .285, .0), (.86, .400, .215, .0)], spitch=[(.10, 72), (.28, 78), (.48, 52), (.68, 12), (.86, -11)], toe=[(.16, 12), (.5, 4), (.85, 10)], vy=-.9,
    pel=dict(y=-.058, ay=-.036, py=.145, sway=.012, yaw=8.5, roll=4.5, proll=.12, pitch=11, apitch=1.8, z=.035), chest=dict(yaw=9.5, pitch=8, apitch=2.4)),
 'sprint': dict(F=34, V=6.60, D=.222, z0=.300, stance=[(0, 6), (.10, 3), (.30, 4), (.6, 24), (.82, 44), (1, 60)],
    swing=[(.12, -.635, .385, .0), (.29, -.545, .565, .0), (.49, -.10, .490, .0), (.67, .325, .400, .0), (.85, .470, .275, .0)], spitch=[(.10, 76), (.28, 80), (.48, 58), (.67, 14), (.86, -4)], toe=[(.16, 12), (.5, 4), (.85, 10)], vy=-1.2,
    pel=dict(y=-.056, ay=-.027, py=.12, sway=.008, yaw=10.5, roll=5, proll=.10, pitch=17, apitch=2, z=.055), chest=dict(yaw=12, pitch=13, apitch=2.4)),
}
GAIT['walk_b'] = {**GAIT['walk'], **dict(V=1.10, D=.62, z0=.415, stance=[(0, 30), (.14, 15), (.30, 0), (.80, 0), (.92, -5), (1, -12)],
    swing=[(.18, -.315, .165, .0), (.45, .02, .205, .004), (.72, .335, .215, .004), (.90, .44, .20, .0)], spitch=[(.15, -14), (.35, -4), (.6, 14), (.85, 28)], toe=[(.3, 6), (.7, 6), (.95, 24)], vy=-.22)}
GAIT['walk_b']['pel'] = {**GAIT['walk']['pel'], 'y': -.062, 'ay': .013, 'yaw': 5, 'pitch': 4, 'z': -.005}
GAIT['jog_b'] = {**GAIT['jog'], **dict(V=2.80, D=.36, z0=.415, stance=[(0, 34), (.16, 20), (.38, 4), (.55, 0), (.86, 0), (1, -6)],
    swing=[(.15, -.355, .185, .0), (.38, -.10, .300, .0), (.62, .28, .335, .0), (.84, .465, .255, .0)], spitch=[(.15, -6), (.38, 14), (.62, 40), (.85, 42)], toe=[(.3, 6), (.7, 8), (.95, 26)], vy=-.6)}
GAIT['jog_b']['pel'] = {**GAIT['jog']['pel'], 'y': -.078, 'ay': -.024, 'py': .18, 'yaw': 6, 'pitch': 7, 'z': -.02}
GAIT['walk_s'] = {**GAIT['walk'], **dict(V=1.20, D=.60, z0=.345, stance=[(0, -7), (.12, 0), (.58, 0), (.74, 10), (.88, 24), (1, 40)],
    swing=[(.17, -.40, .225, .0), (.42, -.055, .235, .010), (.68, .245, .190, .010), (.88, .36, .140, .0)], spitch=[(.12, 44), (.32, 30), (.55, 10), (.75, -4), (.9, -8)])}
GAIT['walk_s']['pel'] = {**GAIT['walk']['pel'], 'y': -.066, 'ay': .014, 'sway': .012, 'yaw': 5, 'pitch': 4, 'z': 0}
GAIT['jog_s'] = {**GAIT['jog'], **dict(V=3.60, D=.292, z0=.275, stance=[(0, 4), (.14, 0), (.40, 0), (.64, 15), (.84, 34), (1, 52)],
    swing=[(.13, -.545, .315, .0), (.31, -.43, .430, .0), (.50, -.10, .395, .008), (.68, .225, .290, .008), (.86, .365, .200, .0)])}
GAIT['jog_s']['pel'] = {**GAIT['jog']['pel'], 'y': -.068, 'ay': -.032, 'yaw': 7, 'pitch': 7, 'z': 0, 'sway': .006}

def foot_path(g, side, ph, theta, fyaw, lane):
    """-> ankle pos (F,3), rot, ball rot, planted mask. ph = cycle phase (0 = this foot touches down). lane = (x,z) of the foot's track under the hips"""
    T = g['F']/60; D = g['D']; VT = g['V']*T; d = np.array([np.sin(np.radians(theta)), 0, np.cos(np.radians(theta))]); e = np.array([np.cos(np.radians(theta)), 0, -np.sin(np.radians(theta))])*(1 if side == 'l' else -1); L = np.array([lane[0], 0, lane[1]]); Y = ry(np.array([fyaw]))[0]
    ks = [(a*D, p) for a, p in g['stance']]+[(D+u*(1-D), p) for u, p in g['spitch']]; pit = pper(*zip(*ks)); off = g['stance'][-1][1]; on = g['stance'][0][1]
    te = [(D, max(off, 0)*.9)]+[(D+u*(1-D), v) for u, v in g['toe']]+[(.999, max(on, 0)+ (6 if on <= 0 else 0))]; toe_sw = PchipInterpolator(*zip(*te))
    def stance(s):
        s = np.atleast_1d(s); p = pit(s); q = Y@rx(p); piv = np.where(p[:, None] > 0, RB, HEEL); a0 = L+[0, ANK, 0]+np.outer(g['z0']-VT*s, d); return a0+piv@Y.T-ap(q, piv)
    h = 1e-3; A, B = stance(D)[0], stance(0.)[0]; vA = (stance(D)[0]-stance(D-h)[0])/h; vB = (stance(h)[0]-stance(0.)[0])/h; vB = np.array([vB[0]*.55, g['vy']*T, vB[2]*.55]); vA = vA*[.8, 1, .8]
    k = [D]+[D+u*(1-D) for u, *_ in g['swing']]+[1.]; v = np.stack([A]+[L+d*a+e*b+[0, y, 0] for _, a, y, b in g['swing']]+[B]); sp = CubicSpline(k, v, bc_type=((1, vA), (1, vB)))
    ph = np.mod(ph, 1.); on_ = ph <= D+1e-9; pos = np.where(on_[:, None], stance(np.minimum(ph, D)), sp(ph)); p = pit(ph); rot = Y@rx(p); toe = np.where(on_, np.maximum(p, 0), toe_sw(np.clip(ph, D, .999))); toe = np.where(on_ & (p <= 0), 5*np.clip(-p/9, 0, 1), toe)
    return pos, rot, rot@rx(-toe), on_
class Body:
    """hips + ribcage + head of a gait, as functions of the cycle phase (0 = left foot touches down)"""
    def __init__(s, g, theta=0., hyaw=0., twist=1., lean=(0, 0)):
        s.g, s.th, s.hy = g, theta, hyaw; p, c = g['pel'], g['chest']; s.p, s.c = p, c; s.al = np.cos(np.radians(theta-hyaw)); s.lean = lean; s.tw = twist
        s.dy = lambda x: p['y']+p['ay']*np.cos(PI2*2*(x-p['py']))
        dd = np.radians(theta); s.sway = lambda x: p['sway']*np.cos(PI2*(x-g['D']/2))
        s.pyaw = lambda x: hyaw-p['yaw']*s.al*np.cos(PI2*(x-.015)); s.proll = lambda x: p['roll']*np.cos(PI2*(x-p['proll'])); s.ppitch = lambda x: p['pitch']+lean[0]+p['apitch']*np.cos(PI2*2*(x-.05))
        s.cyaw = lambda x: hyaw*(1-twist)+c['yaw']*s.al*np.cos(PI2*(x-.045)); s.cpitch = lambda x: p['pitch']+c['pitch']+lean[1]+c['apitch']*np.cos(PI2*2*(x-.17)); s.croll = lambda x: -.35*p['roll']*np.cos(PI2*(x-p['proll']-.04))
    def tracks(s, ph, look=(0, 0)):
        o = {}; F = len(ph); d = np.radians(s.th); sx = s.sway(ph)
        o['pelvis'] = np.stack([sx*abs(np.cos(d)) , s.dy(ph), s.p['z']+.010*np.sin(PI2*2*(ph-.02))*np.cos(d)], 1); o['pelvis'][:, 2] += 0
        roll = s.proll(ph); lx = s.p['pitch']*0
        pq = ry(s.pyaw(ph))@rx(s.ppitch(ph))@rz(roll); cq = ry(s.cyaw(ph))@rx(s.cpitch(ph))@rz(s.croll(ph)); hq = ry(look[0]+.12*s.c['yaw']*np.cos(PI2*(ph-.12)))@rx(look[1]+s.cpitch(ph)*.22+.6*np.cos(PI2*2*(ph-.3)))@rz(.3*s.croll(ph)); e = lambda M: R.from_matrix(M).as_euler('YXZ', degrees=True)
        o['pelvis_rot'] = e(pq); o['chest'] = e(pq.transpose(0, 2, 1)@cq); o['head'] = e(cq.transpose(0, 2, 1)@hq); return o
    def carry(s, p0, q0, ph, lag=.03, kr=1., kp=1.):
        """a point/orientation hanging from the ribcage: follows its bob, sway and yaw a moment later"""
        x = ph-lag; Y = ry((s.cyaw(x)-s.hy*(1-s.tw))*kr); c = np.array([0, 1.2, .02]); P = c+ap(Y, np.asarray(p0)-c)+np.stack([s.sway(x)*abs(np.cos(np.radians(s.th)))*kp, (s.dy(x)-s.p['y'])*kp, 0*x], 1); return P, R.from_matrix(Y@q0.as_matrix())
def osc(q, ax, amp, ph, lag, k=1): return R.from_rotvec(np.radians(amp*np.cos(PI2*k*(ph-lag)))[:, None]*np.asarray(ax, float))*q
def legs(g, ph, theta, hyaw, fyaw, width=.089, splay=5):
    F = {}; on = {}; h = np.radians(hyaw)
    for t, o, sg in (('l', 0., 1), ('r', .5, -1)):
        *f, on[t] = foot_path(g, t, ph-o, theta, fyaw+splay*sg, (sg*width*np.cos(h), -sg*width*np.sin(h))); F[t] = tuple(f)
    return F, on
