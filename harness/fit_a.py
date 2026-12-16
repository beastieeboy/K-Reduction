import sys,math; sys.path.insert(0,str(__import__('pathlib').Path.home()/'K_REDUCTION_BADANIE/skrypty'))
import numpy as np
from scipy.optimize import minimize_scalar
import slay_det as S
F=['03b_static_-20dB','03b_static_-60dB','04_multitone']
rows=[(10,'ref3/slay_10'),(25,'ref3/slay_25'),(35,'slay/s35'),(40,'slay/s40'),(50,'ref3/slay_50'),(60,'slay/s60'),(75,'slay/s75'),(90,'slay/s90'),(95,'slay/s95'),(99,'slay/s99')]
D={}
for s,d in rows:
    L=[]
    for n in F:
        x=S.load(S.FX/f'{n}.wav').astype(np.float32).astype(np.float64); y=S.load(f'out/{d}/{n}.wav')
        sc=S.lfilter([S.c[0],S.c[1]],[1,S.c[2]],S.lfilter([S.c[0],S.c[1]],[1,S.c[2]],x,axis=0),axis=0); L.append((x,sc,y))
    a0=(math.exp(-0.08*s)-math.exp(-8))/(1-math.exp(-8))
    f=lambda la: np.mean([np.mean((S.run3(x,sc,S.bq,math.exp(la),630)-y)**2)/np.mean(y**2) for x,sc,y in L])
    r=minimize_scalar(f,bounds=(math.log(a0)-0.05,math.log(a0)+0.05),method='bounded',options={'xatol':1e-9})
    a=math.exp(r.x); D[s]=a
    print(f'slay {s:3d}: a_fit={a:.8f}  a0={a0:.8f}  ln a={math.log(a):.6f}  rel={10*np.log10(r.fun):.1f} dB',flush=True)
s=np.array(list(D)); la=np.log(np.array(list(D.values())))
print('lin fit ln a = p0 + p1*s:',np.polyfit(s,la,1))
