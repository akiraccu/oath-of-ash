"""Third-party props -> game/env/<name>.glb: metres, base-centre origin, plinths cut off, decimated, grime vertex colours, collision."""
import sys,os; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from env_lib import *
from env_cfg import P
import bpy, bmesh
from mathutils import Matrix
def imp(f):
    bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=f); return [o for o in bpy.context.scene.objects if o.type=='MESH']
def bm_of(o):
    bm=bmesh.new(); bm.from_mesh(o.data); bm.transform(o.matrix_world); return bm
def bb(bm): p=np.array([v.co[:] for v in bm.verts]); return p.min(0),p.max(0)
def decimate(bm,tris):
    bmesh.ops.triangulate(bm,faces=bm.faces); n=len(bm.faces)
    if n<=tris: return bm
    me=bpy.data.meshes.new('t'); bm.to_mesh(me); o=bpy.data.objects.new('t',me); bpy.context.scene.collection.objects.link(o); m=o.modifiers.new('d','DECIMATE'); m.ratio=tris/n; dg=bpy.context.evaluated_depsgraph_get(); e=o.evaluated_get(dg); b2=bmesh.new(); b2.from_mesh(e.to_mesh()); e.to_mesh_clear(); bpy.data.objects.remove(o); return b2
def cut(bm,z):
    g=bmesh.ops.bisect_plane(bm,geom=bm.verts[:]+bm.edges[:]+bm.faces[:],plane_co=(0,0,z),plane_no=(0,0,1),clear_inner=True); return bm
def weld(bm): bmesh.ops.remove_doubles(bm,verts=bm.verts,dist=1e-5); return bm
def prims(bm,mat,grime=.8,seed=1.,tint=(1,1,1),low=.8):
    """bmesh -> writer arrays with smooth normals (sharp above 60 deg) and ground grime"""
    bmesh.ops.triangulate(bm,faces=bm.faces); bm.normal_update(); uvl=bm.loops.layers.uv.active; key={}; Pq=[];Nq=[];U=[];C=[];I=[]; z0=min(v.co.z for v in bm.verts); H=max(v.co.z for v in bm.verts)-z0
    fn=[f.normal.copy() for f in bm.faces]; ar=[f.calc_area() for f in bm.faces]; bm.faces.ensure_lookup_table(); bm.faces.index_update()
    for f in bm.faces:
        for l in f.loops:
            v=l.vert; n=Vector((0,0,0)); 
            for g in v.link_faces:
                if fn[g.index].dot(fn[f.index])>.45: n+=fn[g.index]*ar[g.index]
            n=n.normalized() if n.length>1e-12 else fn[f.index]; uv=l[uvl].uv if uvl else (0,0); k=(v.index,round(uv[0]*8192),round(uv[1]*8192),round(n.x*8),round(n.y*8),round(n.z*8))
            if k not in key:
                key[k]=len(Pq); p=v.co; Pq.append(p[:]); Nq.append(n[:]); U.append((uv[0],1-uv[1])); g=grime*(.62*math.exp(-(p.z-z0)/max(.05,low*min(1.,H*.35)))*(.6+.8*(.5+.5*n3(p,1.3/max(.3,H*.4),seed)))+.35*max(0,n3((p.x*2,p.y*2,p.z*.3),1.,seed))); g=min(.85,g); C.append([(1-g*.75)*tint[0],(1-g*.72)*tint[1],(1-g*.78)*tint[2],0.])
            I.append(key[k])
    p=np.array(Pq); n=np.array(Nq); return {mat:dict(P=np.stack([p[:,0],p[:,2],-p[:,1]],1),N=np.stack([n[:,0],n[:,2],-n[:,1]],1),UV=np.array(U),C=np.clip(np.array(C),0,1),I=np.array(I).reshape(-1,3))}
def hull(g,name,bm,k,sub=5,parent=None): v=np.array([x.co[:] for x in bm.verts]); g.col_hull(name,v[::max(1,len(v)//400)],k,parent)
def xhulls(g,name,bm,n,ax=2):
    """n convex slices along an axis"""
    v=np.array([x.co[:] for x in bm.verts]); lo,hi=v[:,ax].min(),v[:,ax].max()
    for k in range(n):
        a=lo+(hi-lo)*k/n; b=lo+(hi-lo)*(k+1)/n; q=v[(v[:,ax]>=a-1e-3)&(v[:,ax]<=b+1e-3)]
        if len(q)>12: g.col_hull(name,q[::max(1,len(q)//300)],k)
SLICE=dict(st_queen=2,st_angel=2,st_mourner=2,st_reaper=2,cross_a=2,well=2)
def conv(n):
    c=P[n]; MATS[n]=dict(tex=n); ms=imp(c['src'])
    if c.get('part'): ms=[o for o in ms if o.name==c['part']]
    if c.get('split'): return split(n,c,ms)
    if c.get('leaves'): return leaves(n,c,ms)
    bm=bmesh.new()
    for o in ms: m=o.data.copy(); m.transform(o.matrix_world); bm.from_mesh(m)
    weld(bm)
    if c.get('largest'):    # keep the biggest connected part only (drops display stands)
        bm.verts.ensure_lookup_table(); seen=set(); best=[]
        for v in bm.verts:
            if v.index in seen: continue
            st=[v]; comp=[]; seen.add(v.index)
            while st:
                q=st.pop(); comp.append(q)
                for e in q.link_edges:
                    w=e.other_vert(q)
                    if w.index not in seen: seen.add(w.index); st.append(w)
            print('  component',len(comp),np.round(np.array([x.co[:] for x in comp]).min(0),2),np.round(np.array([x.co[:] for x in comp]).max(0),2)); best=max(best,comp,key=len)
        k_=set(best); bmesh.ops.delete(bm,geom=[v for v in bm.verts if v not in k_],context='VERTS')
    if c.get('rot'): bm.transform(Matrix.Rotation(math.radians(c['rot'][0]),4,'X')@Matrix.Rotation(math.radians(c['rot'][2]),4,'Z'))
    lo,hi=bb(bm)
    if c.get('cut'): cut(bm,lo[2]+(hi-lo)[2]*c['cut']); lo,hi=bb(bm)
    # drop crumbs left by the cut
    k=c['size']/(hi-lo)['xyz'.index(c['ax'])]; ce=(lo+hi)/2; bm.transform(Matrix.Diagonal((k,k,k,1))@Matrix.Translation((-ce[0],-ce[1],-lo[2])))
    if c.get('shape'):  # trees: slimmer trunk, wider crown
        H=(hi-lo)[2]*k
        for v in bm.verts: t=v.co.z/H; s=(1.0+(c['shape']-1)*min(1,t*1.4)**1.5); r=math.hypot(v.co.x,v.co.y); v.co.x*=s; v.co.y*=s
    bm=decimate(bm,c['tris']); lo,hi=bb(bm); H=hi[2]
    if c.get('sink'): bm.transform(Matrix.Translation((0,0,-H*c['sink'])))
    if c.get('hang'): bm.transform(Matrix.Translation((0,0,-H)))
    if n.startswith(('tree','log','stump')) is False and n.startswith('st_'):   # centre the feet, not the wings
        pass
    g=GLB(); sky=n.startswith('sky'); g.add(n,prims(bm,n,grime=0. if sky or c.get('hang') or H<.6 else .8,seed=len(n)*1.7))
    if n.startswith('tree'): v=np.array([x.co[:] for x in bm.verts]); q=v[(v[:,2]<H*.28)]; r=np.median(np.hypot(q[:,0],q[:,1]))*1.0; g.col_box(n,(0,0,1.5),(r*1.7,r*1.7,3.),0)
    elif n.startswith(('cliff','rock')): 
        b2=decimate(bm.copy(),500); v=np.array([x.co[:] for x in b2.verts]); b2.verts.index_update(); I=np.array([[x.index for x in f.verts] for f in b2.faces]); g.col_mesh(n,np.stack([v[:,0],v[:,2],-v[:,1]],1),I)
    elif sky or n in('raven','skull','branches','corpse_sit','corpse_lie','roots_a','roots_b','candle_a','chandelier','lantern','gravel'): pass
    elif n=='log_a': xhulls(g,n,bm,3,0)
    elif n in SLICE: xhulls(g,n,bm,SLICE[n])
    else: hull(g,n,bm,0)
    g.save(ENV+n+'.glb')
def split(n,c,ms):
    for i,o in enumerate(sorted(ms,key=lambda o:o.name)):
        bm=weld(bm_of(o)); lo,hi=bb(bm); ce=(lo+hi)/2; bm.transform(Matrix.Translation((-ce[0],-ce[1],-lo[2]-(hi-lo)[2]*.12))); bm=decimate(bm,c['tris']); g=GLB(); nm=f'{n}_{"abcdefgh"[i]}'; g.add(nm,prims(bm,n,.7,i+1.)); hull(g,nm,bm,0); g.save(ENV+nm+'.glb')
def leaves(n,c,ms):
    """double doors: every leaf keeps its own node with the origin on the hinge axis at floor level (rotate about +Y)"""
    k=c['scale']; g=GLB(); parts={}
    for o in ms:
        bm=weld(bm_of(o)); bm.transform(Matrix.Scale(k,4)); parts[o.name]=bm; lo,hi=bb(bm); print('  part',o.name,np.round(lo,3),np.round(hi,3),len(bm.faces))
    z0=min(bb(b)[0][2] for b in parts.values()); tot=sum(len(b.faces) for b in parts.values()); L={}
    for nm,bm in parts.items():
        lo,hi=bb(bm); cx=(lo[0]+hi[0])/2; key='frame' if 'frame' in nm else ('l' if cx<0 else 'r'); 
        if 'bolt' in nm: key='l'
        if key!='frame' and lo[0]<-.3 and hi[0]>.3 and 'door' not in nm:      # hinge irons of both sides in one node: split at x=0
            for k2,sg in(('l',1),('r',-1)):
                b2=bm.copy(); bmesh.ops.bisect_plane(b2,geom=b2.verts[:]+b2.edges[:]+b2.faces[:],plane_co=(0,0,0),plane_no=(sg,0,0),clear_outer=True); L.setdefault(k2,[]).append(b2)
            continue
        L.setdefault(key,[]).append(bm)
    for key,bs in L.items():
        m=bmesh.new()
        for b in bs: me=bpy.data.meshes.new('x'); b.to_mesh(me); m.from_mesh(me)
        m=decimate(m,int(c['tris']*sum(len(b.faces) for b in bs)/tot)); lo,hi=bb(m); hx=0. if key=='frame' else (lo[0]+.02 if key=='l' else hi[0]-.02); hy=0. if key=='frame' else (lo[1]+hi[1])/2; m.transform(Matrix.Translation((-hx,-hy,-z0))); nm=n if key=='frame' else f'{n}_{key}'; g.add(nm,prims(m,n,.6,2.),t=(hx,0,-hy)); lo,hi=bb(m)
        if key!='frame': g.col_box(nm,(lo+hi)/2,np.maximum(hi-lo,.08),0,parent=nm)
        print('  leaf',nm,'hinge x',round(hx,3),'size',np.round(hi-lo,3))
    g.save(ENV+n+'.glb')
if __name__=='__main__':
    want=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else list(P)
    for n in want:
        for q in ([x for x in P if x.startswith(n[:-1])] if n.endswith('*') else [n]):
            try: conv(q)
            except Exception as e: import traceback; print('FAIL',q); traceback.print_exc()
