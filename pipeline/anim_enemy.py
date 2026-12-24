"""Builds the three enemy animation libraries: game/anim/{bones,vigil,cantor}.glb + .json
usage: python pipeline/anim_enemy.py [bones|vigil|cantor ...] [--sheet]   (about 1-2 minutes per library)"""
import os, sys
os.environ.setdefault('OMP_NUM_THREADS', '2'); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
def main(a):
    import importlib
    from anim_enemy_kit import proxies
    proxies(); libs = [x for x in a if not x.startswith('-')] or ['bones', 'vigil', 'cantor']
    for l in libs:
        m = importlib.import_module('anim_enemy_'+l); m.build()
        if '--sheet' in a:
            for k in range(0, len(m.ORDER), 4): m.show(m.ORDER[k:k+4], f'final_{l}_{k//4}', views=('q', 'front'), n=11)
if __name__ == '__main__': main(sys.argv[1:])
