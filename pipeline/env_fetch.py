"""Fetch the CC0 Poly Haven sources of the world kit (textures 2K, models as glTF) into SCRATCH/dl/ph."""
import json, os, sys, urllib.request, concurrent.futures as cf
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); from env_paths import S; D=S+'/dl/ph'
TEX='medieval_blocks_03 stone_wall_05 rock_wall_08 monastery_stone_floor rock_tile_floor_02 cobblestone_01 rock_face_03 dark_rock brown_mud_03 burned_ground_01 forest_ground_04 rusty_metal_04 medieval_wood wood_planks_dirt rock_surface bark_willow roof_slates_02 rough_linen hessian_230 castle_wall_slates withered_grass rock_boulder_dry'.split()
MOD='gothic_statue dead_tree_trunk_02 dead_quiver_trunk dead_quiver_branch_01 root_cluster_01 pine_roots single_root boulder_01 rock_09 rock_face_01 rock_face_02 rock_moss_set_01 namaqualand_cliff_02 namaqualand_boulder_02 namaqualand_boulder_03 namaqualand_boulder_05 mountainside dry_branches_medium_01 fern_02 lion_head stone_fire_pit tree_stump_01 weed_plant_02 wild_rooibos_bush grass_medium_02'.split()
def get(u):
    return urllib.request.urlopen(urllib.request.Request(u,headers={'User-Agent':'asset-fetch/1.0'}),timeout=120).read()
def dl(a):
    u,p=a
    if os.path.exists(p) and os.path.getsize(p)>0: return 0
    os.makedirs(os.path.dirname(p),exist_ok=True); b=get(u); open(p,'wb').write(b); return len(b)
jobs=[]
for t in TEX:
    f=json.loads(get('https://api.polyhaven.com/files/'+t))
    for m in ('Diffuse','diff_png','nor_gl','Rough','AO','Metal','Displacement'):
        if m in f and '2k' in f[m]:
            x=f[m]['2k'].get('jpg') or f[m]['2k'].get('png'); jobs.append((x['url'],f'{D}/tex/{t}/{m.lower()}.'+x['url'].rsplit('.',1)[1]))
for t in MOD:
    f=json.loads(get('https://api.polyhaven.com/files/'+t))
    r='1k' if t not in ('gothic_statue','mountainside','namaqualand_cliff_02','rock_face_01','rock_face_02') else '2k'
    g=f['gltf'][r]['gltf']; b=f'{D}/mod/{t}/'; jobs.append((g['url'],b+t+'.gltf'))
    for k,v in g['include'].items():
        assert '..' not in k; jobs.append((v['url'],b+k))
with cf.ThreadPoolExecutor(8) as ex: print('MB',sum(ex.map(dl,jobs))/1e6,'files',len(jobs))
