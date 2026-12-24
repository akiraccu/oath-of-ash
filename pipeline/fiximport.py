import sys,glob,re
# every clip library must be imported at 60 fps, without the track optimizer and without dropping constant tracks
SUB='_subresources={\n"nodes": {\n"PATH:AnimationPlayer": {\n"optimizer/enabled": false\n}\n}\n}'
for f in glob.glob(sys.argv[1]+'/anim/*.glb.import'):
    s=open(f,encoding='utf8').read(); t=s
    if '"optimizer/enabled": false' not in t and '"optimizer/enabled":false' not in t: t=re.sub(r'^_subresources=\{\}$',lambda m:SUB,t,flags=re.M)
    t=re.sub(r'^animation/remove_immutable_tracks=true$','animation/remove_immutable_tracks=false',t,flags=re.M); t=re.sub(r'^animation/fps=.*$','animation/fps=60.0',t,flags=re.M)
    if t!=s: open(f,'w',encoding='utf8',newline='\n').write(t); print('import settings repaired:',f)
