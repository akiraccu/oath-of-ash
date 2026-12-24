"""blender -b --factory-startup -P weapons_ao.py -- glb out.png W H distance samples : ambient occlusion bake of an UV mapped GLB"""
import bpy, sys
a = sys.argv[sys.argv.index('--')+1:]; glb, out, W, H, dist, spp = a[0], a[1], int(a[2]), int(a[3]), float(a[4]), int(a[5])
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=glb); sc = bpy.context.scene
sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = spp; sc.cycles.use_denoising = False; sc.render.threads_mode = 'FIXED'; sc.render.threads = 5
w = bpy.data.worlds.new('w'); sc.world = w; w.light_settings.distance = dist
im = bpy.data.images.new('ao', W, H, float_buffer=False, is_data=True); im.generated_color = (1, 1, 1, 1)
for o in [o for o in sc.objects if o.type == 'MESH']:
    for s in o.material_slots:
        nt = s.material.node_tree; n = nt.nodes.new('ShaderNodeTexImage'); n.image = im; n.select = True; nt.nodes.active = n
    o.select_set(True); bpy.context.view_layer.objects.active = o
bpy.ops.object.bake(type='AO', margin=4, use_clear=True)
im.filepath_raw = out; im.file_format = 'PNG'; im.save(); print('AO', out)
