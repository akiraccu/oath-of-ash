"""beauty renders. blender -b --factory-startup -P weapons_render.py -- out_dir glb view[,view...]  view = name:tx,ty,tz:dist:az:el:roll:lens  (target in weapon frame, az 0 = looking at the +Z flat)"""
import bpy, sys, math, os
from mathutils import Vector, Matrix
a = sys.argv[sys.argv.index('--')+1:]; out, glb, views = a[0], a[1], a[2].split(';'); emis = float(a[3]) if len(a) > 3 else 1.; res = [int(v) for v in (a[4] if len(a) > 4 else '1500x640').split('x')]
S = os.environ['OOA_SCRATCH']   # folder holding dl/ and out/
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=glb); sc = bpy.context.scene
for e in ('BLENDER_EEVEE', 'BLENDER_EEVEE_NEXT'):
    try: sc.render.engine = e; break
    except TypeError: pass
sc.eevee.taa_render_samples = 48
try: sc.eevee.use_raytracing = True
except Exception: pass
sc.view_settings.view_transform = 'AgX'; sc.render.resolution_x, sc.render.resolution_y = res
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; nt = w.node_tree; bg = next(n for n in nt.nodes if n.type == 'BACKGROUND'); outn = next(n for n in nt.nodes if n.type == 'OUTPUT_WORLD')
env = nt.nodes.new('ShaderNodeTexEnvironment'); env.image = bpy.data.images.load(S+'/dl/ph/hdri/studio_small_08.hdr'); mp = nt.nodes.new('ShaderNodeMapping'); tc = nt.nodes.new('ShaderNodeTexCoord'); nt.links.new(tc.outputs['Generated'], mp.inputs[0]); nt.links.new(mp.outputs[0], env.inputs[0]); mp.inputs['Rotation'].default_value[2] = 1.2
nt.links.new(env.outputs[0], bg.inputs[0]); bg.inputs[1].default_value = .55; bg2 = nt.nodes.new('ShaderNodeBackground'); bg2.inputs[0].default_value = (.012, .013, .016, 1); lp = nt.nodes.new('ShaderNodeLightPath'); mx = nt.nodes.new('ShaderNodeMixShader')
nt.links.new(lp.outputs['Is Camera Ray'], mx.inputs[0]); nt.links.new(bg.outputs[0], mx.inputs[1]); nt.links.new(bg2.outputs[0], mx.inputs[2]); nt.links.new(mx.outputs[0], outn.inputs[0])
G = lambda p: Vector((p[0], -p[2], p[1]))  # glTF -> blender
ms = [o for o in sc.objects if o.type == 'MESH']; pts = [o.matrix_world@Vector(c) for o in ms for c in o.bound_box]; size = max((max(p[i] for p in pts)-min(p[i] for p in pts)) for i in range(3))
for m in bpy.data.materials:
    if m.node_tree:
        for n in m.node_tree.nodes:
            if n.type == 'BSDF_PRINCIPLED': n.inputs['Emission Strength'].default_value *= emis
cam = bpy.data.cameras.new('c'); co = bpy.data.objects.new('c', cam); sc.collection.objects.link(co); sc.camera = co; cam.clip_start = .005; L = []
def light(e, col, sz):
    l = bpy.data.lights.new('a', 'AREA'); l.energy = e; l.color = col; l.size = sz; o = bpy.data.objects.new('a', l); sc.collection.objects.link(o); L.append(o); return o
K, F, Rm = light(1, (1, .86, .70), 1), light(1, (.62, .74, 1), 1), light(1, (.75, .85, 1), 1)
for v in views:
    n, t, d, az, el, roll, lens = v.split(':'); t = G([float(x) for x in t.split(',')]); d = float(d); az, el, roll = [math.radians(float(x)) for x in (az, el, roll)]
    dr = Vector((math.sin(az)*math.cos(el), -math.cos(az)*math.cos(el), math.sin(el))); co.location = t+dr*d; q = (-dr).to_track_quat('-Z', 'Y').to_matrix().to_4x4()@Matrix.Rotation(roll, 4, 'Z'); co.matrix_world = Matrix.Translation(t+dr*d)@q; cam.lens = float(lens); M = q.to_3x3()
    for o, off, en in ((K, (-.75, .75, .55), 26), (F, (.9, -.35, .5), 7), (Rm, (.55, .8, -.8), 40)):
        p = t+M@(Vector(off)*d*1.1); o.location = p; o.rotation_euler = (t-p).to_track_quat('-Z', 'Y').to_euler(); o.data.energy = en*d*d; o.data.size = d*.55
    sc.render.filepath = f'{out}/{os.path.basename(glb)[:-4]}_{n}.png'; bpy.ops.render.render(write_still=True)
