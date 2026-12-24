"""Fast offscreen contact sheets (moderngl): skins in numpy, draws every tile in one context. Seconds, not minutes."""
import numpy as np, moderngl, io
from PIL import Image, ImageDraw
from gltf_kit import *
_ctx = None
def ctx():
    global _ctx
    if _ctx is None: _ctx = moderngl.create_standalone_context()
    return _ctx
VS = '''#version 330
uniform mat4 VP; uniform int flatten_; in vec3 p; in vec3 n; in vec2 uv; in vec3 c; out vec3 N; out vec3 C; out vec2 T; out vec3 W;
void main(){ vec3 q=p; if(flatten_==1){ vec3 L=normalize(vec3(.45,1.,.35)); q=p-L*(p.y/L.y); q.y=.004;} N=n; C=c; T=uv; W=q; gl_Position=VP*vec4(q,1.); }'''
FS = '''#version 330
uniform int flatten_; uniform int textured; uniform sampler2D tex; uniform vec3 eye; in vec3 N; in vec3 C; in vec2 T; in vec3 W; out vec4 o;
void main(){ if(flatten_==1){o=vec4(.03,.035,.045,1.);return;} vec3 n=normalize(N); if(!gl_FrontFacing) n=-n; vec3 b=C; if(textured==1) b*=texture(tex,T).rgb*1.5;
 float k=max(dot(n,normalize(vec3(.45,.9,.55))),0.); float f=max(dot(n,normalize(vec3(-.6,.2,-.5))),0.); float h=.5+.5*n.y; vec3 v=eye; float r=pow(1.-max(dot(n,v),0.),3.);
 vec3 c=b*(vec3(1.,.95,.88)*k*.95+vec3(.35,.5,.8)*f*.35+mix(vec3(.13,.13,.16),vec3(.3,.34,.42),h)*.75)+vec3(.35,.42,.5)*r*.25; o=vec4(pow(c,vec3(1./1.6)),1.);}'''
def _vn(P, I):
    T = I.reshape(-1, 3); fn = np.cross(P[T[:, 1]]-P[T[:, 0]], P[T[:, 2]]-P[T[:, 0]]); N = np.zeros_like(P)
    for k in range(3): np.add.at(N, T[:, k], fn)
    return N/np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-9)
def load_body(path, skel=None, joints_only=True):
    """-> list of prims dict(P,N,UV,I,J,W,color,tex) with J remapped to skel order"""
    g = Glb(path); N = g.j['nodes']; out = []; J = [N[i]['name'] for i in g.j['skins'][0]['joints']]; skel = skel or load_skeleton(path); mp = np.array([skel.ix[x] for x in J])
    for m in g.j['meshes']:
        for p in m['primitives']:
            at = p['attributes']; P = np.array(g.acc(at['POSITION']), float)
            if len(P) < 4: continue
            w = np.array(g.acc(at['WEIGHTS_0']), float); w /= np.maximum(w.sum(1, keepdims=True), 1e-9); mt = g.j.get('materials', [{}])[p.get('material', 0)] if g.j.get('materials') else {}; pb = mt.get('pbrMetallicRoughness', {}); tx = None
            if 'baseColorTexture' in pb: tx = Image.open(io.BytesIO(g.image(g.j['textures'][pb['baseColorTexture']['index']]['source'])[0])).convert('RGB').resize((1024, 1024))
            out.append(dict(P=P, N=np.array(g.acc(at['NORMAL']), float), UV=np.array(g.acc(at['TEXCOORD_0'])) if 'TEXCOORD_0' in at else np.zeros((len(P), 2)), I=np.array(g.acc(p['indices'])).astype('u4'), J=mp[np.array(g.acc(at['JOINTS_0'])).astype(int)], W=w, color=pb.get('baseColorFactor', [.62, .55, .45, 1])[:3] if tx is None else (1, 1, 1), tex=tx))
    return out, skel
def skin_mats(skel, rot, t):
    P0, Q0 = skel.fk(); P, Q = skel.fk(rot, t); A = R.from_quat(Q0).as_matrix(); B = R.from_quat(Q).as_matrix(); M = np.zeros((len(P), 3, 4)); M[:, :, :3] = B@A.transpose(0, 2, 1); M[:, :, 3] = P-np.einsum('nij,nj->ni', M[:, :, :3], P0); return M, P, Q
def skin(prim, M):
    B = np.einsum('vk,vkij->vij', prim['W'], M[prim['J']]); return np.einsum('vij,vj->vi', B[:, :, :3], prim['P'])+B[:, :, 3], np.einsum('vij,vj->vi', B[:, :, :3], prim['N'])
VIEWS = {'side': (-1, .06, 0), 'side_l': (1, .06, 0), 'front': (0, .06, 1), 'back': (0, .1, -1), 'q': (-.7, .18, .72), 'qb': (-.6, .22, -.78), 'top': (0, 1, -.001)}
def draw(prims_world, view, center, half, size, floor=True):
    """prims_world: list of (P,N,UV,I,color,tex). ortho view dir -> PIL image"""
    c = ctx(); d = np.array(VIEWS[view] if isinstance(view, str) else view, float); d /= np.linalg.norm(d); up = np.array([0, 1., 0]) if abs(d[1]) < .99 else np.array([0, 0, 1.]); r = np.cross(up, d); r /= np.linalg.norm(r); u = np.cross(d, r)
    V = np.eye(4); V[0, :3], V[1, :3], V[2, :3] = r, u, d; V[:3, 3] = -V[:3, :3]@center; Pm = np.diag([1/half, 1/half, -1/50, 1.]); VP = (Pm@V).T.astype('f4').tobytes()
    if not hasattr(draw, 'prog'): draw.prog = c.program(VS, FS)
    pr = draw.prog; ms = c.renderbuffer((size, size), 4, samples=4); dp = c.depth_renderbuffer((size, size), samples=4); fb = c.framebuffer(ms, dp); tx = c.texture((size, size), 4); f2 = c.framebuffer(tx); fb.use(); fb.clear(.16, .175, .2, 1.); c.enable(moderngl.DEPTH_TEST); c.disable(moderngl.CULL_FACE); pr['VP'].write(VP); pr['eye'].value = tuple(d)
    def vao(P, N, UV, I, col): b = c.buffer(np.hstack([P, N, UV, np.tile(col, (len(P), 1))]).astype('f4').tobytes()); i = c.buffer(np.asarray(I).astype('u4').tobytes()); return c.vertex_array(pr, [(b, '3f 3f 2f 3f', 'p', 'n', 'uv', 'c')], i), b, i
    junk = []
    if floor:
        L = []; g0 = np.floor(center[[0, 2]]); w = .006*half
        for k in range(-7, 8):
            for ax in (0, 1):
                a = np.array([g0[0]+(k if ax == 0 else -7), -.002, g0[1]+(k if ax else -7)]); e = np.array([1., 0, 0]) if ax else np.array([0, 0, 1.]); s = np.array([0, 0, w]) if ax else np.array([w, 0, 0]); L += [a, a+e*14, a+e*14+s, a, a+e*14+s, a+s]
        L = np.array(L); v = vao(L, np.tile([0, 1., 0], (len(L), 1)), np.zeros((len(L), 2)), np.arange(len(L)), (.28, .3, .34)); pr['flatten_'].value = 0; pr['textured'].value = 0; v[0].render(); junk += v
    for P, N, UV, I, col, tex in prims_world:
        v = vao(P, N, UV, I, col); junk += v
        if floor and d[1] > .03: pr['flatten_'].value = 1; pr['textured'].value = 0; v[0].render()
        pr['flatten_'].value = 0; pr['textured'].value = int(tex is not None)
        if tex is not None:
            t = c.texture(tex.size, 3, tex.tobytes()); t.build_mipmaps(); t.use(0); junk.append(t)
        v[0].render()
    c.copy_framebuffer(f2, fb); im = Image.frombytes('RGBA', (size, size), f2.read(components=4)).transpose(Image.FLIP_TOP_BOTTOM).convert('RGB')
    for x in junk+[fb, f2, ms, dp, tx]: x.release()
    return im, (r, u)
def _tube(l0, l1, w, d): 
    v = np.array([[x, y, z] for y in (l0, l1) for x, z in ((w, 0), (0, d), (-w, 0), (0, -d))], float); I = np.array([0, 1, 5, 0, 5, 4, 1, 2, 6, 1, 6, 5, 2, 3, 7, 2, 7, 6, 3, 0, 4, 3, 4, 7, 4, 5, 6, 4, 6, 7, 0, 2, 1, 0, 3, 2]); return v[I], np.arange(36)
def load_static(path):
    g = Glb(path); o = []
    par = g.parents()
    def G(i): x = g.j['nodes'][i]; M = np.eye(4); M[:3, :3] = R.from_quat(x.get('rotation', [0, 0, 0, 1])).as_matrix()*np.array(x.get('scale', [1, 1, 1])); M[:3, 3] = x.get('translation', [0, 0, 0]); return G(par[i])@M if i in par else M
    for i, nd in enumerate(g.j['nodes']):
        if 'mesh' in nd:
            M = G(i)
            for p in g.j['meshes'][nd['mesh']]['primitives']:
                at = p['attributes']; P = np.array(g.acc(at['POSITION']), float)@M[:3, :3].T+M[:3, 3]; N = np.array(g.acc(at['NORMAL']), float)@M[:3, :3].T; mt = g.j['materials'][p['material']] if 'material' in p else {}; pb = mt.get('pbrMetallicRoughness', {}); tx = None
                if 'baseColorTexture' in pb: tx = Image.open(io.BytesIO(g.image(g.j['textures'][pb['baseColorTexture']['index']]['source'])[0])).convert('RGB').resize((1024, 1024))
                o.append((P, N, np.array(g.acc(at['TEXCOORD_0'])) if 'TEXCOORD_0' in at else np.zeros((len(P), 2)), np.array(g.acc(p['indices'])), pb.get('baseColorFactor', [1, 1, 1, 1])[:3], tx))
    return o
def sheet(clips, out, char=None, weapon=None, blade=1.0, grip=.12, off=None, off_bone='weapon_l', n=12, views=('q', 'side'), size=230, scale=1., frames=None, bone='weapon_r', trail=True, half=None):
    """clips x views rows, n columns. char/weapon/off = glb paths (default: mannequin + proxy blade with a RED cutting edge)."""
    body, bs = load_body(char or UAL2); W = Image.new('RGB', (size*n, (size+14)*len(clips)*len(views))); dr = ImageDraw.Draw(W); row = 0; P0 = bs.fk()[0]; hgt = P0[bs.ix['Head'], 1]+.25*scale; half = half or hgt*.8
    wp = load_static(weapon) if weapon else None; of = load_static(off) if off else None; sk2 = None
    for c in clips:
        fr = frames or [int(round((c.frames-1)*k/(n-1))) for k in range(n)]; tiles = []; tips = []; cs = c.skel; ms = P0[bs.ix['pelvis'], 1]/.917
        for f in range(c.frames):
            r, t = c.pose(f)
            rot = np.array([r[cs.ix[nm]] if nm in cs.ix else bs.r[i] for i, nm in enumerate(bs.names)]); tt = bs.t.copy()
            for b in c.pos:
                if b in bs.ix: tt[bs.ix[b]] = t[cs.ix[b]]*(ms if b in ('pelvis', 'root') and char else 1)
            if f in fr or trail:
                P, Q = bs.fk(rot, tt)
                if bone in bs.ix: wq, wx = R.from_quat(Q[bs.ix[bone]]), P[bs.ix[bone]]
                elif bone in cs.ix: h = 'hand_'+bone[-1]; hq = R.from_quat(Q[bs.ix[h]]); i = cs.ix[bone]; wq, wx = hq*R.from_quat(r[i]), P[bs.ix[h]]+hq.apply(t[i])
                else: wq = None
                if wq is not None: tips.append(wx+wq.apply([0, blade, 0]))
            if f in fr:
                M = skin_mats(bs, rot, tt)[0]; pw = [(*skin(p, M), p['UV'], p['I'], p['color'], p['tex']) for p in body]
                if wq is not None and (weapon or blade):
                    if wp: pw += [(wq.apply(a)+wx, wq.apply(b), u, i, col, tx) for a, b, u, i, col, tx in wp]
                    else:
                        for a, b, w, d_, col, ox in ((.02, blade, .026*scale, .006*scale, (.7, .78, .9), 0), (-grip, .02, .016*scale, .016*scale, (.25, .15, .08), 0), (.05, blade*.96, .008*scale, .009*scale, (1, .08, .05), .024*scale), (.0, .03, .09*scale, .014*scale, (.5, .45, .3), 0)):
                            v, I = _tube(a, b, w, d_); v = v+[ox, 0, 0]; pw.append((wq.apply(v)+wx, _vn(wq.apply(v), I), np.zeros((36, 2)), I, col, None))
                if of:
                    hb = off_bone if off_bone in bs.ix else None
                    if hb: oq, ox_ = R.from_quat(Q[bs.ix[hb]]), P[bs.ix[hb]]; pw += [(oq.apply(a)+ox_, oq.apply(b), u, i, col, tx) for a, b, u, i, col, tx in of]
                tiles.append((f, pw, np.array([P[bs.ix['pelvis'], 0], hgt*.6, P[bs.ix['pelvis'], 2]])))
        for vw in views:
            y0 = row*(size+14); dr.text((4, y0+1), f'{c.name} [{vw}] {c.length:.2f}s', fill=(255, 220, 90))
            for k, (f, pw, ce) in enumerate(tiles[:n]):
                im, (r_, u_) = draw(pw, vw, ce, half, size); q = ImageDraw.Draw(im)
                if trail and tips and f > 0: q.line([(size/2+float((p-ce)@r_)*size/2/half, size/2-float((p-ce)@u_)*size/2/half) for p in tips[max(0, f-24):f+1]], fill=(255, 150, 60), width=2)
                q.text((3, 3), f'{f/c.fps:.2f}', fill=(255, 255, 255)); W.paste(im, (k*size, y0+14))
            row += 1
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True); W.save(out, quality=88); return out
