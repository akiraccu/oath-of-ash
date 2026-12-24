"""contact sheet of game/tex sets: albedo | normal | orm, relit preview"""
import numpy as np,sys,os
from PIL import Image,ImageDraw
T=os.path.dirname(os.path.abspath(__file__))+'/../game/tex/'; out=sys.argv[1]; names=sys.argv[2:]; W=340
im=Image.new('RGB',(6*W,-(-len(names)//3)*W)); 
for i,n in enumerate(names):
    g=lambda s:np.asarray(Image.open([T+n+s+e for e in('.jpg','.png') if os.path.exists(T+n+s+e)][0]).convert('RGB').resize((2*W,2*W),3),float)/255
    d,nn,o=g('_d'),g('_n')*2-1,g('_orm'); L=np.array([-.5,.45,.55]); L/=np.linalg.norm(L); lit=np.clip(nn@L,0,1); H=L+np.array([0,0,1]); H/=np.linalg.norm(H); sp=np.clip(nn@H,0,1)**(2/np.maximum(o[...,1],.1)**2)*.15
    r=(d**2.2*(lit*2.6+.25*o[...,0])[...,None]+sp[...,None]*lit[...,None]); r=np.clip(r,0,1)**(1/2.2); t=Image.fromarray((r*255).astype('u1')).resize((W,W)); x,y=(i%3)*2*W,(i//3)*W; im.paste(t,(x,y)); im.paste(Image.fromarray((d*255).astype('u1')).resize((W,W)),(x+W,y)); ImageDraw.Draw(im).text((x+4,y+4),n,fill=(255,255,0))
im.save(out,quality=88)
