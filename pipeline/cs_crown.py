"""The king's crown of the opening and the ending. blender -b --factory-startup --python cs_crown.py -- out.glb [preview.png]
Band + rope rims + five lilies (one snapped, one bent out, one bent in) + five small points + cabochons (two lost). Colour attribute: rgb = AO * grime, a = edge wear."""
import bpy, bmesh, math, sys, random
from mathutils import Vector, Matrix, noise
A=sys.argv[sys.argv.index('--')+1:]; OUT=A[0]; random.seed(7)
bpy.ops.wm.read_factory_settings(use_empty=True); SC=bpy.context.scene
R=.104
def mat(n,c,m,r):
    q=bpy.data.materials.new(n); q.use_nodes=True; b=next(x for x in q.node_tree.nodes if x.type=='BSDF_PRINCIPLED'); b.inputs['Base Color'].default_value=(*c,1); b.inputs['Metallic'].default_value=m; b.inputs['Roughness'].default_value=r; return q
GOLD=mat('crown_gold',(.55,.36,.13),1,.42); GEM=mat('crown_gem',(.12,.004,.008),0,.08)
def obj(n,bm,m,smooth=True):
    me=bpy.data.meshes.new(n); bm.to_mesh(me); bm.free(); o=bpy.data.objects.new(n,me); SC.collection.objects.link(o); me.materials.append(m)
    for p in me.polygons: p.use_smooth=smooth
    return o
def flare(z): return .010*max(0,z/.042)**2 if z<=.042 else .010+(z-.042)*.16
def wrap(x,y,z,a0): # flat x (tangent) y (out) z (up) -> round the band at angle a0
    r=R+flare(z)+y; a=a0+x/R; return Vector((r*math.cos(a),r*math.sin(a),z))
# band
bm=bmesh.new(); N=160; H=[0,.003,.010,.018,.026,.034,.039,.042]; T=.0036; ring=[]
for side in (0,1):
    for z in H:
        ring.append([bm.verts.new(wrap(0,(0 if side==0 else -T),z,2*math.pi*i/N)) for i in range(N)])
n=len(H)
for i in range(N):
    j=(i+1)%N
    for k in range(n-1):
        bm.faces.new((ring[k][i],ring[k][j],ring[k+1][j],ring[k+1][i])); bm.faces.new((ring[n+k][j],ring[n+k][i],ring[n+k+1][i],ring[n+k+1][j]))
    bm.faces.new((ring[n-1][i],ring[n-1][j],ring[2*n-1][j],ring[2*n-1][i])); bm.faces.new((ring[0][j],ring[0][i],ring[n][i],ring[n][j]))
band=obj('band',bm,GOLD)
# twisted rims
def rope(z,y,r,tw):
    bm=bmesh.new(); M=400; K=10; g=[]
    for i in range(M):
        a=2*math.pi*i/M; row=[]
        for k in range(K):
            b=2*math.pi*k/K; rr=r*(1+.28*math.sin(a*tw+2*b)); row.append(bm.verts.new(wrap(0,y+rr*math.cos(b),z,a)+Vector((0,0,rr*math.sin(b)))))
        g.append(row)
    for i in range(M):
        for k in range(K): bm.faces.new((g[i][k],g[(i+1)%M][k],g[(i+1)%M][(k+1)%K],g[i][(k+1)%K]))
    return obj('rope',bm,GOLD)
parts=[band,rope(.0035,.0012,.0032,52),rope(.0405,.0012,.0032,52)]
# lily outline (half, x>=0) in metres, base at z=.040
def bez(p0,p1,p2,p3,n=9): return [tuple((1-t)**3*a+3*(1-t)**2*t*b+3*(1-t)*t*t*c+t**3*d for a,b,c,d in zip(p0,p1,p2,p3)) for t in [i/n for i in range(1,n+1)]]
half=[(.0145,.040),(.0115,.0475),(.0072,.0535)]
half+=bez((.0072,.0535),(.0125,.0530),(.0215,.0535),(.0225,.0640))   # curl out
half+=bez((.0225,.0640),(.0228,.0715),(.0160,.0745),(.0140,.0690))   # curled tip
half+=bez((.0140,.0690),(.0185,.0690),(.0185,.0620),(.0130,.0615))
half+=bez((.0130,.0615),(.0080,.0610),(.0058,.0640),(.0062,.0690),5)
half+=bez((.0062,.0690),(.0135,.0800),(.0085,.0940),(0,.1080),9)
def plate(out,y0,y1,a0,bend=None,cut=None):
    pts=[Vector((x,z)) for x,z in out]
    bm=bmesh.new(); f=[]
    vs=[bm.verts.new((p.x,y1,p.y)) for p in pts]; fc=bm.faces.new(vs)
    ex=bmesh.ops.extrude_face_region(bm,geom=[fc]); 
    for v in [e for e in ex['geom'] if isinstance(e,bmesh.types.BMVert)]: v.co.y=y0
    bmesh.ops.triangulate(bm,faces=[q for q in bm.faces if len(q.verts)>4],ngon_method='EAR_CLIP'); bmesh.ops.recalc_face_normals(bm,faces=bm.faces)
    o=obj('lily',bm,GOLD,False)
    bpy.context.view_layer.objects.active=o; o.select_set(True)
    rm=o.modifiers.new('r','REMESH'); rm.mode='VOXEL'; rm.voxel_size=.00085; rm.use_smooth_shade=True
    sm=o.modifiers.new('s','SMOOTH'); sm.factor=.5; sm.iterations=3
    bpy.ops.object.modifier_apply(modifier='r'); bpy.ops.object.modifier_apply(modifier='s'); o.select_set(False)
    me=o.data
    for v in me.vertices:
        x,y,z=v.co
        mid=math.exp(-(x/.0035)**2)*.0014*(1 if y>0 else 0)*min(1,max(0,(z-.043)/.02)) # central rib
        y+=mid
        if bend and z>bend[0]:
            t=z-bend[0]; ang=min(1,t/.02)*bend[1]; z,y=bend[0]+t*math.cos(ang)-y*math.sin(ang)*.3,y+t*math.sin(ang)
        if cut: 
            c=cut+.010*noise.noise((x*160,3.1,y*90))+x*.35
            if z>c: z=c+(z-c)*.02
        v.co=wrap(x,y,z,a0)
    return o
full=half+[(-x,z) for x,z in half[::-1][1:]]
bends=[None,(.052,.62),None,(.060,-.48),None]; cuts=[None,None,.064,None,None]
for i in range(5): parts.append(plate(full,-.0032,.0004,2*math.pi*i/5,bends[i],cuts[i]))
# small points with a ball
for i in range(5):
    a=2*math.pi*(i+.5)/5; w=.011; out=[(w,.040),(.0052,.0475),(.0030,.0585),(.0020,.0640),(-.0020,.0640),(-.0030,.0585),(-.0052,.0475),(-w,.040)]
    parts.append(plate(out,-.0032,.0004,a))
    if i!=3:
        bm=bmesh.new(); bmesh.ops.create_uvsphere(bm,u_segments=18,v_segments=12,radius=.0050,matrix=Matrix.Translation(wrap(0,-.0014,.0665,a))); parts.append(obj('ball',bm,GOLD))
# cabochons
def cab(a,z,sx,sz,h,gem=True):
    bm=bmesh.new(); K=40; J=8; g=[]
    for j in range(J):  # bezel: a raised lip
        b=math.pi*j/(J-1); row=[]
        for k in range(K):
            t=2*math.pi*k/K; q=1+.16*math.cos(math.pi-b)*-1; row.append(bm.verts.new(wrap(sx*q*math.cos(t),.0002+.0026*math.sin(b),z+sz*q*math.sin(t),a)))
        g.append(row)
    for j in range(J-1):
        for k in range(K): bm.faces.new((g[j][k],g[j][(k+1)%K],g[j+1][(k+1)%K],g[j+1][k]))
    bmesh.ops.recalc_face_normals(bm,faces=bm.faces); parts.append(obj('bezel',bm,GOLD))
    if not gem: return
    bm=bmesh.new(); g=[]
    for j in range(9):
        b=.5*math.pi*j/8; g.append([bm.verts.new(wrap(sx*.95*math.cos(b)*math.cos(2*math.pi*k/K),.0002+h*math.sin(b),z+sz*.95*math.cos(b)*math.sin(2*math.pi*k/K),a)) for k in range(K)] if j<8 else [bm.verts.new(wrap(0,.0002+h,z,a))])
    for j in range(7):
        for k in range(K): bm.faces.new((g[j][k],g[j][(k+1)%K],g[j+1][(k+1)%K],g[j+1][k]))
    for k in range(K): bm.faces.new((g[7][k],g[7][(k+1)%K],g[8][0]))
    bmesh.ops.recalc_face_normals(bm,faces=bm.faces); parts.append(obj('gem',bm,GEM))
for i in range(5):
    cab(2*math.pi*i/5,.0215,.0092,.0118,.0060,i not in (2,)); cab(2*math.pi*(i+.5)/5,.0215,.0052,.0052,.0036,i!=1)
bpy.ops.object.select_all(action='DESELECT')
for o in parts: o.select_set(True)
bpy.context.view_layer.objects.active=band; bpy.ops.object.join(); o=band; o.name='crown'; me=o.data
# age: oval, dented, hammered
for v in me.vertices:
    p=v.co.copy(); a=math.atan2(p.y,p.x); r=math.hypot(p.x,p.y); n=noise.noise(p*62)*.00050+noise.noise(p*23+Vector((4,1,7)))*.0011; r+=n
    d=(a-2.2+math.pi)%(2*math.pi)-math.pi; r-=.0085*math.exp(-(d/.30)**2)*(1-.4*min(1,p.z/.042)); r*=1+.045*math.cos(2*a+.6)
    v.co=(r*math.cos(a),r*math.sin(a),p.z+.0022*math.sin(a+1.)+noise.noise(p*31)*.0006)
# uv in metres * 1/.35 so the kit iron set gets fine grain
uv=me.uv_layers.new(name='UVMap'); K=1/.30
for poly in me.polygons:
    c=poly.center; a0=math.atan2(c.y,c.x)
    for li in poly.loop_indices:
        v=me.vertices[me.loops[li].vertex_index].co; a=math.atan2(v.y,v.x); a=a0+((a-a0+math.pi)%(2*math.pi)-math.pi); inner=(math.hypot(v.x,v.y)<R-.001); uv.data[li].uv=(a*R*K,(v.z+(math.hypot(v.x,v.y)-R)*1.0)*K)
# AO -> colour attribute
col=me.color_attributes.new('Col','FLOAT_COLOR','POINT'); me.color_attributes.active_color=col; me.color_attributes.render_color_index=0
SC.render.engine='CYCLES'; SC.cycles.samples=48; SC.cycles.device='CPU'; SC.render.bake.target='VERTEX_COLORS'
if SC.world is None: SC.world=bpy.data.worlds.new('w')
SC.world.light_settings.distance=.04
bpy.ops.object.bake(type='AO',target='VERTEX_COLORS')
bm=bmesh.new(); bm.from_mesh(me); bm.verts.ensure_lookup_table(); cur=[]
for v in bm.verts:
    s=0; k=0
    for e in v.link_edges: q=e.other_vert(v).co-v.co; L=q.length; s+=-(v.normal.dot(q))/max(L,1e-6); k+=1
    cur.append(s/max(k,1))
bm.free()
for i,v in enumerate(me.vertices):
    c=col.data[i].color; g=.80+.35*noise.noise(v.co*40); ao=max(.10,min(1,c[0]))**1.35; col.data[i].color=(ao*g,ao*g*.985,ao*g*.96,max(0,min(1,(cur[i]-.05)*3.2)))
print('crown verts',len(me.vertices),'tris',sum(len(p.vertices)-2 for p in me.polygons))
if len(A)>1:
    L=bpy.data.lights.new('k','AREA'); L.energy=3; L.size=.3; lo=bpy.data.objects.new('k',L); lo.location=(.5,-.3,.5); SC.collection.objects.link(lo); lo.rotation_euler=Vector((.5,-.3,.5)).to_track_quat('Z','Y').to_euler()
    L2=bpy.data.lights.new('r','AREA'); L2.energy=2; L2.size=.3; L2.color=(.5,.7,1); l2=bpy.data.objects.new('r',L2); l2.location=(-.5,.5,.3); SC.collection.objects.link(l2); l2.rotation_euler=Vector((-.5,.5,.3)).to_track_quat('Z','Y').to_euler()
    c=bpy.data.cameras.new('c'); c.lens=70; co=bpy.data.objects.new('c',c); co.location=(.42,-.42,.26); SC.collection.objects.link(co); co.rotation_euler=(Vector((.42,-.42,.26))-Vector((0,0,.04))).to_track_quat('Z','Y').to_euler(); SC.camera=co
    SC.world.use_nodes=True; SC.cycles.samples=40; SC.render.resolution_x=900; SC.render.resolution_y=640; SC.render.filepath=A[1]; bpy.ops.render.render(write_still=True)
bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active=o
bpy.ops.export_scene.gltf(filepath=OUT,export_format='GLB',use_selection=True,export_yup=True,export_apply=False,export_tangents=True,export_materials='EXPORT',export_vertex_color='ACTIVE',export_all_vertex_colors=False,export_active_vertex_color_when_no_material=True)
