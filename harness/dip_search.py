import sys,json,itertools,math; sys.path.insert(0,str(__import__('pathlib').Path.home()/'K_REDUCTION_BADANIE/repo'))
import numpy as np
from numba import njit
from harness.jst_fit import pair
sys.path.insert(0,str(__import__('pathlib').Path.home()/'K_REDUCTION_BADANIE/skrypty'))
from f32_det import dips, inv
@njit(cache=True)
def det(x, b0, b1, a1, aa, ar, H, form, envform, cmpform):
    n=len(x); env=0.0; cnt=0
    p=np.zeros(8); out=np.zeros(n)
    for i in range(n):
        v=x[i]
        for s in range(2):
            o=4*s
            if form==0:   # DF1
                y=b0*v+b1*p[o]-a1*p[o+1]; p[o]=v; p[o+1]=y
            elif form==1: # DF2: w = x - a1 w1 ; y = b0 w + b1 w1
                w=v-a1*p[o]; y=b0*w+b1*p[o]; p[o]=w
            elif form==2: # TDF2
                y=b0*v+p[o]; p[o]=b1*v-a1*y
            else:         # DF1, inna kolejność sumy
                y=(b0*v-a1*p[o+1])+b1*p[o]; p[o]=v; p[o+1]=y
            v=y
        pk=abs(v)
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
def blt(fc,G,fs=48000.):
    K=math.tan(math.pi*fc/fs); return (1+G*K)/(1+K),(G*K-1)/(1+K),(K-1)/(1+K)
Gs=10**(-3/40)
CO={'blt142.6192':blt(142.6192,10**(-3/20)),'sym120':blt(120/math.sqrt(10**(-3/20)),10**(-3/20)),'sym120_db40':blt(120/10**(-3/40),10**(-3/20))}
o2=json.load(open(str(__import__('pathlib').Path.home()/'K_REDUCTION_BADANIE/out/etap3/onestep2.json')))
ATT={'imp':0.8840535}
REL={'fit':o2['a_rel'],'28ms':math.exp(-1/(0.028*48000))}
x,y=pair('g0_b0','03b_static_-20dB'); x64=x[:,0].astype(np.float32).astype(np.float64); u=inv(y[:,0]); ok=np.abs(x64)>0.02
gr=np.full(len(x64),np.nan); gr[ok]=20*np.log10(np.abs(u[ok]/x64[ok])); R=dips(np.nan_to_num(10**((-30-gr)/20),nan=1.0),ok)[:8]
print('ref',R)
best=[]
for (cn,cc),(rn,ar),form,ef,cf,H in itertools.product(CO.items(),REL.items(),range(4),range(3),range(2),[629,630,631]):
    e=det(x64,cc[0],cc[1],cc[2],0.8840535,ar,H,form,ef,cf); M=dips(e,ok)[:8]
    hit=len(set(M)&set(R)); best.append((hit,cn,rn,form,ef,cf,H,M[:4]))
best.sort(key=lambda t:-t[0])
for b in best[:8]: print(b)
