import sys,math,itertools,json; sys.path.insert(0,str(__import__('pathlib').Path.home()/'K_REDUCTION_BADANIE/repo'))
import numpy as np
from numba import njit
from harness.jst_fit import pair
fs=48000.
def coefs(fc,gdb,rv,kv,dv):
    K=math.tan(math.pi*fc/fs) if kv==0 else math.tan(math.pi*(fc/fs))
    r=math.sqrt(10**(gdb/20)) if rv==0 else 10**(gdb/40)
    d=1+K/r
    if dv==0: return ((1+r*K)/d,(r*K-1)/d,(K/r-1)/d)
    if dv==1: i=1/d; return ((1+r*K)*i,(r*K-1)*i,(K/r-1)*i)
    # dv 2: mnożenie licznika i mianownika przez r
    d2=r+K; return ((r+r*r*K)/d2,(r*r*K-r)/d2,(K-r)/d2)
AA=math.exp(-1/(0.16905000420255203e-3*fs)); AR=math.exp(-1/(28.003487187606037e-3*fs)); TOL=10**(-1e-6/20)
@njit(cache=True)
def sc_run(x,b0,b1,a1,form,f32):
    n=len(x); o=np.empty(n)
    x1=0.;y1=0.;s=0.;w1=0.;X1=0.;Y1=0.;S=0.;W1=0.
    B0=b0*b0;B1=2*b0*b1;B2=b1*b1;A1=2*a1;A2=a1*a1; x2=0.;y2=0.;sA=0.;sB=0.;w2=0.
    for i in range(n):
        xi=x[i]
        if form<5:
            v=xi
            for sec in range(2):
                p1 = x1 if sec==0 else X1; q1 = y1 if sec==0 else Y1; ss = s if sec==0 else S; ww = w1 if sec==0 else W1
                if form==0: out=b0*v+b1*p1-a1*q1
                elif form==1: out=b0*v+(b1*p1-a1*q1)
                elif form==2: out=(b0*v-a1*q1)+b1*p1
                elif form==3: out=b0*v+ss; ss=b1*v-a1*out
                else:
                    w=v-a1*ww; out=b0*w+b1*ww; ww=w
                if f32: out=np.float32(out); ss=np.float32(ss); ww=np.float32(ww)
                if sec==0: x1=v; y1=out; s=ss; w1=ww
                else: X1=v; Y1=out; S=ss; W1=ww
                v=out
            o[i]=v
        elif form==5:
            v=B0*xi+B1*x1+B2*x2-A1*y1-A2*y2; x2=x1;x1=xi;y2=y1;y1=v; o[i]=v
        elif form==6:
            v=B0*xi+sA; sA=B1*xi-A1*v+sB; sB=B2*xi-A2*v; o[i]=v
        else:
            w=xi-A1*w1-A2*w2; v=B0*w+B1*w1+B2*w2; w2=w1; w1=w; o[i]=v
    return o
@njit(cache=True)
def env_run(sc,a,aa,ar,ef,hr,tol,hold_n,f32):
    n=len(sc); g=np.empty(n); env=a; hold=hold_n if a>0 else 0
    for i in range(n):
        pk=abs(sc[i]+a)
        if hr==0: c= pk>=env
        elif hr==1: c= pk>env
        else: c= pk>=env*tol
        if c:
            if pk>env:
                if ef==0: env=pk+aa*(env-pk)
                elif ef==1: env=aa*env+(1-aa)*pk
                else: env=env+(1-aa)*(pk-env)
            hold=hold_n
        elif hold>0: hold-=1
        else:
            if ef==0: env=pk+ar*(env-pk)
            elif ef==1: env=ar*env+(1-ar)*pk
            else: env=env+(1-ar)*(pk-env)
        if f32: env=float(np.float32(env))
        g[i]=env
    return g
def gain_from_env(env,G=27.):
    U=np.clip(-20*np.log10(np.maximum(env,1e-300)),0,30); return 10**((G-30+U)/20)
if __name__=='__main__':
    F=sys.argv[1].split(','); cfg=sys.argv[2] if len(sys.argv)>2 else 'default'; a=float(sys.argv[3]) if len(sys.argv)>3 else 0.0
    sys.path.insert(0,str(__import__('pathlib').Path.home()/'K_REDUCTION_BADANIE/skrypty')); from slay_dyn import bq, inv
    from scipy.signal import lfilter
    D=[]
    for n in F:
        x,y=pair(cfg,n); x=x[:,0].astype(np.float32).astype(np.float64); y=y[:,0]
        u=lfilter([1,bq[3],bq[4]],[bq[0],bq[1],bq[2]],inv(y)); ok=np.abs(x)>0.05; ok[:3000]=False
        D.append((x,u,ok))
    res=[]
    for rv,kv,dv,form,ef,hr,fs32,fe32,cf in itertools.product([0],[0],[0,1],[0,1,3,4],[0,1],[0,1,2],[1],[0,1],[0,1]):
        b0,b1,a1=coefs(120.0,-3.0,rv,kv,dv); tot=0.
        if cf: b0,b1,a1=[float(np.float32(c)) for c in (b0,b1,a1)]
        for x,u,ok in D:
            sc=sc_run(x,b0,b1,a1,form,fs32); env=env_run(sc,a,AA,AR,ef,hr,TOL,630,fe32); gl=gain_from_env(env)
            e=(x*gl)[ok]-u[ok]; tot+=np.sqrt(np.mean(e**2))/np.sqrt(np.mean(u[ok]**2))
        res.append((tot/len(D),dict(dv=dv,form=form,ef=ef,hr=hr,fe32=fe32,cf=cf)))
    res.sort(key=lambda t:t[0])
    for r in res[:15]: print(f'{20*np.log10(r[0]):7.1f} dB',r[1])
    print('...najgorsze', f'{20*np.log10(res[-1][0]):7.1f}')
