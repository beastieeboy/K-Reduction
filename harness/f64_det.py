import sys,json,itertools; sys.path.insert(0,str(__import__('pathlib').Path.home()/'K_REDUCTION_BADANIE/repo'))
import numpy as np
from numba import njit
from harness.jst_fit import pair
from nulltest.jst_model import _shelf_coefs
sys.path.insert(0,str(__import__('pathlib').Path.home()/'K_REDUCTION_BADANIE/skrypty'))
from f32_det import dips, inv
@njit(cache=True)
def det(x, b0, b1, a1, aa, ar, H, sc32, envform, cmpform, xin32):
    n=len(x); env=0.0; cnt=0; s1x1=0.0; s1y1=0.0; s2x1=0.0; s2y1=0.0
    out=np.zeros(n)
    for i in range(n):
        xi=x[i]
        v=b0*xi+b1*s1x1-a1*s1y1
        if sc32: v=float(np.float32(v))
        s1x1=xi; s1y1=v
        w=b0*v+b1*s2x1-a1*s2y1
        if sc32: w=float(np.float32(w))
        s2x1=v; s2y1=w
        pk=abs(w)
        c=(pk>=env) if cmpform==0 else (pk>env)
        if c:
            if pk>env:
                if envform==0: env=pk+aa*(env-pk)
                elif envform==1: env=env+(1.0-aa)*(pk-env)
                else: env=aa*env+(1.0-aa)*pk
            cnt=H
        elif cnt>0: cnt-=1
        else:
            if envform==0: env=pk+ar*(env-pk)
            elif envform==1: env=env+(1.0-ar)*(pk-env)
            else: env=ar*env+(1.0-ar)*pk
        out[i]=env
    return out
o2=json.load(open(str(__import__('pathlib').Path.home()/'K_REDUCTION_BADANIE/out/etap3/onestep2.json')))
c=_shelf_coefs('blt',142.6192,10**(-3/20),48000.)
for n in sys.argv[1].split(','):
    x,y=pair('g0_b0',n); x64=x[:,0].astype(np.float32).astype(np.float64); u=inv(y[:,0]); ok=np.abs(x64)>0.02
    gr=np.full(len(x64),np.nan); gr[ok]=20*np.log10(np.abs(u[ok]/x64[ok])); envr=10**((-30-gr)/20)
    R=dips(np.nan_to_num(envr,nan=1.0),ok); print(n,'ref',R[:6])
    for coef32 in [False,True]:
        cc=[float(np.float32(v)) for v in c] if coef32 else list(c)
        aa=float(np.float32(0.8840535)) if coef32 else 0.8840535; ar=float(np.float32(o2['a_rel'])) if coef32 else o2['a_rel']
        for sc32,ef,cf in itertools.product([0,1],[0,1,2],[0,1]):
            e=det(x64,cc[0],cc[1],cc[2],aa,ar,630,sc32,ef,cf,0); M=dips(e,ok)
            hit=len(set(M[:6])&set(R[:6]))
            print(f' coef32 {int(coef32)} sc32 {sc32} env{ef} cmp{cf}: {M[:6]} hit {hit}')
