import sys,math,json; sys.path.insert(0,str(__import__('pathlib').Path.home()/'K_REDUCTION_BADANIE/skrypty'))
import numpy as np
from scipy.optimize import minimize_scalar
import slay_det as S
F=['03b_static_-20dB','03b_static_-10dB']
out={}
for s in [1,2,3,5,7.5,10,15,20,25,30,35,40,45,50,55,60,65,70,75,80,85,90,95,97,98,99,99.5,99.9]:
    d=f'out/slay/s{s:g}'; L=[]
    for n in F:
        try: y=S.load(f'{d}/{n}.wav')
        except Exception: continue
        x=S.load(S.FX/f'{n}.wav').astype(np.float32).astype(np.float64)
        sc=S.lfilter([S.c[0],S.c[1]],[1,S.c[2]],S.lfilter([S.c[0],S.c[1]],[1,S.c[2]],x,axis=0),axis=0); L.append((x,sc,y))
    a0=(math.exp(-0.0804*s)-math.exp(-8.04))/(1-math.exp(-8.04))
    f=lambda la: np.mean([np.mean((S.run3(x,sc,S.bq,math.exp(la),630)-y)**2)/np.mean(y**2) for x,sc,y in L])
    r=minimize_scalar(f,bounds=(math.log(a0)-0.08,math.log(a0)+0.08),method='bounded',options={'xatol':1e-10})
    out[s]=math.exp(r.x); print(f'slay {s:5g}: a={out[s]:.9f}  rel={10*np.log10(r.fun):.1f} dB  ({len(L)} pliki)',flush=True)
json.dump({str(k):v for k,v in out.items()},open(str(__import__('pathlib').Path.home()/'K_REDUCTION_BADANIE/out/etap3/slay_a_table.json'),'w'),indent=1)
