"""Write .godot/global_script_class_cache.cfg from the class_name lines (same content the editor scan produces), so new classes are known without an import run."""
import sys, os, re
P=sys.argv[1]; out=[]
for r,ds,fs in os.walk(P):
    ds[:]=[d for d in ds if not d.startswith('.') and not (r==P and d in('tex','env','audio','char','anim','weapons'))]
    for f in fs:
        if f.endswith('.gd'):
            t=open(os.path.join(r,f),encoding='utf8',errors='replace').read(); m=re.search(r'^(@abstract\s+)?class_name\s+(\w+)(?:\s+extends\s+([\w."/:]+))?',t,re.M)
            if m:
                b=m.group(3) or (re.search(r'^extends\s+([\w."/:]+)',t,re.M) or [0,'RefCounted'])[1]; rel=os.path.relpath(os.path.join(r,f),P).replace('\\','/')
                out.append((m.group(2),b.strip('"'),rel,bool(m.group(1)),t.lstrip().startswith('@tool')))
out.sort(); os.makedirs(P+'/.godot',exist_ok=True)
s='list=['+', '.join('{\n"base": &"%s",\n"class": &"%s",\n"icon": "",\n"is_abstract": %s,\n"is_tool": %s,\n"language": &"GDScript",\n"path": "res://%s"\n}'%(b,c,str(a).lower(),str(t).lower(),p) for c,b,p,a,t in out)+']\n'
f=P+'/.godot/global_script_class_cache.cfg'
if not os.path.exists(f) or open(f,encoding='utf8').read()!=s: open(f,'w',encoding='utf8',newline='\n').write(s)
