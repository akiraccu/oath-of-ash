"""UI icons from the real weapon GLBs (and modelled flask / key), transparent background, dramatic light.
blender -b --factory-startup -P ui_icons.py -- <out_dir> <scratch> name[,name]   names: ls gs kt shield flask key ; writes <name>.png (icon) and <name>_l.png (large)"""
import bpy, sys, math, os, random
from mathutils import Vector, Matrix
a = sys.argv[sys.argv.index('--')+1:]; OUT, S, NAMES = a[0], a[1], a[2].split(','); H = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'game')
SRC = {'ls': 'weapons/longsword.glb', 'gs': 'weapons/claymore.glb', 'kt': 'weapons/katana.glb', 'shield': 'weapons/kshield.glb', 'flaskm': 'weapons/flask.glb'}
def new():
    bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
    for e in ('BLENDER_EEVEE', 'BLENDER_EEVEE_NEXT'):
        try: sc.render.engine = e; break
        except TypeError: pass
    sc.eevee.taa_render_samples = 64; sc.render.film_transparent = True; sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'
    sc.render.image_settings.file_format = 'PNG'; sc.render.image_settings.color_mode = 'RGBA'
    w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; nt = w.node_tree; bg = next(n for n in nt.nodes if n.type == 'BACKGROUND')
    env = nt.nodes.new('ShaderNodeTexEnvironment'); env.image = bpy.data.images.load(S+'/dl/ph/hdri/studio_small_08.hdr'); mp = nt.nodes.new('ShaderNodeMapping'); tc = nt.nodes.new('ShaderNodeTexCoord')
    nt.links.new(tc.outputs['Generated'], mp.inputs[0]); nt.links.new(mp.outputs[0], env.inputs[0]); mp.inputs['Rotation'].default_value[2] = 1.2; nt.links.new(env.outputs[0], bg.inputs[0]); bg.inputs[1].default_value = .42
    return sc
def light(sc, pos, tgt, e, col, sz):
    l = bpy.data.lights.new('a', 'AREA'); l.energy = e; l.color = col; l.size = sz; o = bpy.data.objects.new('a', l); sc.collection.objects.link(o); o.location = pos; o.rotation_euler = (Vector(tgt)-Vector(pos)).to_track_quat('-Z', 'Y').to_euler()
def shoot(sc, name, fat, res, ang, tilt, size_mul=1.06, gain=1.):
    ms = [o for o in sc.objects if o.type == 'MESH']; root = bpy.data.objects.new('R', None); sc.collection.objects.link(root)
    for o in list(sc.objects):
        if o.parent is None and o is not root and o.type != 'LIGHT': o.parent = root
    bpy.context.view_layer.update()
    # glTF +Y (tip) is blender +Z, flat faces -Y. Camera looks along +Y.
    root.matrix_world = Matrix.Rotation(math.radians(ang), 4, 'Y')@Matrix.Rotation(math.radians(tilt), 4, 'Z')@Matrix.Diagonal((fat, fat, 1, 1)); bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get(); pts = []
    for o in ms:
        oe = o.evaluated_get(dg); me = oe.to_mesh(); mw = o.matrix_world; pts += [mw@v.co for v in list(me.vertices)[::3]]
    lo = [min(p[i] for p in pts) for i in range(3)]; hi = [max(p[i] for p in pts) for i in range(3)]; c = Vector([(lo[i]+hi[i])/2 for i in range(3)]); s = max(hi[0]-lo[0], hi[2]-lo[2])*size_mul
    cam = bpy.data.cameras.new('c'); cam.type = 'ORTHO'; cam.ortho_scale = s; cam.clip_start = .001; co = bpy.data.objects.new('c', cam); sc.collection.objects.link(co); co.location = c+Vector((0, -4, 0)); co.rotation_euler = (math.pi/2, 0, 0); sc.camera = co
    k = s*s*gain
    light(sc, c+Vector((-.75, -.55, .85))*s, c, 58*k, (1, .80, .58), s*.5); light(sc, c+Vector((.95, .35, -.15))*s, c, 46*k, (.50, .66, 1), s*.5); light(sc, c+Vector((.1, .8, 1.0))*s, c, 40*k, (.75, .85, 1), s*.6); light(sc, c+Vector((.5, -.9, -.8))*s, c, 5*k, (1, .42, .15), s*.6)
    sc.render.resolution_x = sc.render.resolution_y = res; sc.render.filepath = f'{OUT}/{name}.png'; bpy.ops.render.render(write_still=True)
def mat(name, base, metal, rough, emis=None, est=0, bump=0., scale=14):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; b = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'); b.inputs['Base Color'].default_value = (*base, 1); b.inputs['Metallic'].default_value = metal; b.inputs['Roughness'].default_value = rough
    if emis: b.inputs['Emission Color'].default_value = (*emis, 1); b.inputs['Emission Strength'].default_value = est
    if bump:
        n = nt.nodes.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = scale; n.inputs['Detail'].default_value = 8; bp = nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = bump; bp.inputs['Distance'].default_value = .02; nt.links.new(n.outputs[0], bp.inputs['Height']); nt.links.new(bp.outputs[0], b.inputs['Normal'])
    return m
def smooth(p, n=6):
    o = []
    for i in range(len(p)-1):
        a, b, c, d = p[max(i-1, 0)], p[i], p[i+1], p[min(i+2, len(p)-1)]
        for j in range(n):
            t = j/n; o.append(tuple(max(0, .5*(2*b[q]+(c[q]-a[q])*t+(2*a[q]-5*b[q]+4*c[q]-d[q])*t*t+(3*b[q]-a[q]-3*c[q]+d[q])*t**3)) if q == 0 else .5*(2*b[q]+(c[q]-a[q])*t+(2*a[q]-5*b[q]+4*c[q]-d[q])*t*t+(3*b[q]-a[q]-3*c[q]+d[q])*t**3) for q in range(2)))
    return o+[p[-1]]
def std(sc): sc.view_settings.view_transform = 'Standard'; sc.view_settings.look = 'None'
def lathe(prof, m, seg=96):
    me = bpy.data.meshes.new('l'); v = []; f = []
    for i, (r, z) in enumerate(prof):
        for j in range(seg): t = j/seg*math.tau; v.append((r*math.cos(t), r*math.sin(t), z))
    for i in range(len(prof)-1):
        for j in range(seg): f.append((i*seg+j, i*seg+(j+1) % seg, (i+1)*seg+(j+1) % seg, (i+1)*seg+j))
    me.from_pydata(v, [], f); o = bpy.data.objects.new('l', me); bpy.context.scene.collection.objects.link(o); me.materials.append(m)
    for p in me.polygons: p.use_smooth = True
    return o
def curve(pts, r, m, cyc=False):
    cu = bpy.data.curves.new('c', 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = r; cu.bevel_resolution = 5; s = cu.splines.new('POLY'); s.points.add(len(pts)-1); s.use_cyclic_u = cyc
    for p, q in zip(s.points, pts): p.co = (*q, 1)
    o = bpy.data.objects.new('c', cu); bpy.context.scene.collection.objects.link(o); cu.materials.append(m); bpy.context.view_layer.objects.active = o; o.select_set(True); bpy.ops.object.convert(target='MESH'); o.select_set(False); return o
def flask():
    ir = mat('iron', (.10, .085, .07), 1, .36, bump=.35, scale=30); gold = mat('gold', (.55, .36, .14), 1, .3, bump=.15, scale=40); cork = mat('cork', (.16, .09, .045), 0, .85, bump=.6, scale=30)
    gl = bpy.data.materials.new('ember'); gl.use_nodes = True; nt = gl.node_tree; b = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'); b.inputs['Base Color'].default_value = (.03, .008, .003, 1); b.inputs['Roughness'].default_value = .06; b.inputs['Coat Weight'].default_value = 1
    tc = nt.nodes.new('ShaderNodeTexCoord'); n = nt.nodes.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = 7; n.inputs['Detail'].default_value = 7; n.inputs['Distortion'].default_value = 1.6; nt.links.new(tc.outputs['Object'], n.inputs['Vector'])
    sx = nt.nodes.new('ShaderNodeSeparateXYZ'); nt.links.new(tc.outputs['Object'], sx.inputs[0]); mr = nt.nodes.new('ShaderNodeMapRange'); mr.inputs[1].default_value = .30; mr.inputs[2].default_value = -.28; nt.links.new(sx.outputs[2], mr.inputs[0])
    lw = nt.nodes.new('ShaderNodeLayerWeight'); lw.inputs[0].default_value = .35; inv = nt.nodes.new('ShaderNodeMath'); inv.operation = 'SUBTRACT'; inv.inputs[0].default_value = 1; nt.links.new(lw.outputs[1], inv.inputs[1])
    mu = nt.nodes.new('ShaderNodeMath'); mu.operation = 'MULTIPLY'; nt.links.new(mr.outputs[0], mu.inputs[0]); nt.links.new(inv.outputs[0], mu.inputs[1]); m2 = nt.nodes.new('ShaderNodeMath'); m2.operation = 'MULTIPLY'; nt.links.new(mu.outputs[0], m2.inputs[0]); nt.links.new(n.outputs[0], m2.inputs[1])
    cr = nt.nodes.new('ShaderNodeValToRGB'); e = cr.color_ramp.elements; e[0].position = .06; e[0].color = (.01, .001, 0, 1); e[1].position = .62; e[1].color = (1, .62, .18, 1); q = e.new(.20); q.color = (.30, .025, .003, 1); q = e.new(.40); q.color = (.85, .16, .015, 1)
    nt.links.new(m2.outputs[0], cr.inputs[0]); nt.links.new(cr.outputs[0], b.inputs['Emission Color']); b.inputs['Emission Strength'].default_value = 1.15
    body = [(.0, -.36), (.12, -.355), (.22, -.325), (.30, -.26), (.345, -.17), (.355, -.07), (.33, .04), (.27, .14), (.19, .22), (.125, .285), (.10, .34), (.098, .42), (.10, .50)]; body = smooth(body)
    lathe(body, gl); R = lambda z: next((body[i][0]+(body[i+1][0]-body[i][0])*(z-body[i][1])/(body[i+1][1]-body[i][1]) for i in range(len(body)-1) if body[i][1] <= z <= body[i+1][1]), 0)
    lathe([(.0, -.375), (.16, -.375), (.185, -.36), (.19, -.335), (.17, -.32)], ir); lathe([(.095, .30), (.128, .30), (.135, .315), (.128, .335), (.112, .345), (.112, .45), (.135, .465), (.14, .49), (.13, .51), (.095, .51)], ir); lathe(smooth([(.0, .62), (.05, .62), (.08, .60), (.088, .56), (.088, .50), (.0, .50)], 3), cork)
    curve([(R(-.05)*1.01*math.cos(t/64*math.tau), R(-.05)*1.01*math.sin(t/64*math.tau), -.05) for t in range(64)], .013, ir, True)
    for k in range(6): t = k/6*math.tau+.26; curve([(R(z)*1.012*math.cos(t), R(z)*1.012*math.sin(t), z) for z in [-.34+i*.0225 for i in range(29)]], .010, ir)
    for k in range(6): t = k/6*math.tau+.26; bpy.ops.mesh.primitive_uv_sphere_add(radius=.024, location=(R(-.05)*1.02*math.cos(t), R(-.05)*1.02*math.sin(t), -.05)); o = bpy.context.object; o.data.materials.append(gold); [setattr(p, 'use_smooth', True) for p in o.data.polygons]
    curve([(.12*math.cos(t/40*math.tau), .12*math.sin(t/40*math.tau), .325) for t in range(40)], .010, gold, True)
def key():
    ir = mat('iron', (.20, .16, .12), 1, .42, bump=.5, scale=26)
    curve([(0, 0, z) for z in [-.55+i*.05 for i in range(20)]], .034, ir)
    for dx in (-1, 0, 1): curve([(dx*.105+.115*math.cos(t/48*math.tau), 0, .56+(.13 if dx == 0 else -.0)+.115*math.sin(t/48*math.tau)) for t in range(48)], .028, ir, True)
    lathe([(.0, .40), (.05, .40), (.075, .42), (.05, .44), (.05, .46), (.07, .47), (.0, .49)], ir)
    for x, z, w, h in ((.10, -.50, .16, .05), (.10, -.36, .16, .05), (.165, -.43, .05, .19)): bpy.ops.mesh.primitive_cube_add(size=1, location=(x, 0, z)); o = bpy.context.object; o.scale = (w, .045, h); o.data.materials.append(ir); md = o.modifiers.new('b', 'BEVEL'); md.width = .01; md.segments = 3
def bez(a, b, c, d, n=24): return [tuple((1-t)**3*a[i]+3*(1-t)**2*t*b[i]+3*(1-t)*t*t*c[i]+t**3*d[i] for i in range(2)) for t in [j/n for j in range(n+1)]]
def tapered(pts, w, y, m, h=.03):  # raised engraved stroke in the XZ plane, triangular profile, facing -Y
    v = []; f = []; N = len(pts)
    for i, p in enumerate(pts):
        a, b = pts[max(i-1, 0)], pts[min(i+1, N-1)]; tx, tz = b[0]-a[0], b[1]-a[1]; L = math.hypot(tx, tz) or 1; nx, nz = -tz/L, tx/L; q = w*math.sin(math.pi*min(max((i+.35)/(N-.3), 0), 1))**.6
        v += [(p[0]+nx*q, y, p[1]+nz*q), (p[0], y-h*min(1, q/w+.2), p[1]), (p[0]-nx*q, y, p[1]-nz*q)]
        if i: k = i*3; f += [(k-3, k-2, k+1, k), (k-2, k-1, k+2, k+1)]
    me = bpy.data.meshes.new('t'); me.from_pydata(v, [], f); o = bpy.data.objects.new('t', me); bpy.context.scene.collection.objects.link(o); me.materials.append(m); return o
def prism(poly, y, m, h=.05, inset=.45):  # faceted boss: outline rising to an inset ridge
    c = (sum(p[0] for p in poly)/len(poly), sum(p[1] for p in poly)/len(poly)); n = len(poly); v = [(x, y, z) for x, z in poly]+[(c[0]+(x-c[0])*inset, y-h, c[1]+(z-c[1])*(1-(1-inset)*.12 if abs(z-c[1]) > .25 else inset)) for x, z in poly]
    f = [(i, (i+1) % n, n+(i+1) % n, n+i) for i in range(n)]+[tuple(range(n, 2*n))]; me = bpy.data.meshes.new('p'); me.from_pydata(v, [], f); o = bpy.data.objects.new('p', me); bpy.context.scene.collection.objects.link(o); me.materials.append(m); return o
def crest():
    dk = mat('dk', (.030, .024, .020), 1, .52, bump=.55, scale=22); gd = mat('gd', (.46, .29, .11), 1, .36, bump=.30, scale=34); hi = mat('hi', (.86, .70, .44), 1, .24, bump=.16, scale=40); em = mat('em', (.9, .3, .06), 1, .35, (1, .23, .025), 1.0)
    def rl(p, m): o = lathe(p, m, 160); o.rotation_euler = (math.pi/2, 0, 0); bpy.context.view_layer.update(); return o
    rl([(0, .0), (.80, .0), (.83, .02), (.84, .05)], dk); rl([(.83, -.02), (.835, .05), (.86, .085), (.90, .10), (.945, .085), (.97, .04), (.985, -.02)], gd); rl([(.765, -.01), (.77, .022), (.782, .03), (.794, .022), (.80, -.01)], gd)
    for k in range(48): t = k/48*math.tau; bpy.ops.mesh.primitive_uv_sphere_add(radius=.017, segments=12, ring_count=8, location=(.905*math.cos(t), -.10, .905*math.sin(t))); o = bpy.context.object; o.data.materials.append(hi)
    for s in (-1, 1):
        g = lambda P: [(x*s, z) for x, z in P]
        tapered(g(bez((.07, -.56), (.60, -.40), (.52, .06), (.25, .54))), .034, -.012, em, .04); tapered(g(bez((.09, -.44), (.40, -.26), (.31, .00), (.16, .18))), .024, -.012, em, .03)
        for k in range(4): a0 = math.radians(28+k*23); q = [(.70*math.cos(a0+j/16*.30), .70*math.sin(a0+j/16*.30)) for j in range(17)]; tapered(g(q), .016, -.012, gd, .02); tapered(g([(x, -z) for x, z in q]), .016, -.012, gd, .02)
    prism([(0, -.66), (.052, -.54), (.060, .36), (-.060, .36), (-.052, -.54)], -.02, hi, .055, .06); prism([(.27, .44), (.24, .35), (0, .385), (-.24, .35), (-.27, .44), (0, .425)], -.02, hi, .06, .7); prism([(.030, .42), (.030, .62), (-.030, .62), (-.030, .42)], -.02, gd, .05, .5); prism([(0, .60), (.062, .675), (0, .75), (-.062, .675)], -.02, hi, .06, .2)
def ash():
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=6, radius=.5); o = bpy.context.object; o.scale = (.92, .75, .80); m = mat('cinder', (.028, .024, .023), 0, .9); nt = m.node_tree; b = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'); o.data.materials.append(m)
    for ty, s, st in (('VORONOI', .34, .22), ('CLOUDS', .10, .06)):
        tx = bpy.data.textures.new('t', ty); tx.noise_scale = s; d = o.modifiers.new('d', 'DISPLACE'); d.texture = tx; d.strength = st
    tc = nt.nodes.new('ShaderNodeTexCoord'); n = nt.nodes.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = 3; mx = nt.nodes.new('ShaderNodeMixRGB'); mx.inputs[0].default_value = .22; nt.links.new(tc.outputs['Object'], n.inputs['Vector']); nt.links.new(tc.outputs['Object'], mx.inputs[1]); nt.links.new(n.outputs[1], mx.inputs[2])
    v = nt.nodes.new('ShaderNodeTexVoronoi'); v.feature = 'DISTANCE_TO_EDGE'; v.inputs['Scale'].default_value = 3.0; nt.links.new(mx.outputs[0], v.inputs['Vector']); cr = nt.nodes.new('ShaderNodeValToRGB'); e = cr.color_ramp.elements; e[0].position = 0; e[0].color = (1, .62, .20, 1); e[1].position = .075; e[1].color = (0, 0, 0, 1); q = e.new(.022); q.color = (.95, .16, .01, 1); nt.links.new(v.outputs[0], cr.inputs[0]); nt.links.new(cr.outputs[0], b.inputs['Emission Color']); b.inputs['Emission Strength'].default_value = 1.25
    g = nt.nodes.new('ShaderNodeTexNoise'); g.inputs['Scale'].default_value = 26; bp = nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = .7; nt.links.new(tc.outputs['Object'], g.inputs['Vector']); nt.links.new(g.outputs[0], bp.inputs['Height']); nt.links.new(bp.outputs[0], b.inputs['Normal'])
for n in NAMES:
    for big in ((False, True) if n in SRC else (False,)):
        sc = new()
        if n in SRC:
            p = f'{H}/{SRC[n]}'
            if not os.path.exists(p): print('missing', p); break
            bpy.ops.import_scene.gltf(filepath=p)
            for o in [o for o in sc.objects if '-col' in o.name.lower()]: bpy.data.objects.remove(o)
            if n == 'flaskm': sc.view_settings.view_transform = 'Standard'; sc.view_settings.look = 'None'; shoot(sc, n, 1, 384, 0, 20, 1.08, .5); break
            if n == 'shield': shoot(sc, n+('_l' if big else ''), 1, 1024 if big else 256, 0, 24)
            else: shoot(sc, n+('_l' if big else ''), 1.0 if big else {'ls': 1.55, 'gs': 1.5, 'kt': 1.9}[n], 1400 if big else 256, 45, {'ls': 18, 'gs': 18, 'kt': 0}[n], 1.06, {'ls': 2.6, 'gs': 2.8, 'kt': 5.}[n]*(.75 if big else 1.15))
        elif n == 'flask': flask(); sc.view_settings.view_transform = 'Standard'; sc.view_settings.look = 'None'; shoot(sc, n, 1, 384, 0, 20, 1.08, .45)
        elif n == 'crest': crest(); std(sc); shoot(sc, n, 1, 320, 0, 0, 1.02, .42)
        elif n == 'ash': ash(); std(sc); shoot(sc, n, 1, 192, 0, 25, 1.04, .9)
        elif n == 'key': key(); shoot(sc, n, 1, 256, 35, 15)
