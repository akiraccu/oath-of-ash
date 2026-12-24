"""Blender render of a vignette layout. blender -b --factory-startup --python env_vigb.py -- <vig.json> <out.jpg> [w h samples]"""
import sys,os,json,math; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import env_view as V, bpy
from mathutils import Vector, Matrix, Euler
def ground(t):
    nx,nz,s=t['nx'],t['nz'],t['step']; P=[(t['x0']+i*s,-(t['z0']+j*s),t['h'][j*nx+i]) for j in range(nz) for i in range(nx)]; hx,hz,ha,hb=t['hole']; F=[(j*nx+i,(j+1)*nx+i,(j+1)*nx+i+1,j*nx+i+1) for j in range(nz-1) for i in range(nx-1) if not(abs(t['x0']+(i+.5)*s-hx)<ha and abs(t['z0']+(j+.5)*s-hz)<hb)]
    me=bpy.data.meshes.new('g'); me.from_pydata(P,[],F); uv=me.uv_layers.new(); at=me.color_attributes.new('C','FLOAT_COLOR','POINT')
    for l in me.loops: p=P[l.vertex_index]; uv.data[l.index].uv=(p[0],p[1])
    for i,c in enumerate(t['c']): at.data[i].color=(*c,1)
    for p in me.polygons: p.use_smooth=True
    m=bpy.data.materials.new('g'); m.use_nodes=True; nt=m.node_tree; L=nt.links; bs=next(n for n in nt.nodes if n.type=='BSDF_PRINCIPLED'); bs.inputs['Roughness'].default_value=.92; vc=V.node(nt,'ShaderNodeVertexColor'); vc.layer_name='C'; sp=V.node(nt,'ShaderNodeSeparateColor'); L.new(vc.outputs[0],sp.inputs[0]); tc=V.node(nt,'ShaderNodeUVMap'); cd=cn=None
    for k,(n,ti) in enumerate((('soil',3.),('ash',2.),('cobble',2.4),('mud',2.))):
        mp=V.node(nt,'ShaderNodeMapping'); mp.inputs['Scale'].default_value=(1/ti,)*3; L.new(tc.outputs[0],mp.inputs[0]); a=V.node(nt,'ShaderNodeTexImage'); a.image=V.img(V.tex(n,'d'),'sRGB'); b=V.node(nt,'ShaderNodeTexImage'); b.image=V.img(V.tex(n,'n'),'Non-Color'); L.new(mp.outputs[0],a.inputs[0]); L.new(mp.outputs[0],b.inputs[0])
        if cd is None: cd,cn=a.outputs[0],b.outputs[0]; continue
        r=V.node(nt,'ShaderNodeMapRange'); r.inputs[1].default_value=.25; r.inputs[2].default_value=.65; L.new(sp.outputs[k-1],r.inputs[0])
        for q in(0,1): x=V.node(nt,'ShaderNodeMix',data_type='RGBA'); L.new(r.outputs[0],x.inputs[0]); L.new((cd,cn)[q],x.inputs[6]); L.new((a,b)[q].outputs[0],x.inputs[7]); cd,cn=(x.outputs[2],cn) if q==0 else (cd,x.outputs[2])
    nm=V.node(nt,'ShaderNodeNormalMap'); L.new(cn,nm.inputs[1]); L.new(nm.outputs[0],bs.inputs['Normal']); L.new(cd,bs.inputs['Base Color']); me.materials.append(m); o=bpy.data.objects.new('g',me); bpy.context.scene.collection.objects.link(o)
def main(js,out,w=1600,h=900,smp=48):
    d=json.load(open(js)); sc=V.setup(int(w),int(h),samples=int(smp)); V.world((.045,.06,.09),.8)
    for n,x,y,z,rot,s,rx,rz in d['place']:
        n,_,sub=n.partition('@')
        if sub:
            c=V.load(n); o=next(q for q in c.objects if q.name.split('.')[0]=='stone_'+sub); e=bpy.data.objects.new('st',o.data); sc.collection.objects.link(e); e.location=(x,-z,y); e.rotation_euler=(0,0,math.radians(rot)); e.scale=(s,)*3; continue
        e=V.inst(n,(x,-z,y),0,s); M=Euler((math.radians(rx),math.radians(rot),math.radians(rz)),'YXZ').to_matrix(); C=Matrix(((1,0,0),(0,0,-1),(0,1,0))); e.rotation_euler=(C@M@C.transposed()).to_euler()
    for x,y,z,en,c,rg in d['lights']: V.light('POINT',en*16,(x,-z,y),col=c,size=.18)
    if 'terrain' in d: ground(d['terrain'])
    a,b=map(math.radians,d['sun']); q=Vector((-math.sin(b)*math.cos(a),math.cos(b)*math.cos(a),math.sin(a))); o=V.light('SUN',2.2,col=(.62,.74,1),size=.02); o.rotation_euler=q.to_track_quat('-Z','Y').to_euler()
    # eclipse disc towards the moon
    cam=V.camera((d['cam'][0],-d['cam'][2],d['cam'][1]),(d['look'][0],-d['look'][2],d['look'][1]),d['lens'])
    me=bpy.data.meshes.new('fog'); s_=70; me.from_pydata([(x,y,z) for x in(-s_,s_) for y in(-40,90) for z in(-6,34)],[],[(0,1,3,2),(4,6,7,5),(0,4,5,1),(2,3,7,6),(0,2,6,4),(1,5,7,3)]); m=bpy.data.materials.new('fog'); m.use_nodes=True; nt=m.node_tree; nt.nodes.clear(); ou=nt.nodes.new('ShaderNodeOutputMaterial'); vs=nt.nodes.new('ShaderNodeVolumeScatter'); vs.inputs['Density'].default_value=.010; vs.inputs['Anisotropy'].default_value=.35; vs.inputs['Color'].default_value=(.75,.82,.95,1); nt.links.new(vs.outputs[0],ou.inputs['Volume']); me.materials.append(m); fo=bpy.data.objects.new('fog',me); sc.collection.objects.link(fo)
    sc.view_settings.exposure=.9; sc.eevee.volumetric_tile_size='4'; sc.eevee.volumetric_end=120; sc.eevee.use_volumetric_shadows=True; sc.render.filepath=out; bpy.ops.render.render(write_still=True)
if __name__=='__main__': main(*sys.argv[sys.argv.index('--')+1:])
