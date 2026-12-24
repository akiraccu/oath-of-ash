"""pow(x, y) with x < 0 is NaN on D3D12/AMD (even y = 2.0), and MSAA extrapolates varyings slightly below 0: one NaN pixel becomes a big white blob in the glow pass.
Rule: shaders call apow(x, y) = pow(abs(x), y), never pow(). `python shader_lint.py <game dir> [--fix]`. gd.sh check runs it with --fix."""
import sys,os,re,glob
root=sys.argv[1]; fix='--fix' in sys.argv; DEF='float apow(float x, float y) { return pow(abs(x), y); } vec2 apow(vec2 x, vec2 y) { return pow(abs(x), y); } vec3 apow(vec3 x, vec3 y) { return pow(abs(x), y); }   // see pipeline/shader_lint.py\n'; OLD=re.compile(r'^[^\n]*float apow\(float \w+, float \w+\)[^\n]*\n',re.M); FX='res://vfx/shaders/fx.gdshaderinc'
files=[f for e in('gdshader','gdshaderinc') for f in glob.glob(f'{root}/**/*.{e}',recursive=True) if '.godot' not in f]
T={('res://'+os.path.relpath(f,root).replace('\\','/')):open(f,encoding='utf8',newline='').read() for f in files}
INC=re.compile(r'^\s*#include\s+"([^"]+)"',re.M)
def lst(k): return [i if i.startswith('res://') else k.rsplit('/',1)[0]+'/'+i for i in INC.findall(T.get(k,''))]
def incs(k,seen):
    if k in seen: return seen
    seen.add(k)
    for i in lst(k): incs(i,seen)
    return seen
used_by={i for k in T for i in lst(k)}
code=lambda t: re.sub(r'//[^\n]*','',t)
RAW=re.compile(r'(?<![A-Za-z0-9_])pow\(')
bad=[]
for k,t in list(T.items()):
    body=OLD.sub('',t); hits=len(RAW.findall(code(body))); need=hits>0 or 'apow(' in code(body)
    if hits:
        bad.append((k,hits)); body='\n'.join((RAW.sub('apow(',a)+(('//'+b) if s else '')) for a,s,b in (l.partition('//') for l in body.split('\n')))
    if k==FX: new=body.replace('uniform float now',DEF+'uniform float now',1) if need or fix else body
    elif need and FX not in incs(k,set()) and not (k.endswith('inc') and k in used_by and all(FX in incs(u,set()) for u in T if k in incs(u,set()) and u!=k)):
        m=list(re.finditer(r'^(shader_type|render_mode)[^;]*;[^\n]*\n',body,re.M)); at=m[-1].end() if m else 0; new=body[:at]+DEF+body[at:]
    else: new=body
    if fix and new!=t: open(os.path.join(root,k[6:]),'w',encoding='utf8',newline='').write(new)
for k,h in bad: print(('fixed ' if fix else 'RAW POW ')+k,h)
print(f'shader lint: {len(T)} files, {len(bad)} with raw pow()'+(' -> repaired' if fix and bad else ''))
