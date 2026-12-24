"""Godot side of the world kit: writes game/env/mat/<material>.tres and the .import files (external materials, VRAM compression).
Existing uids are kept. Usage: python env_godot.py"""
import os, re, json, struct, glob
G=os.path.abspath(os.path.dirname(os.path.abspath(__file__))+'/../game')+'/'
def glbj(f): d=open(f,'rb').read(); n=struct.unpack_from('<I',d,12)[0]; return json.loads(d[20:20+n])
def fnd(n,s):
    for a in('env/tex/','tex/'):
        for e in('jpg','png'):
            if os.path.exists(f'{G}{a}{n}_{s}.{e}'): return f'res://{a}{n}_{s}.{e}'
def tres(name,shader,tex,par):
    L=[f'[gd_resource type="ShaderMaterial" load_steps={len(tex)+2} format=3]','',f'[ext_resource type="Shader" path="res://env/{shader}.gdshader" id="1"]']; k=2; B=[]
    for a,p in tex.items():
        assert p and os.path.exists(G+p[6:]),(name,a,p); L.append(f'[ext_resource type="Texture2D" path="{p}" id="{k}"]'); B.append(f'shader_parameter/{a} = ExtResource("{k}")'); k+=1
    for a,v in par.items(): B.append(f'shader_parameter/{a} = '+(f'Color({v[0]}, {v[1]}, {v[2]}, 1)' if isinstance(v,tuple) and len(v)==3 else f'Vector4({", ".join(map(str,v))})' if isinstance(v,tuple) else str(v)))
    open(f'{G}env/mat/{name}.tres','w',newline='\n').write('\n'.join(L+['','[resource]',f'resource_name = "{name}"','render_priority = 0','shader = ExtResource("1")']+B)+'\n')
MAC=dict(macro_tex='res://tex/macro.jpg',ash_tex='res://tex/ash_mask.jpg')
# per-material overrides of the kit shader
K=dict(wall=dict(ash=.55),block=dict(ash=.6),rubble=dict(ash=.5),stone=dict(ash=.6),trim=dict(ash=.6),slab=dict(ash=.45,wet=.35),flag=dict(ash=.45,wet=.35),cobble=dict(ash=.35,wet=.4),cliff=dict(ash=.6),mud=dict(ash=.1,wet=.8,macro_strength=.6),soil=dict(ash=.35,wet=.15,macro_strength=.6),ash=dict(ash=.5,macro_strength=.6),grass=dict(ash=.3,macro_strength=.6),
 iron=dict(ash=.25,wear=.5,macro_strength=.2,specular_level=.5),wood=dict(ash=.4,macro_strength=.3),plank=dict(ash=.4,macro_strength=.3),bark=dict(ash=.45,macro_strength=.3),roof=dict(ash=.65),cloth=dict(ash=.2,macro_strength=.2,wear=0.))
def materials(names):
    for n in sorted(names):
        if n=='glass': tres(n,'glass',dict(albedo_tex=fnd(n,'d'),normal_tex=fnd(n,'n'),orm_tex=fnd(n,'orm')),{})
        elif n=='ember': tres(n,'ember',dict(albedo_tex=fnd('coal','d'),normal_tex=fnd('coal','n'),emit_tex=fnd('coal','e'),noise_tex='res://tex/noise_rgba.png'),{})
        elif n=='banner':
            for s in('','_b'): tres(n+s,'banner',dict(albedo_tex=fnd(n+s,'d'),normal_tex=fnd(n,'n'),noise_tex='res://tex/noise_rgba.png'),{})
        elif n=='grassblade': tres(n,'foliage',dict(noise_tex='res://tex/noise_rgba.png'),{})
        elif n in('wax','leather'): c={'wax':((.80,.71,.58),.45),'leather':((.23,.19,.16),.75)}[n]; tres(n,'kit',MAC,dict(tint=c[0],rough_mul=c[1],metal_mul=0.,ash=.0,wear=0.,macro_strength=.15,normal_strength=0.))
        else:
            p=dict(K.get(n,{})); 
            if n not in K: p=dict(ash=0. if n in('raven','skull','chandelier','candelabra','candle_a','lantern') else .3 if n.startswith(('corpse','gate','door','cart','pillory','jar')) else .35 if n.startswith('sky') else .5,wear=0.,macro_strength=0. if n.startswith('sky') else .25)
            tres(n,'kit',dict(albedo_tex=fnd(n,'d'),normal_tex=fnd(n,'n'),orm_tex=fnd(n,'orm'),**MAC),p)
    t=dict(macro_tex='res://tex/macro.jpg')
    for a,b in(('soil','soil'),('ash','ash'),('path','cobble'),('mud','mud')): t|={f'{a}_{s}':fnd(b,s) for s in('d','n','h')}
    tres('ground','ground',t,{})
def imp(res,remap,params):
    f=G+res[6:]+'.import'; uid=''
    if os.path.exists(f): m=re.search(r'^uid="[^"]+"',open(f,encoding='utf8').read(),re.M); uid=m[0]+'\n' if m else ''
    s='[remap]\n\n'+remap+uid+f'\n[deps]\n\nsource_file="{res}"\n\n[params]\n\n'+params; old=open(f,encoding='utf8').read() if os.path.exists(f) else ''
    # Godot adds its own defaults to the file: rewrite only when one of our values is missing, so nothing is re-imported needlessly
    simple=[l for l in params.split('_subresources=')[0].split('\n') if '=' in l]; mats=re.findall(r'res://env/mat/\w+\.tres',params)
    if not old or any(l not in old for l in simple) or any(m not in old for m in mats): open(f,'w',encoding='utf8',newline='\n').write(s)
ALL={'wall','block','rubble','stone','trim','slab','flag','cobble','cliff','mud','soil','ash','grass','iron','wood','plank','bark','roof','cloth'}
def main():
    os.makedirs(G+'env/mat',exist_ok=True); names=set(); use={}
    for f in sorted(glob.glob(G+'env/*.glb')): j=glbj(f); m=[x['name'] for x in j.get('materials',[])]; names|=set(m); use[f]=m
    names|=ALL; materials(names)
    for f,m in use.items():
        sub='_subresources={\n"materials": {\n'+',\n'.join(f'"{x}": {{\n"use_external/enabled": true,\n"use_external/path": "res://env/mat/{x}.tres"\n}}' for x in m)+'\n}\n}\n'
        imp('res://env/'+os.path.basename(f),'importer="scene"\nimporter_version=1\ntype="PackedScene"\n','nodes/root_type=""\nnodes/root_name=""\nnodes/apply_root_scale=true\nnodes/root_scale=1.0\nmeshes/ensure_tangents=true\nmeshes/generate_lods='+('false' if re.match(r'(tree_|brambles|grass_|branches|chain|fence|portcullis|gate_iron|banner|corpse)',os.path.basename(f)) else 'true')+'\nmeshes/create_shadow_meshes=true\nmeshes/light_baking=1\nmeshes/lightmap_texel_size=0.2\nanimation/import=false\n'+sub)
    for d in('tex/','env/tex/'):
        for f in sorted(glob.glob(G+d+'*.*')):
            if not f.endswith(('.jpg','.png')): continue
            b=os.path.basename(f); nrm=bool(re.search(r'_n\.(jpg|png)$',b)); fx=b.startswith(('p_','slash','noise_rgba'))
            imp('res://'+d+b,'importer="texture"\ntype="CompressedTexture2D"\n',f'compress/mode={0 if fx else 2}\ncompress/high_quality=false\ncompress/normal_map={1 if nrm else 2}\nmipmaps/generate=true\nmipmaps/limit=-1\nroughness/mode=0\nprocess/fix_alpha_border=true\nprocess/premult_alpha=false\nprocess/size_limit=0\ndetect_3d/compress_to=0\n')
    print(len(names),'materials',len(use),'glbs')
if __name__=='__main__': main()
