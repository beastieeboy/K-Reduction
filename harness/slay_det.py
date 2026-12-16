import sys,json,math,itertools; sys.path.insert(0,str(__import__('pathlib').Path.home()/'K_REDUCTION_BADANIE/repo'))
import numpy as np
from numba import njit
from harness.jst_fit import FX, load
from nulltest.jst_model import JSTParams, _body_f2x2, _shelf_coefs
p0=JSTParams.from_dict(json.load(open(str(__import__('pathlib').Path.home()/'K_REDUCTION_BADANIE/repo/harness/params_default_v9.json'))))
AA=math.exp(-1/(p0.attack_ms*1e-3*48000)); AR=math.exp(-1/(p0.release_ms*1e-3*48000)); TOL=10**(-1e-6/20)
@njit(cache=True)
def run(x,sc,bq,a,cmpm,tgt,H,hcm=-1,rt=-1):
    n,ch=x.shape; out=np.zeros_like(x)
    for c in range(ch):
        E=a; cnt=0; x1=x2=y1=y2=0.0
        for i in range(n):
            pk=abs(sc[i,c])
            ref=E if cmpm==0 else E-a
            T=pk+a if tgt==0 else pk
            href=ref if hcm<0 else (E if hcm==0 else E-a)
            RT=T if rt<0 else (pk+a if rt==0 else pk)
            if pk>ref:
                E=T+AA*(E-T); cnt=H
            elif pk>=href*TOL: cnt=H
            elif cnt>0: cnt-=1
            else: E=RT+AR*(E-RT)
            U=-20.0*math.log10(E) if E>0 else 30.0
            U=min(30.0,max(0.0,U)); g=10.0**((27.0-30.0+U)/20.0)
            xin=x[i,c]*g
            ys=bq[0]*xin+bq[1]*x1+bq[2]*x2-bq[3]*y1-bq[4]*y2; x2=x1;x1=xin;y2=y1;y1=ys
            out[i,c]=ys/(1.0+(ys/2.0)*(ys/2.0))
    return out
c=_shelf_coefs('f2',120.0,10**(-6/40),48000.); bq=_body_f2x2(p0)
from scipy.signal import lfilter
def rel(m,y): e=np.sqrt(np.mean((m-y)**2)); return -999 if e==0 else 20*np.log10(e/np.sqrt(np.mean(y**2)))
F=['04_multitone','05_pink','06_level_steps','03b_static_-20dB','03b_static_-60dB']
@njit(cache=True)
def run2(x,sc,bq,a,H,km,ka):
    n,ch=x.shape; out=np.zeros_like(x)
    for c in range(ch):
        env=0.0; cnt=0; x1=x2=y1=y2=0.0
        for i in range(n):
            pk=abs(sc[i,c])
            if pk>env+ka*a:
                env=pk+AA*(env-pk); cnt=H
            elif pk+km*a>=env*TOL: cnt=H
            elif cnt>0: cnt-=1
            else: env=pk+AR*(env-pk)
            E=a+env
            U=-20.0*math.log10(E) if E>0 else 30.0
            U=min(30.0,max(0.0,U)); g=10.0**((27.0-30.0+U)/20.0)
            xin=x[i,c]*g
            ys=bq[0]*xin+bq[1]*x1+bq[2]*x2-bq[3]*y1-bq[4]*y2; x2=x1;x1=xin;y2=y1;y1=ys
            out[i,c]=ys/(1.0+(ys/2.0)*(ys/2.0))
    return out
for s,d in [(99,'slay/s99'),(90,'slay/s90'),(50,'ref3/slay_50'),(25,'ref3/slay_25')]:
    a=(math.exp(-0.08*s)-math.exp(-8))/(1-math.exp(-8))
    for km,ka in [(0,0),(1,0),(1,1),(2,0),(2,1)]:
        r=[]
        for n in F:
            x=load(FX/f'{n}.wav').astype(np.float32).astype(np.float64); y=load(f'out/{d}/{n}.wav')
            sc=lfilter([c[0],c[1]],[1,c[2]],lfilter([c[0],c[1]],[1,c[2]],x,axis=0),axis=0)
            r.append(rel(run2(x,sc,bq,a,630,km,ka).astype(np.float32).astype(np.float64),y))
        print(f'slay {s:3d} restart |sc|+{km}a>=env, atak |sc|>env+{ka}a: '+' '.join(f'{v:7.1f}' for v in r),flush=True)
