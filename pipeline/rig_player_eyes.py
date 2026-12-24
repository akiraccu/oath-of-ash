"""Eye slits of the Oathbound: cuts two narrow slits into the closed visor of player.glb (real depth: the plate is refined there and pushed 15 mm in), blackens them,
rolls a worn lip round them and puts a small ember on the bottom of each.   rig_player_eyes.py <in.glb> <out.glb>
Works on the finished file, so rig_player.py need not run again. Untouched vertices, joints and weights stay byte for byte."""
import sys, io, json, struct, numpy as np
from PIL import Image
from scipy.ndimage import distance_transform_edt
src, dst = sys.argv[1], sys.argv[2]
f = open(src, 'rb').read(); n = struct.unpack('<I', f[12:16])[0]; j = json.loads(f[20:20+n]); B = f[28+n:]
NC = {'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4,'MAT4':16}; DT = {5126:'<f4',5123:'<u2',5125:'<u4',5121:'u1'}
def acc(i):
    a = j['accessors'][i]; v = j['bufferViews'][a['bufferView']]; c = NC[a['type']]
    return np.frombuffer(B, DT[a['componentType']], a['count']*c, v.get('byteOffset',0)+a.get('byteOffset',0)).reshape(-1, c).copy()
pr = j['meshes'][0]['primitives'][0]; at = pr['attributes']
P, N, UV, J, W = [acc(at[k]) for k in ('POSITION','NORMAL','TEXCOORD_0','JOINTS_0','WEIGHTS_0')]; T = acc(pr['indices']).reshape(-1, 3).astype(int); P = P.astype(float); N = N.astype(float); UV = UV.astype(float)
# --- the slits, seen from the front (x, y in metres): inner end lower than the outer one, thin at both ends
MID = 0.0032; YI, YO = 1.6500, 1.6612; XI, XO = 0.0125, 0.0600; HALF = 0.0046; DEEP = 0.020
def sd(x, y):
    """signed distance to the nearer slit, metres, negative inside"""
    u = np.abs(x-MID); k = np.clip((u-XI)/(XO-XI), 0, 1); c = YI+(YO-YI)*k**1.25; h = HALF*(0.62+0.55*np.sin(np.pi*np.clip(k*0.92+0.12, 0, 1)))*(1-0.55*k**3)
    v = np.abs(y-c)-h; e = np.maximum(XI-u, u-XO); return np.where((v < 0) & (e < 0), np.maximum(v, e), np.hypot(np.maximum(v, 0), np.maximum(e, 0)))
key = lambda p: tuple(np.round(p*2e5).astype(int))
C = P[T].mean(1); zone = (C[:,1] > 1.60) & (C[:,1] < 1.71) & (C[:,2] > 0.02) & (np.abs(C[:,0]) < 0.11)
out = T[~zone].tolist(); act = T[zone].tolist(); P = list(P); N = list(N); UV = list(UV); J = list(J); W = list(W); n0 = len(P)
def goal(t):
    q = np.array([P[i] for i in t]); lo, hi = q.min(0), q.max(0); g = np.linspace(0, 1, 5); m = [q[0]*(1-a-b)+q[1]*a+q[2]*b for a in g for b in g if a+b <= 1.001]; m = np.array(m); d = np.abs(sd(m[:,0], m[:,1])).min(); ins = (sd(m[:,0], m[:,1]) < 0).any()
    return 0.0011 if d < 0.0030 else (0.0022 if ins or d < 0.006 else 9.0)
ever = set() # an edge split on one side is split on the other: no cracks
for it in range(90):
    mark = set()
    for t in act:
        e = [np.linalg.norm(P[t[a]]-P[t[(a+1)%3]]) for a in range(3)]; a = int(np.argmax(e))
        if e[a] > goal(t)*1.45: mark.add(frozenset((key(P[t[a]]), key(P[t[(a+1)%3]]))))
    ever |= mark; mark = ever
    if not any(frozenset((key(P[t[a]]), key(P[t[(a+1)%3]]))) in mark for t in act for a in range(3)): break
    mids = {}; nxt = []
    def mid(a, b):
        k = (a, b) if a < b else (b, a)
        if k not in mids:
            nn = N[a]+N[b]; P.append((P[a]+P[b])/2); N.append(nn/np.linalg.norm(nn)); UV.append((UV[a]+UV[b])/2); J.append(J[a]); W.append(W[a]); mids[k] = len(P)-1
        return mids[k]
    for t in act:
        e = [(np.linalg.norm(P[t[a]]-P[t[(a+1)%3]]), a) for a in range(3)]; todo = [a for _, a in sorted(e, reverse=True) if frozenset((key(P[t[a]]), key(P[t[(a+1)%3]]))) in mark]
        if not todo: nxt.append(t); continue
        a = todo[0]; i, k, o = t[a], t[(a+1)%3], t[(a+2)%3]; m = mid(i, k); nxt += [[i, m, o], [m, k, o]]
    act = nxt
print('rounds', it, 'triangles in the zone', len(act), 'new vertices', len(P)-n0)
P, N, UV, J, W = map(np.array, (P, N, UV, J, W)); act = np.array(act); P0 = P.copy(); used = np.unique(act)
# --- push in along the sight line; the lip rises half a millimetre
x, y, z = P0[used].T; d = sd(x, y); front = z > 0.03; ss = lambda a, b, t: (lambda q: q*q*(3-2*q))(np.clip((t-a)/(b-a), 0, 1))
inn = np.stack([-(x-MID)*2.2, 0*x, -np.ones_like(x)], 1); inn /= np.linalg.norm(inn, axis=1, keepdims=True)
P[used] += (inn*(DEEP*ss(0.0002, -0.0018, d))[:,None] + N[used]*(0.0005*ss(-0.0004, 0.0008, d)*ss(0.0042, 0.0012, d))[:,None])*front[:,None]
# normals of everything near the slits from the new surface, welded by position
near = used[(d < 0.0065) & front]; ks = {}; fn = np.cross(P[act[:,1]]-P[act[:,0]], P[act[:,2]]-P[act[:,0]])
for q in range(3):
    for v, w in zip(act[:,q], fn): k = key(P0[v]); ks[k] = ks.get(k, 0)+w
for v in near: w = ks[key(P0[v])]; dd = float(sd(P0[v,0], P0[v,1])); g = w/max(np.linalg.norm(w), 1e-12); b = float(ss(0.0065, 0.004, dd)); q = N[v]*(1-b)+g*b; N[v] = q/np.linalg.norm(q)
T2 = np.vstack([np.array(out), act]).astype('<u4')
# --- paint: position of every texel of the zone
img = [None]*len(j['images'])
for i in range(len(img)): v = j['bufferViews'][j['images'][i]['bufferView']]; img[i] = B[v.get('byteOffset',0):v.get('byteOffset',0)+v['byteLength']]
S = 2048; alb, orm, nrm = [np.array(Image.open(io.BytesIO(img[i])).convert('RGB')).astype(float) for i in range(3)]; em = np.zeros((S, S, 3)); pos = np.zeros((S, S, 3)); hit = np.zeros((S, S), bool)
for t in T2[len(out):].tolist()+T[zone].tolist():
    q = UV[t]*S-0.5; a0 = np.floor(q.min(0)-1).astype(int); a1 = np.ceil(q.max(0)+1).astype(int); gx, gy = np.meshgrid(np.arange(a0[0], a1[0]+1), np.arange(a0[1], a1[1]+1)); D = (q[1,1]-q[2,1])*(q[0,0]-q[2,0])+(q[2,0]-q[1,0])*(q[0,1]-q[2,1])
    if abs(D) < 1e-9: continue
    a = ((q[1,1]-q[2,1])*(gx-q[2,0])+(q[2,0]-q[1,0])*(gy-q[2,1]))/D; b = ((q[2,1]-q[0,1])*(gx-q[2,0])+(q[0,0]-q[2,0])*(gy-q[2,1]))/D; c = 1-a-b; ok = (a > -0.02) & (b > -0.02) & (c > -0.02) & (gx >= 0) & (gy >= 0) & (gx < S) & (gy < S); pos[gy[ok], gx[ok]] = (a[...,None]*P0[t[0]]+b[...,None]*P0[t[1]]+c[...,None]*P0[t[2]])[ok]; hit[gy[ok], gx[ok]] = True
# the old painted sockets (wide dark ovals) become plain plate again: colour, roughness and relief of the brow 44 mm further up
G = 0.0005; gw, gh = 480, 480; fuv = np.full((gh, gw, 2), np.nan); fz = np.full((gh, gw), -9.)
for t in T[zone | ((C[:,1] > 1.60) & (C[:,1] < 1.80) & (C[:,2] > 0.0) & (np.abs(C[:,0]) < 0.12))]:
    q = P0[t]; qx = (q[:,0]+0.12)/G; qy = (1.80-q[:,1])/G; a0 = [max(0, int(qx.min())), max(0, int(qy.min()))]; a1 = [min(gw-1, int(qx.max())+1), min(gh-1, int(qy.max())+1)]
    if a1[0] < a0[0] or a1[1] < a0[1]: continue
    gx, gy = np.meshgrid(np.arange(a0[0], a1[0]+1), np.arange(a0[1], a1[1]+1)); D = (qy[1]-qy[2])*(qx[0]-qx[2])+(qx[2]-qx[1])*(qy[0]-qy[2])
    if abs(D) < 1e-9: continue
    a = ((qy[1]-qy[2])*(gx-qx[2])+(qx[2]-qx[1])*(gy-qy[2]))/D; b = ((qy[2]-qy[0])*(gx-qx[2])+(qx[0]-qx[2])*(gy-qy[2]))/D; c = 1-a-b; zz = a*q[0,2]+b*q[1,2]+c*q[2,2]; ok = (a > -1e-3) & (b > -1e-3) & (c > -1e-3) & (zz > fz[gy, gx]); fz[gy[ok], gx[ok]] = zz[ok]; fuv[gy[ok], gx[ok]] = (a[...,None]*UV[t[0]]+b[...,None]*UV[t[1]]+c[...,None]*UV[t[2]])[ok]
xx, yy, zz = pos[...,0], pos[...,1], pos[...,2]; w = np.zeros((S, S))
for ex, ey, tilt in ((-0.0395, 1.6520, -12.0), (0.0425, 1.6530, 12.0)):
    ca, sa = np.cos(np.radians(tilt)), np.sin(np.radians(tilt)); dx, dy = xx-ex, yy-ey; e = np.hypot((dx*ca+dy*sa)/0.036, (-dx*sa+dy*ca)/0.0215); w = np.maximum(w, np.clip((1.28-e)/0.26, 0, 1))
w = w*w*(3-2*w)*(hit & (zz > 0.03)); m = w > 0; gi = np.clip(((1.80-(yy[m]+0.044))/G).astype(int), 0, gh-1); gj = np.clip(((xx[m]+0.12)/G).astype(int), 0, gw-1); suv = fuv[gi, gj]; good = ~np.isnan(suv[:,0]); su = np.clip((suv*S).astype(np.int64, casting='unsafe'), 0, S-1); print('repainted texels', m.sum(), 'without a source', (~good).sum())
for im in (alb, orm, nrm): v = im[m]; k = (w[m]*good)[:,None]; im[m] = v*(1-k)+im[np.where(good, su[:,1], 0), np.where(good, su[:,0], 0)]*k
X, Y, Z = pos[...,0], pos[...,1], pos[...,2]; D = np.where(hit & (Z > 0.03), sd(X, Y), 1.0); rng = np.random.default_rng(3); sm = lambda a, b, t: (lambda q: q*q*(3-2*q))(np.clip((t-a)/(b-a), 0, 1))
dark = sm(0.0004, -0.0006, D)[...,None]; soot = (np.exp(-np.maximum(D, 0)/0.0040)*0.62*hit*(D < 0.05))[...,None]; lip = (sm(-0.0002, 0.0004, D)*sm(0.0022, 0.0010, D))[...,None]
alb = alb*(1-soot*(1-lip*0.25)); alb = alb*(1-dark)+np.array([5,5,6])*dark; orm = orm*(1-dark)+np.array([60,250,0])*dark; orm[...,1] = np.clip(orm[...,1]+soot[...,0]*70*(1-lip[...,0]), 0, 255); flat = np.array([128,128,255.]); nrm = nrm*(1-dark)+flat*dark
u = np.abs(X-MID); k = (u-XI)/(XO-XI); cy = YI+(YO-YI)*np.clip(k, 0, 1)**1.25; g = np.exp(-((u-0.0345)/0.0042)**2-((Y-cy)/0.0019)**2); halo = np.exp(-((u-0.0345)/0.0105)**2-((Y-cy)/0.0040)**2); ins = dark[...,0]*hit*(np.abs(X-MID) < 0.08)*(D < 0.01)
em = (np.array([150,205,255])*(g**1.3)[...,None]+np.array([34,84,150])*(halo*0.60)[...,None])*ins[...,None]
# grow the islands a little so that mipmaps do not pull in foreign colours
def enc(a, q, sub=0): o = io.BytesIO(); Image.fromarray(np.clip(a+0.5, 0, 255).astype('u1')).save(o, 'JPEG', quality=q, subsampling=sub); return o.getvalue()
img[0], img[1], img[2], img[3] = enc(alb, 95), enc(orm, 93), enc(nrm, 95), enc(em, 92, 2)
j['materials'][0]['extensions']['KHR_materials_emissive_strength']['emissiveStrength'] = 2.2
# --- write: same accessors, new arrays
new = {at['POSITION']: P.astype('<f4'), at['NORMAL']: N.astype('<f4'), at['TEXCOORD_0']: UV.astype('<f4'), at['JOINTS_0']: J.astype('<u2'), at['WEIGHTS_0']: W.astype('<f4'), pr['indices']: T2.reshape(-1, 1)}
views = {j['accessors'][i]['bufferView']: a for i, a in new.items()}; ivs = {j['images'][i]['bufferView']: img[i] for i in range(len(img))}; blob = b''
for i, v in enumerate(j['bufferViews']):
    b = views[i].tobytes() if i in views else (ivs[i] if i in ivs else B[v.get('byteOffset',0):v.get('byteOffset',0)+v['byteLength']]); blob += b'\0'*(-len(blob) % 4); v['byteOffset'] = len(blob); v['byteLength'] = len(b); blob += b
for i, a in new.items(): j['accessors'][i]['count'] = len(a)
j['accessors'][at['POSITION']]['min'] = P.min(0).astype('f4').tolist(); j['accessors'][at['POSITION']]['max'] = P.max(0).astype('f4').tolist(); blob += b'\0'*(-len(blob) % 4); j['buffers'][0]['byteLength'] = len(blob); js = json.dumps(j, separators=(',', ':')).encode(); js += b' '*(-len(js) % 4)
open(dst, 'wb').write(b'glTF'+struct.pack('<II', 2, 28+len(js)+len(blob))+struct.pack('<II', len(js), 0x4E4F534A)+js+struct.pack('<II', len(blob), 0x004E4942)+blob); print('wrote', dst, len(P), 'vertices', len(T2), 'triangles', len(blob)//1024, 'KB')
