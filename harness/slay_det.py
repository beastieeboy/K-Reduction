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
F=['04_multitone','05_pink','06_level_steps','03b_static_-20dB','03b_static_-60dB','02_dc_neg','02_dc_pos']
@njit(cache=True)
def run3(x,sc,bq,a,H):
    n,ch=x.shape; out=np.zeros_like(x)
    for c in range(ch):
        env=a; cnt=0; x1=x2=y1=y2=0.0
        for i in range(n):
            pk=abs(sc[i,c]+a)
            if pk>=env*TOL:
                if pk>env: env=pk+AA*(env-pk)
                cnt=H
            elif cnt>0: cnt-=1
            else: env=pk+AR*(env-pk)
            U=-20.0*math.log10(env) if env>0 else 30.0
            U=min(30.0,max(0.0,U)); g=10.0**((27.0-30.0+U)/20.0)
            xin=x[i,c]*g
            ys=bq[0]*xin+bq[1]*x1+bq[2]*x2-bq[3]*y1-bq[4]*y2; x2=x1;x1=xin;y2=y1;y1=ys
            out[i,c]=ys/(1.0+(ys/2.0)*(ys/2.0))
    return out
if __name__=='__main__':
    rows=[(0,'ref3/slay_0'),(10,'ref3/slay_10'),(25,'ref3/slay_25'),(35,'slay/s35'),(50,'ref3/slay_50'),(75,'slay/s75'),(90,'slay/s90'),(99,'slay/s99'),(100,'ref3/default')]
    import os
    K=float(os.environ.get('K','0.08'))
    for s,d in rows:
        a=(math.exp(-K*s)-math.exp(-100*K))/(1-math.exp(-100*K))
        r=[]
        for n in F:
            try: y=load(f'out/{d}/{n}.wav')
            except Exception: r.append(float('nan')); continue
            x=load(FX/f'{n}.wav').astype(np.float32).astype(np.float64)
            sc=lfilter([c[0],c[1]],[1,c[2]],lfilter([c[0],c[1]],[1,c[2]],x,axis=0),axis=0)
            r.append(rel(run3(x,sc,bq,a,630).astype(np.float32).astype(np.float64),y))
        print(f'slay {s:3d} |sc+a|: '+' '.join(f'{v:7.1f}' for v in r),flush=True)
