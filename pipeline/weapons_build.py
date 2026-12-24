"""python weapons_build.py [names...] [--fast] : builds game/weapons/*.glb + weapons.json. --fast = half-res textures, no AO refresh."""
import sys, os, time, json, subprocess, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import weapons_lib as L
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); OUT = ROOT+'/game/weapons'; TMP = L.SCRATCH+'/out/weapons/tmp'; BL = 'C:/Program Files/Blender Foundation/Blender 5.2/blender.exe'
os.makedirs(TMP, exist_ok=True); os.makedirs(OUT, exist_ok=True)
def ao_bake(name, W, H, dist, spp=48):
    png = f'{TMP}/{name}_ao.png'
    subprocess.run([BL, '-b', '--factory-startup', '-P', ROOT+'/pipeline/weapons_ao.py', '--', f'{TMP}/{name}_geo.glb', png, str(W), str(H), str(dist), str(spp)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=400)
    a = np.asarray(L.Image.open(png).convert('L'), np.float32)/255; return L.ndi.gaussian_filter(a, 1.)
def build(name, d, fast=False):
    """d: dict(groups=[dict(name,charts,W,H,...)], info=dict, ao=distance)"""
    t0 = time.time()
    for g in d['groups']:
        W, H = g.get('W', 0), g.get('H', 0); g['tris'] = sum(len(c.tri) for c in g['charts'])
        if not W: continue
        if fast: W //= 2; H //= 2; g['W'], g['H'] = W, H
        L.pack(g['charts'], W, H, g.get('pad', 6 if not fast else 3)); gid = name+'_'+g['name']; aw, ah = W//2, H//2
        L.write_glb(f'{TMP}/{gid}_geo.glb', [dict(name=q['name'], charts=q['charts'], W=W, H=H) for q in d['groups'] if q is g]); ao = ao_bake(gid, aw, ah, d.get('ao', .05)); ao = np.asarray(L.Image.fromarray(ao).resize((W, H), L.Image.BICUBIC)); print(f'   ao {time.time()-t0:.0f}s', flush=True)
        g['maps'] = L.render(g['charts'], W, H, ao)
        if d.get('post'): d['post'](g)
        print(f'   maps {time.time()-t0:.0f}s', flush=True)
    n = L.write_glb(f'{OUT}/{name}.glb', d['groups']); print(f"{name}: {n} tris, {os.path.getsize(f'{OUT}/{name}.glb')/1e6:.1f} MB, {time.time()-t0:.0f}s", flush=True); return n
if __name__ == '__main__':
    import weapons_swords as A, weapons_props as B
    defs = {**A.DEFS, **B.DEFS}; args = [a for a in sys.argv[1:] if not a.startswith('--')] or list(defs); fast = '--fast' in sys.argv
    jp = OUT+'/weapons.json'
    for n in args:
        d = defs[n](); tris = build(n, d, fast)
        J = json.load(open(jp)) if os.path.exists(jp) else {}; J[n] = d['info']; json.dump({k: J[k] for k in defs if k in J}, open(jp, 'w'), indent=1)
