import sys,math,itertools,json; sys.path.insert(0,str(__import__('pathlib').Path.home()/'K_REDUCTION_BADANIE/repo'))
import numpy as np
from numba import njit
from harness.jst_fit import pair
f32=np.float32
fs=48000.
def shelf(fc,g):
    K=math.tan(math.pi*fc/fs); r=math.sqrt(g); d=1+K/r; return ((1+r*K)/d,(r*K-1)/d,(K/r-1)/d)
SC=shelf(120.0,10**(-6/40)); BD=shelf(320.0,10**(-3.5/40))
AA=math.exp(-1/(0.16905000420255203e-3*fs)); AR=math.exp(-1/(28.003487187606037e-3*fs)); TOL=10**(-1e-6/20)
@njit(inline='always')
def R(v,f): return np.float32(v) if f else v
@njit(cache=True)
def sim(x,sc,bd,aa,ar,tol,fsc,fenv,fg,gform,fbody,bform,fsat,sform,a):
    n=len(x); out=np.zeros(n,dtype=np.float32)
    s1x=s1y=s2x=s2y=0.0; env=a; hold=630 if a>0 else 0
    b1x=b1y=b2x=b2y=0.0; q1=q2=r1=r2=0.0
    for i in range(n):
        xi=float(x[i])
        v=R(R(sc[0]*xi,fsc)+R(sc[1]*s1x,fsc)-R(sc[2]*s1y,fsc),fsc); s1x=xi; s1y=v
        v2=R(R(sc[0]*v,fsc)+R(sc[1]*s2x,fsc)-R(sc[2]*s2y,fsc),fsc); s2x=v; s2y=v2
        pk=R(abs(R(v2+a,fsc)),fsc)
        if pk>=env*tol:
            if pk>env: env=R(pk+R(aa*R(env-pk,fenv),fenv),fenv)
            hold=630
        elif hold>0: hold-=1
        else: env=R(pk+R(ar*R(env-pk,fenv),fenv),fenv)
        # gain
        if gform==0:
            U=-20.0*math.log10(env) if env>0 else 30.0
            U=min(30.0,max(0.0,U)); g=R(10.0**((27.0-30.0+U)/20.0),fg)
        elif gform==1:
            gl=1.0/env if env>0 else 1e9
            gl=min(10.0**1.5,max(1.0,gl)); g=R(gl*10.0**(-3.0/20.0),fg)
        else:
            U=-20.0*math.log10(env) if env>0 else 30.0
            U=min(30.0,max(0.0,U)); g=R(math.pow(10.0,(U-3.0)*0.05),fg)
        xin=R(xi*g,fbody)
        if bform==0:  # biquad z iloczynu sekcji
            b0=bd[0]*bd[0]; b1=2.0*bd[0]*bd[1]; b2=bd[1]*bd[1]; a1=2.0*bd[2]; a2=bd[2]*bd[2]
            ys=R(b0*xin+b1*b1x+b2*b2x-a1*b1y-a2*b2y,fbody); b2x=b1x; b1x=xin; b2y=b1y; b1y=ys
        else:         # kaskada dwóch sekcji 1. rzędu DF1
            u1=R(R(bd[0]*xin,fbody)+R(bd[1]*q1,fbody)-R(bd[2]*r1,fbody),fbody); q1=xin; r1=u1
            ys=R(R(bd[0]*u1,fbody)+R(bd[1]*q2,fbody)-R(bd[2]*r2,fbody),fbody); q2=u1; r2=ys
        if sform==0: y=ys/(1.0+(ys/2.0)*(ys/2.0))
        elif sform==1: y=ys/(1.0+0.25*ys*ys)
        else: y=4.0*ys/(4.0+ys*ys)
        out[i]=np.float32(R(y,fsat))
    return out
if __name__=='__main__':
    names=sys.argv[1].split(','); cfg=sys.argv[2] if len(sys.argv)>2 else 'default'
    D=[]
    for n in names:
        x,y=pair(cfg,n); D.append((x[:,0].astype(np.float32),y[:,0].astype(np.float32)))
    sc=np.array(SC); bd=np.array(BD); res=[]
    for fsc,fenv,fg,gform,fbody,bform,fsat,sform in itertools.product([0,1],[0,1],[0,1],[0,1,2],[0,1],[0,1],[0,1],[0,1,2]):
        tot=0; N=0
        for x,y in D:
            o=sim(x,sc,bd,AA,AR,TOL,fsc,fenv,fg,gform,fbody,bform,fsat,sform,0.0); tot+=int(np.sum(o==y)); N+=len(y)
        res.append((tot/N,dict(fsc=fsc,fenv=fenv,fg=fg,gform=gform,fbody=fbody,bform=bform,fsat=fsat,sform=sform)))
    res.sort(key=lambda t:-t[0])
    for r in res[:12]: print(f'{100*r[0]:.3f}%',r[1])
