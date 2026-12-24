"""Blender side viewer for the world kit: materials that mimic game/env/kit.gdshader, piece renders, vignettes.
blender -b --factory-startup --python env_view.py -- pieces <outdir> <px> name[@view] ..."""
import bpy, sys, os, math, glob
from mathutils import Vector, Matrix, Euler
HERE=os.path.dirname(os.path.abspath(__file__)); G=HERE+'/../game/'
IMG={}
def img(p,cs):
    p=os.path.abspath(p)
    if p not in IMG: i=bpy.data.images.load(p,check_existing=True); i.colorspace_settings.name=cs; IMG[p]=i
    return IMG[p]
def tex(n,s):
    for e in('jpg','png'):
        if os.path.exists(f'{G}tex/{n}_{s}.{e}'): return f'{G}tex/{n}_{s}.{e}'
def node(nt,t,**k):
    n=nt.nodes.new(t)
    for a,b in k.items(): setattr(n,a,b)
    return n
def kitmat(m,ash=1.):
    """rebuild a material called <tex name> with vertex shade, macro variation and ash on up-facing parts"""
    n=m.name.split('.')[0]; nt=m.node_tree; L=nt.links; bs=next((x for x in nt.nodes if x.type=='BSDF_PRINCIPLED'),None)
    if bs is None or m.get('kit'): return
    m['kit']=1; col=node(nt,'ShaderNodeVertexColor'); src=bs.inputs['Base Color'].links[0].from_socket if bs.inputs['Base Color'].links else None
    if src is None: v=node(nt,'ShaderNodeRGB'); v.outputs[0].default_value=bs.inputs['Base Color'].default_value; src=v.outputs[0]
    else:   # the importer may already multiply COLOR_0
        x=src.node
        while x.type in('MIX','MIX_RGB'):
            c=[i.links[0].from_node for i in x.inputs if i.links]; t=[q for q in c if q.type in('TEX_IMAGE','MIX','MIX_RGB')]
            if not t: break
            x=t[0]
        if x.type=='TEX_IMAGE': src=x.outputs['Color']
    mu=node(nt,'ShaderNodeMix',data_type='RGBA',blend_type='MULTIPLY'); mu.inputs[0].default_value=1; L.new(src,mu.inputs[6]); L.new(col.outputs[0],mu.inputs[7])
    geo=node(nt,'ShaderNodeNewGeometry'); no=node(nt,'ShaderNodeTexNoise'); no.inputs['Scale'].default_value=.35; no.inputs['Detail'].default_value=3; L.new(geo.outputs['Position'],no.inputs['Vector'])
    mr=node(nt,'ShaderNodeMapRange'); mr.inputs[1].default_value=.3; mr.inputs[2].default_value=.7; mr.inputs[3].default_value=.72; mr.inputs[4].default_value=1.2; L.new(no.outputs[0],mr.inputs[0]); m2=node(nt,'ShaderNodeMix',data_type='RGBA',blend_type='MULTIPLY'); m2.inputs[0].default_value=1; L.new(mu.outputs[2],m2.inputs[6]); L.new(mr.outputs[0],m2.inputs[7]); out=m2.outputs[2]
    if ash>0 and n not in('glass','ember','flame','wax','cloth'):
        sp=node(nt,'ShaderNodeSeparateXYZ'); nn=bs.inputs['Normal'].links; L.new(nn[0].from_socket if nn else geo.outputs['Normal'],sp.inputs[0]); n2=node(nt,'ShaderNodeTexNoise'); n2.inputs['Scale'].default_value=1.7; n2.inputs['Detail'].default_value=6; L.new(geo.outputs['Position'],n2.inputs['Vector'])
        a=node(nt,'ShaderNodeMath',operation='ADD'); L.new(sp.outputs[2],a.inputs[0]); L.new(n2.outputs[0],a.inputs[1]); r=node(nt,'ShaderNodeMapRange'); r.inputs[1].default_value=1.12; r.inputs[2].default_value=1.5; r.inputs[4].default_value=.8*ash; L.new(a.outputs[0],r.inputs[0])
        m3=node(nt,'ShaderNodeMix',data_type='RGBA'); L.new(r.outputs[0],m3.inputs[0]); L.new(out,m3.inputs[6]); m3.inputs[7].default_value=(.20,.195,.19,1); out=m3.outputs[2]
    L.new(out,bs.inputs['Base Color'])
def load(name,cache={}):
    """import a kit piece once -> collection (collision nodes dropped)"""
    if name in cache: return cache[name]
    before=set(bpy.data.objects); p=name if name.endswith('.glb') else f'{G}env/{name}.glb'; bpy.ops.import_scene.gltf(filepath=p); new=[o for o in bpy.data.objects if o not in before]; c=bpy.data.collections.new(os.path.basename(name))
    for o in new:
        for q in list(o.users_collection): q.objects.unlink(o)
        if 'colonly' in o.name: continue
        c.objects.link(o)
        if o.type=='MESH':
            for s in o.material_slots:
                if s.material: kitmat(s.material)
    for o in new:
        if 'colonly' in o.name: bpy.data.objects.remove(o,do_unlink=True)
    cache[name]=c; return c
def inst(name,loc=(0,0,0),rot=0.,s=1.,rx=0.,ry=0.):
    e=bpy.data.objects.new(name,None); e.instance_type='COLLECTION'; e.instance_collection=load(name); e.location=loc; e.rotation_euler=(rx,ry,math.radians(rot)); e.scale=(s,s,s) if not hasattr(s,'__len__') else s; bpy.context.scene.collection.objects.link(e); return e
def setup(px=640,py=None,engine='BLENDER_EEVEE',samples=24):
    bpy.ops.wm.read_factory_settings(use_empty=True); IMG.clear(); load.__defaults__[0].clear(); sc=bpy.context.scene
    try: sc.render.engine=engine
    except TypeError: sc.render.engine='BLENDER_EEVEE_NEXT'
    sc.render.resolution_x=px; sc.render.resolution_y=py or px; sc.render.image_settings.file_format='JPEG'; sc.render.image_settings.quality=90; sc.view_settings.view_transform='AgX'
    if sc.render.engine.startswith('BLENDER_EEVEE'): sc.eevee.taa_render_samples=samples; sc.eevee.use_raytracing=False; sc.eevee.use_shadows=True
    w=bpy.data.worlds.new('w'); sc.world=w; w.use_nodes=True; return sc
def world(col,st): b=next(n for n in bpy.context.scene.world.node_tree.nodes if n.type=='BACKGROUND'); b.inputs[0].default_value=(*col,1); b.inputs[1].default_value=st
def light(kind,e,loc=(0,0,0),rot=(0,0,0),col=(1,1,1),size=.1,**k):
    l=bpy.data.lights.new('l',kind); l.energy=e; l.color=col
    if kind=='SUN': l.angle=size
    elif kind=='AREA': l.size=size
    else: l.shadow_soft_size=size
    for a,b in k.items(): setattr(l,a,b)
    o=bpy.data.objects.new('l',l); o.location=loc; o.rotation_euler=[math.radians(a) for a in rot]; bpy.context.scene.collection.objects.link(o); return o
def camera(loc,target,lens=35,ortho=None):
    c=bpy.data.cameras.new('c'); o=bpy.data.objects.new('c',c); bpy.context.scene.collection.objects.link(o); bpy.context.scene.camera=o; o.location=loc; o.rotation_euler=(Vector(target)-Vector(loc)).to_track_quat('-Z','Y').to_euler(); c.lens=lens; c.clip_end=2000
    if ortho: c.type='ORTHO'; c.ortho_scale=ortho
    return o
def plane(z=0,s=60,col=(.07,.068,.066)):
    me=bpy.data.meshes.new('p'); me.from_pydata([(-s,-s,z),(s,-s,z),(s,s,z),(-s,s,z)],[],[(0,1,2,3)]); m=bpy.data.materials.new('p'); m.use_nodes=True; b=next(n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED'); b.inputs['Base Color'].default_value=(*col,1); b.inputs['Roughness'].default_value=.95; me.materials.append(m); o=bpy.data.objects.new('p',me); bpy.context.scene.collection.objects.link(o); return o
def man(loc):
    """1.82 m scale figure"""
    import bmesh; bm=bmesh.new()
    for z,sx,sy,sz in((.45,.13,.1,.45),(1.2,.22,.13,.32),(1.68,.09,.1,.13)): bmesh.ops.create_uvsphere(bm,u_segments=12,v_segments=8,radius=1,matrix=Matrix.Translation((0,0,z))@Matrix.Diagonal((sx,sy,sz,1)))
    me=bpy.data.meshes.new('man'); bm.to_mesh(me); bm.free(); m=bpy.data.materials.new('man'); m.use_nodes=True; b=next(n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED'); b.inputs['Base Color'].default_value=(.10,.16,.24,1); me.materials.append(m); o=bpy.data.objects.new('man',me); o.location=loc; bpy.context.scene.collection.objects.link(o); return o
def bounds(c):
    P=[o.matrix_world@Vector(b) for o in c.objects if o.type=='MESH' for b in o.bound_box]; return Vector([min(p[i] for p in P) for i in range(3)]),Vector([max(p[i] for p in P) for i in range(3)])
def pieces(out,px,names,extra=1.):
    for nm in names:
        nm,_,view=nm.partition('@'); setup(px); world((.20,.24,.30),1.1); light('SUN',4.6,rot=(52,0,38),col=(1,.97,.92),size=.03); light('SUN',.9,rot=(60,0,-140),col=(.6,.75,1),size=.3)
        c=load(nm); bpy.context.view_layer.update(); inst(nm); lo,hi=bounds(c); ce=(lo+hi)/2; r=(hi-lo).length
        a,e=dict(f=(-22,14),b=(158,14),s=(-62,16),t=(-28,48),o=(0,2),u=(-30,-25),c=(-30,12)).get(view or 'f'); 
        if lo.z>-1.2 and view!='u': plane(-.4 if nm.startswith('floor') else lo.z if nm=='chain_sag' else 0)
        if r<16 and r>.9: man((lo.x-.45,lo.y-.1,0))
        a=math.radians(a); e=math.radians(e); d=Vector((math.sin(a)*math.cos(e),-math.cos(a)*math.cos(e),math.sin(e)))
        k=.42 if view=='c' else 1.; camera(ce+d*r*4*k,ce,lens=36/ (2*math.tan(math.atan(1.12*.5/4))) if view!='c' else 80); bpy.context.scene.render.filepath=f'{out}/{os.path.basename(nm).replace(".glb","")}{"_"+view if view else ""}.jpg'; bpy.ops.render.render(write_still=True)
if __name__=='__main__':
    a=sys.argv[sys.argv.index('--')+1:]
    if a[0]=='pieces': pieces(a[1],int(a[2]),a[3:])
