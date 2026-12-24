"""SCRATCH folder: environment variable OOA_SCRATCH, else the path given in docs/DESIGN.md."""
import os,re
def scratch():
    if os.environ.get('OOA_SCRATCH'): return os.environ['OOA_SCRATCH']
    m=re.search(r'SCRATCH = (\S+)',open(os.path.dirname(os.path.abspath(__file__))+'/../docs/DESIGN.md',encoding='utf8').read()); return m[1]
S=scratch()
