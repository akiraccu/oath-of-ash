import sys, os, shutil
S='./scratch'; H=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','game'); D=f'{S}/lite/{sys.argv[1]}'
def cp(a,b):
    if os.path.isdir(a):
        for x in os.listdir(a): cp(os.path.join(a,x),os.path.join(b,x))
        return
    try:
        sa=os.stat(a)
        if os.path.exists(b) and os.stat(b).st_mtime>=sa.st_mtime and os.stat(b).st_size==sa.st_size: return
        os.makedirs(os.path.dirname(b),exist_ok=True); shutil.copy2(a,b)
    except OSError as e: print('skip',os.path.basename(a),e.__class__.__name__)
for d in 'core player vfx ui tests enemies boss world cutscene'.split():
    if os.path.isdir(f'{H}/{d}'): cp(f'{H}/{d}',f'{D}/{d}')
for f in ['project.godot','override.cfg','weapons/longsword.glb','weapons/claymore.glb','weapons/katana.glb','weapons/weapons.json']+[a.replace('\\','/') for a in sys.argv[2:]]:
    if os.path.exists(f'{H}/{f}'): cp(f'{H}/{f}',f'{D}/{f}')
    else: print('missing',f)
for f in ['char/player.glb','anim/loco.glb','anim/loco.json','anim/ls.glb','anim/ls.json']:
    if not os.path.exists(f'{D}/{f}'): cp(f'{S}/ct/{f}',f'{D}/{f}')
print(D)
