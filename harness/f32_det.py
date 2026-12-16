"""Detektor w float32 operacja po operacji; warianty formy filtra i aktualizacji obwiedni; porównanie pozycji 'dołków'."""
import sys,json,math,itertools; sys.path.insert(0,str(__import__('pathlib').Path.home()/'K_REDUCTION_BADANIE/repo'))
import numpy as np
from numba import njit
from harness.jst_fit import pair
from nulltest.jst_model import _shelf_coefs
F=np.float32
def inv(y): u=np.zeros_like(y); nz=y!=0; yy=y[nz]; u[nz]=(1-np.sqrt(1-yy**2))*2/yy; return u
@njit(cache=True)
def det(x, b0, b1, a1, aa, ar, H, scform, envform, cmpform):
    n=len(x); env=np.float32(0.0); cnt=0
    s1x1=np.float32(0); s1y1=np.float32(0); s2x1=np.float32(0); s2y1=np.float32(0); z1=np.float32(0); z2=np.float32(0)
    out=np.zeros(n,np.float32); one=np.float32(1.0)
    for i in range(n):
        xi=x[i]
        if scform==0:   # DF1, każda operacja w f32
            v=np.float32(np.float32(b0*xi)+np.float32(b1*s1x1)); v=np.float32(v-np.float32(a1*s1y1)); s1x1=xi; s1y1=v
            w=np.float32(np.float32(b0*v)+np.float32(b1*s2x1)); w=np.float32(w-np.float32(a1*s2y1)); s2x1=v; s2y1=w
        elif scform==1: # TDF2 (1. rząd): y = b0 x + z ; z = b1 x - a1 y
            v=np.float32(b0*xi+z1); z1=np.float32(np.float32(b1*xi)-np.float32(a1*v))
            w=np.float32(b0*v+z2); z2=np.float32(np.float32(b1*v)-np.float32(a1*w))
        else:           # DF1 z akumulacją w f64, zaokrąglenie na wyjściu
            v=np.float32(np.float64(b0)*xi+np.float64(b1)*s1x1-np.float64(a1)*s1y1); s1x1=xi; s1y1=v
            w=np.float32(np.float64(b0)*v+np.float64(b1)*s2x1-np.float64(a1)*s2y1); s2x1=v; s2y1=w
        pk=abs(w)
        c = (pk>=env) if cmpform==0 else (pk>env)
        if c:
            if pk>env:
                if envform==0: env=np.float32(pk+np.float32(aa*np.float32(env-pk)))
                elif envform==1: env=np.float32(env+np.float32(np.float32(one-aa)*np.float32(pk-env)))
                else: env=np.float32(np.float32(aa*env)+np.float32(np.float32(one-aa)*pk))
            cnt=H
        elif cnt>0: cnt-=1
        else:
            if envform==0: env=np.float32(pk+np.float32(ar*np.float32(env-pk)))
            elif envform==1: env=np.float32(env+np.float32(np.float32(one-ar)*np.float32(pk-env)))
            else: env=np.float32(np.float32(ar*env)+np.float32(np.float32(one-ar)*pk))
        out[i]=env
    return out
def dips(env, ok):
    g=-30-20*np.log10(np.maximum(env.astype(np.float64),1e-12))
    v=np.nonzero(ok)[0]; v=v[v>3000]; d=np.diff(g[v]); rs=v[1:][d>1e-5]
    return [int(r) for k,r in enumerate(rs) if k==0 or r-rs[k-1]>200]
if __name__=='__main__':
    o2=json.load(open(str(__import__('pathlib').Path.home()/'K_REDUCTION_BADANIE/out/etap3/onestep2.json')))
    c=_shelf_coefs('blt',142.6192,10**(-3/20),48000.)
    b0,b1,a1=F(c[0]),F(c[1]),F(c[2]); aa=F(0.8840535); ar=F(o2['a_rel'])
    for n in ['03b_static_-20dB']:
        x,y=pair('g0_b0',n); x32=x[:,0].astype(np.float32); u=inv(y[:,0]); ok=np.abs(x32)>0.02
        gr=np.full(len(x32),np.nan); gr[ok]=20*np.log10(np.abs(u[ok]/x32[ok])); envr=10**((-30-gr)/20)
        R=dips(np.nan_to_num(envr,nan=1.0),ok); print(n,'ref',R[:8])
        for sf,ef,cf in itertools.product([0,1,2],[0,1,2],[0,1]):
            e=det(x32,b0,b1,a1,aa,ar,630,sf,ef,cf); M=dips(e,ok)
            print(f' sc{sf} env{ef} cmp{cf}: {M[:8]}  maxdiff_dB {np.nanmax(np.abs(20*np.log10(e[ok][3000:]/envr[ok][3000:]))):.2e}')
