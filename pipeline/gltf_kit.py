"""Shared glTF toolkit for OATH OF ASH. Pure numpy - no Blender axis conversions anywhere.
Space: glTF / Godot (right handed, +Y up). Characters FACE +Z, their LEFT is +X.
Quaternions are xyzw. ONE humanoid skeleton (UAL2 names) is shared by every character:
a bone's *global orientation* means the same anatomical thing on every body, so clips are
interchangeable; only rest positions (bone lengths) differ."""
import json, struct, os, numpy as np
from scipy.spatial.transform import Rotation as R, Slerp

SCRATCH = os.environ.get('OOA_SCRATCH', r'./scratch')
UAL1 = SCRATCH + '/dl/ual1/Animation Library[Standard]/Godot/AnimationLibrary_Godot_Standard.glb'
UAL2 = SCRATCH + '/dl/ual2/Universal Animation Library 2 [Standard]/Unreal-Godot/UAL2_Standard.glb'
_NC = {'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4,'MAT4':16}
_DT = {5120:'i1',5121:'u1',5122:'i2',5123:'u2',5125:'u4',5126:'f4'}
_CT = {'f4':5126,'u4':5125,'u2':5123,'u1':5121}

# ---------- IO ----------
class Glb:
    def __init__(s, path):
        b = open(path,'rb').read(); n = struct.unpack('<I', b[12:16])[0]
        s.j = json.loads(b[20:20+n]); s.bin = b[28+n:]; s.path = path
    def acc(s, i):
        a = s.j['accessors'][i]; v = s.j['bufferViews'][a['bufferView']]; c = _NC[a['type']]; t = np.dtype(_DT[a['componentType']])
        o = v.get('byteOffset',0)+a.get('byteOffset',0); st = v.get('byteStride',0)
        if st and st != c*t.itemsize:
            r = np.frombuffer(s.bin, np.uint8, st*(a['count']-1)+c*t.itemsize, o)
            return np.stack([np.frombuffer(r[k*st:k*st+c*t.itemsize].tobytes(), t) for k in range(a['count'])])
        r = np.frombuffer(s.bin, t, a['count']*c, o)
        return r.reshape(-1, c) if c > 1 else r
    def image(s, i):
        v = s.j['bufferViews'][s.j['images'][i]['bufferView']]
        return s.bin[v.get('byteOffset',0):v.get('byteOffset',0)+v['byteLength']], s.j['images'][i].get('mimeType')
    def parents(s): return {c:i for i,x in enumerate(s.j['nodes']) for c in x.get('children',[])}

class Writer:
    """Minimal GLB writer."""
    def __init__(s): s.j = dict(asset=dict(version='2.0',generator='ooa'),buffers=[{}],bufferViews=[],accessors=[]); s.b = bytearray()
    def view(s, data, target=None):
        while len(s.b)%4: s.b += b'\0'
        v = dict(buffer=0,byteOffset=len(s.b),byteLength=len(data))
        if target: v['target']=target
        s.b += data; s.j['bufferViews'].append(v); return len(s.j['bufferViews'])-1
    def acc(s, arr, typ, target=None, minmax=False):
        arr = np.ascontiguousarray(arr); k = arr.dtype.str[1:]
        a = dict(bufferView=s.view(arr.tobytes(),target),componentType=_CT[k],count=len(arr),type=typ)
        if minmax: q=arr.reshape(len(arr),-1); a['min']=q.min(0).tolist(); a['max']=q.max(0).tolist()
        s.j['accessors'].append(a); return len(s.j['accessors'])-1
    def save(s, path):
        while len(s.b)%4: s.b += b'\0'
        s.j['buffers'][0]['byteLength']=len(s.b); js=json.dumps(s.j,separators=(',',':')).encode(); js+=b' '*(-len(js)%4)
        os.makedirs(os.path.dirname(os.path.abspath(path)),exist_ok=True)
        with open(path,'wb') as f:
            f.write(struct.pack('<4sII',b'glTF',2,28+len(js)+len(s.b))); f.write(struct.pack('<I4s',len(js),b'JSON')); f.write(js)
            f.write(struct.pack('<I4s',len(s.b),b'BIN\0')); f.write(s.b)

# ---------- skeleton ----------
_U1 = {'DEF-hips':'pelvis','DEF-spine.001':'spine_01','DEF-spine.002':'spine_02','DEF-spine.003':'spine_03','DEF-neck':'neck_01','DEF-head':'Head','root':'root'}
for _s,_t in (('L','l'),('R','r')):
    _U1.update({f'DEF-shoulder.{_s}':f'clavicle_{_t}',f'DEF-upper_arm.{_s}':f'upperarm_{_t}',f'DEF-forearm.{_s}':f'lowerarm_{_t}',f'DEF-hand.{_s}':f'hand_{_t}',
        f'DEF-thigh.{_s}':f'thigh_{_t}',f'DEF-shin.{_s}':f'calf_{_t}',f'DEF-foot.{_s}':f'foot_{_t}',f'DEF-toe.{_s}':f'ball_{_t}'})
    for _k in (1,2,3):
        _U1[f'DEF-thumb.0{_k}.{_s}']=f'thumb_0{_k}_{_t}'
        for _f in ('index','middle','ring','pinky'): _U1[f'DEF-f_{_f}.0{_k}.{_s}']=f'{_f}_0{_k}_{_t}'
UAL1_TO_COMMON = _U1

class Skeleton:
    """names[], parent[] (index, -1 for root), t (n,3) local rest translation, r (n,4) local rest rotation."""
    def __init__(s,names,parent,t,r): s.names=list(names); s.parent=list(parent); s.t=np.array(t,float); s.r=np.array(r,float); s.ix={n:i for i,n in enumerate(s.names)}
    def copy(s): return Skeleton(s.names,s.parent,s.t.copy(),s.r.copy())
    def fk(s, rot=None, t=None):
        """-> (gpos (n,3), grot (n,4)). rot/t are LOCAL pose rotation/translation; default rest."""
        rot = s.r if rot is None else rot; t = s.t if t is None else t
        P=np.zeros((len(s.names),3)); Q=np.zeros((len(s.names),4))
        for i,p in enumerate(s.parent):
            if p<0: P[i]=t[i]; Q[i]=rot[i]
            else: q=R.from_quat(Q[p]); P[i]=P[p]+q.apply(t[i]); Q[i]=(q*R.from_quat(rot[i])).as_quat()
        return P,Q
    def add_bone(s,name,parent,gpos,grot=None):
        """append a bone given its GLOBAL rest transform (grot None = identity orientation)."""
        P,Q=s.fk(); p=s.ix[parent]; iq=R.from_quat(Q[p]).inv(); g=R.identity() if grot is None else R.from_quat(grot)
        s.t=np.vstack([s.t,iq.apply(np.asarray(gpos,float)-P[p])]); s.r=np.vstack([s.r,(iq*g).as_quat()]); s.names.append(name); s.parent.append(p); s.ix[name]=len(s.names)-1
        return s

def load_skeleton(path=UAL2):
    g=Glb(path); N=g.j['nodes']; J=g.j['skins'][0]['joints']; par=g.parents(); m={n:k for k,n in enumerate(J)}
    return Skeleton([N[i]['name'] for i in J],[m.get(par.get(i),-1) for i in J],[N[i].get('translation',[0,0,0]) for i in J],[N[i].get('rotation',[0,0,0,1]) for i in J])

# main child used to define each bone's direction when fitting to a new body
AIM={'pelvis':'spine_01','spine_01':'spine_02','spine_02':'spine_03','spine_03':'neck_01','neck_01':'Head'}
for _t in 'lr':
    AIM.update({f'clavicle_{_t}':f'upperarm_{_t}',f'upperarm_{_t}':f'lowerarm_{_t}',f'lowerarm_{_t}':f'hand_{_t}',f'hand_{_t}':f'middle_01_{_t}',f'thigh_{_t}':f'calf_{_t}',f'calf_{_t}':f'foot_{_t}',f'foot_{_t}':f'ball_{_t}'})
    for _f in ('index','middle','ring','pinky','thumb'):
        for _k,_n in (('01','02'),('02','03'),('03','04_leaf')): AIM[f'{_f}_{_k}_{_t}']=f'{_f}_{_n}_{_t}'

def minrot(a,b):
    a=np.asarray(a,float)/np.linalg.norm(a); b=np.asarray(b,float)/np.linalg.norm(b); c=np.cross(a,b); d=float(a@b)
    if np.linalg.norm(c)<1e-9: return R.identity() if d>0 else R.from_rotvec(np.pi*np.array([0,1.,0]))
    return R.from_rotvec(c/np.linalg.norm(c)*np.arctan2(np.linalg.norm(c),d))

def fit_skeleton(gpos, base=None):
    """gpos: {bone: global position in the character's BIND pose (any A/T pose)}. Bones not given keep their
    offset from their parent, carried by the parent's new orientation and scaled by gpos['_scale'] (default 1).
    Each bone's bind orientation = shortest rotation taking the canonical bone direction onto the body's bone direction,
    so canonical clips play correctly. `root` stays at the origin with its canonical orientation."""
    b=(base or load_skeleton()).copy(); P0,Q0=b.fk(); n=len(b.names); P=np.zeros((n,3)); Q=np.zeros((n,4)); sc=gpos.get('_scale',1.0)
    D=[R.identity()]*n
    for i,p in enumerate(b.parent):
        nm=b.names[i]
        if p<0: P[i]=0; Q[i]=Q0[i]; continue
        P[i]=gpos[nm] if nm in gpos else P[p]+D[p].apply((P0[i]-P0[p])*sc)
        ch=AIM.get(nm)
        if ch and ch in gpos: D[i]=minrot(P0[b.ix[ch]]-P0[i],np.asarray(gpos[ch],float)-P[i])
        else: D[i]=D[p] if nm!='pelvis' and p!=0 else R.identity()
        if nm.startswith('ball'): D[i]=R.identity()
        Q[i]=(D[i]*R.from_quat(Q0[i])).as_quat()
    t=np.zeros((n,3)); r=np.zeros((n,4))
    for i,p in enumerate(b.parent):
        if p<0: t[i]=P[i]; r[i]=Q[i]
        else: iq=R.from_quat(Q[p]).inv(); t[i]=iq.apply(P[i]-P[p]); r[i]=(iq*R.from_quat(Q[i])).as_quat()
    return Skeleton(b.names,b.parent,t,r)

# ---------- clips ----------
class Clip:
    """rot: (frames,bones,4) LOCAL rotations; pos: {bone:(frames,3)} local translations for the few bones that move
    (root = root motion, pelvis = body height/sway; anything else is allowed for wings, weapons...). skel gives the order."""
    def __init__(s,name,skel,rot,pos,fps=60,loop=False,events=None): s.name=name; s.skel=skel; s.rot=np.asarray(rot,float); s.pos=pos; s.fps=fps; s.loop=loop; s.events=events or []
    @property
    def frames(s): return len(s.rot)
    @property
    def length(s): return (len(s.rot)-1)/s.fps
    def pose(s,f):
        """local (rot, t) at frame f"""
        t=s.skel.t.copy()
        for b,v in s.pos.items(): t[s.skel.ix[b]]=v[f]
        return s.rot[f],t
    def fk(s,f): r,t=s.pose(f); return s.skel.fk(r,t)

def load_clips(path, skel=None, fps=60, names=None):
    """Load clips from a UAL glb (or one of ours), resampled at fps onto the common skeleton order."""
    g=Glb(path); skel=skel or load_skeleton(); N=g.j['nodes']; out={}
    for a in g.j['animations']:
        if names and a['name'] not in names: continue
        T=max(g.j['accessors'][x['input']]['max'][0] for x in a['samplers']); F=max(2,int(round(T*fps))+1); ts=np.linspace(0,T,F)
        rot=np.repeat(skel.r[None],F,0); pos={}
        for c in a['channels']:
            nm=N[c['target']['node']].get('name'); nm=UAL1_TO_COMMON.get(nm,nm)
            if nm not in skel.ix: continue
            x=a['samplers'][c['sampler']]; t=np.asarray(g.acc(x['input']),float); v=np.asarray(g.acc(x['output']),float)
            if x.get('interpolation')=='CUBICSPLINE': v=v.reshape(len(t),3,-1)[:,1]
            i=skel.ix[nm]
            if c['target']['path']=='rotation':
                if len(t)==1: rot[:,i]=v[0]
                else: rot[:,i]=Slerp(t,R.from_quat(v))(np.clip(ts,t[0],t[-1])).as_quat()
            elif c['target']['path']=='translation' and nm in ('root','pelvis'):
                pos[nm]=np.stack([np.interp(ts,t,v[:,k]) for k in range(3)],1)
        out[a['name']]=Clip(a['name'],skel,rot,pos,fps,loop='Loop' in a['name'])
    return out

def all_ual_clips(fps=60):
    s=load_skeleton(); c=load_clips(UAL1,s,fps); c.update({k:v for k,v in load_clips(UAL2,s,fps).items() if k not in c}); return c

def continuous(q):
    q=q.copy()
    for f in range(1,len(q)): m=(q[f]*q[f-1]).sum(-1)<0; q[f][m]*=-1
    return q

def two_bone_ik(pa,pb,pc,target,pole):
    """positions of shoulder/elbow/wrist -> new (pb,pc). pole = world point the elbow/knee should point toward."""
    pa,pb,pc,target,pole=[np.asarray(x,float) for x in (pa,pb,pc,target,pole)]
    l1=np.linalg.norm(pb-pa); l2=np.linalg.norm(pc-pb); d=target-pa; L=np.clip(np.linalg.norm(d),abs(l1-l2)+1e-4,(l1+l2)*0.9995); u=d/np.linalg.norm(d)
    a=np.arccos(np.clip((l1*l1+L*L-l2*l2)/(2*l1*L),-1,1)); h=pole-pa; h=h-u*(h@u); h/=max(np.linalg.norm(h),1e-9)
    return pa+u*l1*np.cos(a)+h*l1*np.sin(a), pa+u*L

# ---------- export ----------
def _skel_nodes(w,skel,extra_root_children=()):
    n=len(skel.names); nodes=[dict(name=skel.names[i],translation=skel.t[i].tolist(),rotation=skel.r[i].tolist()) for i in range(n)]
    for i,p in enumerate(skel.parent):
        if p>=0: nodes[p].setdefault('children',[]).append(i)
    nodes.append(dict(name='Armature',children=[i for i,p in enumerate(skel.parent) if p<0]+list(extra_root_children))); return nodes

def save_character(path,skel,prims,joints=None,images=None,materials=None,clips=()):
    """prims: list of dict(P,N,UV,I,J(n,4 uint16),W(n,4 float),material=int,name=str). Each becomes its own skinned mesh node.
    images: list of (bytes,mime). materials: raw glTF material dicts (texture index i == image index i). clips: optional [Clip]."""
    w=Writer(); nb=len(skel.names); P,Q=skel.fk(); M=np.zeros((nb,4,4)); 
    for i in range(nb):
        m=np.eye(4); m[:3,:3]=R.from_quat(Q[i]).as_matrix(); m[:3,3]=P[i]; M[i]=np.linalg.inv(m).T
    ibm=w.acc(M.reshape(nb,16).astype('f4'),'MAT4'); base=nb+1; nodes=_skel_nodes(w,skel,range(base,base+len(prims)))
    meshes=[]
    for k,p in enumerate(prims):
        at=dict(POSITION=w.acc(p['P'].astype('f4'),'VEC3',34962,True),NORMAL=w.acc(p['N'].astype('f4'),'VEC3',34962),TEXCOORD_0=w.acc(p['UV'].astype('f4'),'VEC2',34962),
            JOINTS_0=w.acc(p['J'].astype('u2'),'VEC4',34962),WEIGHTS_0=w.acc(p['W'].astype('f4'),'VEC4',34962))
        pr=dict(attributes=at,indices=w.acc(p['I'].reshape(-1).astype('u4'),'SCALAR',34963))
        if 'material' in p: pr['material']=p['material']
        meshes.append(dict(name=p.get('name',f'mesh{k}'),primitives=[pr])); nodes.append(dict(name=p.get('name',f'mesh{k}'),mesh=k,skin=0))
    w.j.update(nodes=nodes,meshes=meshes,skins=[dict(joints=list(range(nb)),inverseBindMatrices=ibm,skeleton=0)],scenes=[dict(nodes=[nb],name=os.path.basename(path)[:-4])],scene=0)
    if images: w.j['images']=[dict(bufferView=w.view(b),mimeType=m) for b,m in images]; w.j['samplers']=[dict(magFilter=9729,minFilter=9987)]; w.j['textures']=[dict(source=i,sampler=0) for i in range(len(images))]
    if materials: w.j['materials']=materials
    _add_clips(w,skel,clips); w.save(path)

def _add_clips(w,skel,clips):
    an=[]
    for c in clips:
        ti=w.acc((np.arange(c.frames)/c.fps).astype('f4'),'SCALAR',None,True); sm=[]; ch=[]; q=continuous(c.rot)
        for i,nm in enumerate(c.skel.names):
            if nm not in skel.ix: continue
            v=q[:,i]
            if np.abs(v-v[0]).max()<1e-5:
                if np.abs(np.abs(v[0]@skel.r[skel.ix[nm]])-1)<1e-7: continue
                sm.append(dict(input=w.acc(np.array([0,c.length],'f4'),'SCALAR',None,True),output=w.acc(v[[0,0]].astype('f4'),'VEC4'),interpolation='LINEAR'))
            else: sm.append(dict(input=ti,output=w.acc(v.astype('f4'),'VEC4'),interpolation='LINEAR'))
            ch.append(dict(sampler=len(sm)-1,target=dict(node=skel.ix[nm],path='rotation')))
        for nm,v in c.pos.items():
            if nm in skel.ix: sm.append(dict(input=ti,output=w.acc(np.asarray(v).astype('f4'),'VEC3'),interpolation='LINEAR')); ch.append(dict(sampler=len(sm)-1,target=dict(node=skel.ix[nm],path='translation')))
        an.append(dict(name=c.name+('-loop' if c.loop and not c.name.endswith('-loop') else ''),samplers=sm,channels=ch))
    if an: w.j['animations']=an

def save_anims(path,skel,clips):
    """Animation-only GLB for Godot (skeleton + tiny skinned triangle so Godot makes a Skeleton3D). Loop clips get '-loop',
    which Godot strips and turns into loop mode."""
    z=np.zeros((3,3)); z[1,0]=z[2,1]=1e-4
    save_character(path,skel,[dict(P=z,N=np.tile([0,1.,0],(3,1)),UV=np.zeros((3,2)),I=np.array([0,1,2]),J=np.zeros((3,4),int),W=np.tile([1.,0,0,0],(3,1)),name='dummy')],clips=clips)

# ---------- sockets ----------
def add_sockets(skel, hand_scale=1.0):
    """weapon_r / weapon_l / shield_l bones. WEAPON FRAME: origin = centre of the main-hand grip, +Y = toward the tip,
    +X = primary cutting edge, +Z = flat of the blade. In hand_* local axes: +Y = fingers, +Z = thumb side, and
    +X = back of hand for hand_r / palm side for hand_l. A fist around a hilt therefore maps X_w=handY, Y_w=handZ, Z_w=handX."""
    m=R.from_matrix(np.array([[0,0,1.],[1,0,0],[0,1,0]])).as_quat()   # columns = weapon X,Y,Z in hand space
    for nm,par,off in (('weapon_r','hand_r',(-.028,.085,0)),('weapon_l','hand_l',(.028,.085,0)),('shield_l','lowerarm_l',(0,0,0))):
        if nm in skel.ix: continue
        skel.t=np.vstack([skel.t,np.array(off)*hand_scale]); skel.r=np.vstack([skel.r,m if nm!='shield_l' else [0,0,0,1.]])
        skel.names.append(nm); skel.parent.append(skel.ix[par]); skel.ix[nm]=len(skel.names)-1
    return skel
