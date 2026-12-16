import sys,itertools,math; sys.path.insert(0,str(__import__('pathlib').Path.home()/'K_REDUCTION_BADANIE/repo')); sys.path.insert(0,str(__import__('pathlib').Path.home()/'K_REDUCTION_BADANIE/skrypty'))
import numpy as np
from numba import njit
from harness.jst_fit import pair
from f32_det import dips, inv
from dip_search2 import variants
@njit(cache=True)
def det_bq(x,c,aa,ar,H,form,ef,cf):
    b0,b1,b2,a1,a2=c[0],c[1],c[2],c[3],c[4]
    n=len(x); env=0.0; cnt=0; x1=0.0;x2=0.0;y1=0.0;y2=0.0;z1=0.0;z2=0.0;w1=0.0;w2=0.0
    out=np.zeros(n)
    for i in range(n):
        xi=x[i]
        if form==0:
            y=b0*xi+b1*x1+b2*x2-a1*y1-a2*y2; x2=x1;x1=xi;y2=y1;y1=y
        elif form==1:  # DF2
            w=xi-a1*w1-a2*w2; y=b0*w+b1*w1+b2*w2; w2=w1;w1=w
        elif form==2:  # TDF2
            y=b0*xi+z1; z1=b1*xi-a1*y+z2; z2=b2*xi-a2*y
        else:          # DF1 inna kolejność
            y=(b0*xi+b1*x1+b2*x2)-(a1*y1+a2*y2); x2=x1;x1=xi;y2=y1;y1=y
        pk=abs(y)
        c_=(pk>=env) if cf==0 else (pk>env)
        if c_:
            if pk>env:
                if ef==0: env=pk+aa*(env-pk)
                elif ef==1: env=env+(1.0-aa)*(pk-env)
                else: env=aa*env+(1.0-aa)*pk
            cnt=H
        elif cnt>0: cnt-=1
        else:
            if ef==0: env=pk+ar*(env-pk)
            elif ef==1: env=env+(1.0-ar)*(pk-env)
            else: env=ar*env+(1.0-ar)*pk
        out[i]=env
    return out
names=sys.argv[1].split(','); REF={}; DATA={}
for n in names:
    x,y=pair('g0_b0',n); x64=x[:,0].astype(np.float32).astype(np.float64); u=inv(y[:,0]); ok=np.abs(x64)>0.02
    gr=np.full(len(x64),np.nan); gr[ok]=20*np.log10(np.abs(u[ok]/x64[ok])); REF[n]=dips(np.nan_to_num(10**((-30-gr)/20),nan=1.0),ok)[:8]; DATA[n]=(x64,ok)
res=[]
for (cn,(b0,b1,a1)),form,ef,cf in itertools.product(variants().items(),range(4),range(3),range(2)):
    for comb in ['prod','sq']:
        c=np.array([b0*b0,2*b0*b1,b1*b1,2*a1,a1*a1]) if comb=='prod' else np.array([b0**2,b0*b1+b1*b0,b1**2,a1+a1,a1**2])
        hit=0;M0=None
        for n in names:
            x64,ok=DATA[n]; M=dips(det_bq(x64,c,0.8840535,0.999256322,630,form,ef,cf),ok)[:8]; hit+=len(set(M)&set(REF[n])); M0=M0 or M[:4]
        res.append((hit,cn,comb,form,ef,cf,M0))
res.sort(key=lambda t:-t[0]); print('ref',REF[names[0]][:4])
for r in res[:6]: print(r)
