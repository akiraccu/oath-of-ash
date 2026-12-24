"""Table of every GLB of the kit: nodes, size, bounds, triangles, materials, collision -> json/markdown rows."""
import os,json,struct,glob,numpy as np
G=os.path.abspath(os.path.dirname(os.path.abspath(__file__))+'/../game')+'/'
def info(f):
    d=open(f,'rb').read(); n=struct.unpack_from('<I',d,12)[0]; j=json.loads(d[20:20+n]); A=j['accessors']; N=j['nodes']; par={c:i for i,x in enumerate(N) for c in x.get('children',[])}
    def off(i):
        t=np.zeros(3)
        while i is not None: t=t+np.array(N[i].get('translation',[0,0,0])); i=par.get(i)
        return t
    lo=np.full(3,1e9); hi=-lo; tri=0; cols=[]; nodes=[]
    for i,x in enumerate(N):
        if 'colonly' in x['name']: cols.append('convex' if 'convcol' in x['name'] else 'trimesh'); continue
        t=off(i); nodes.append((x['name'],[round(float(q),3) for q in t],'mesh' in x))
        if 'mesh' in x:
            for p in j['meshes'][x['mesh']]['primitives']: a=A[p['attributes']['POSITION']]; lo=np.minimum(lo,np.array(a['min'])+t); hi=np.maximum(hi,np.array(a['max'])+t); tri+=A[p['indices']]['count']//3
    return dict(name=os.path.basename(f)[:-4],size=(hi-lo).round(2).tolist(),lo=lo.round(2).tolist(),hi=hi.round(2).tolist(),tris=tri,mats=[m['name'] for m in j.get('materials',[])],col={k:cols.count(k) for k in set(cols)},nodes=nodes,kb=len(d)//1024)
if __name__=='__main__':
    for f in sorted(glob.glob(G+'env/*.glb')): r=info(f); print(r['name'],r['size'],'lo',r['lo'],r['tris'],r['col'],[a for a in r['nodes'] if a[0]!=r['name']])
