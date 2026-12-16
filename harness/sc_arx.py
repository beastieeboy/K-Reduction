import sys,json,math; sys.path.insert(0,str(__import__('pathlib').Path.home()/'K_REDUCTION_BADANIE/repo'))
import numpy as np
from scipy.signal import lfilter
from scipy.optimize import least_squares
from harness.jst_fit import pair
B=__import__('pathlib').Path.home()/'K_REDUCTION_BADANIE'
def inv(y): u=np.zeros_like(y); nz=y!=0; yy=y[nz]; u[nz]=(1-np.sqrt(1-yy**2))*2/yy; return u
D=[]
for n in ['05_pink','05_white','04_sweep_log','06b_level_steps_noise','09_automation_carrier','04_multitone']:
    x,y=pair('g0_b0',n); x=x[:,0].astype(np.float32).astype(np.float64); u=inv(y[:,0]); ok=np.abs(x)>2e-2
    g=np.full(len(x),np.nan); g[ok]=20*np.log10(np.abs(u[ok]/x[ok]))
    i=np.nonzero(ok[1:]&ok[:-1])[0]+1; i=i[i>3000]; d=g[i]-g[i-1]; att=i[d< -1e-4]
    D.append((n,x,g,att))
z,p=0.9889652,0.9779825
# 1) a, T z dużych przekroczeń
MASK={}
def r1(v):
    aa,T=v; out=[]
    for n,x,g,att in D:
        s=np.abs(lfilter([1,-z],[1,-p],x)); env=10**((T-g)/20)
        if n not in MASK: MASK[n]=(s[att]/env[att-1])>1.1
        m=MASK[n]
        out.append(20*np.log10(((1-aa)*s[att][m]+aa*env[att-1][m])/env[att][m]))
    return np.concatenate(out)
for it in range(3):
    MASK.clear()
    r=least_squares(r1,[0.884,-29.96],x_scale='jac'); aa,T=r.x
    # 2) odzysk sc i ARX
    rows1=[];rows2=[];tg=[]
    for n,x,g,att in D:
        env=10**((T-g)/20); scr=env[att-1]+(env[att]-env[att-1])/(1-aa)
        sgn=np.sign(lfilter([1,-z],[1,-p],x)[att])
        # ARX rząd 1 w postaci równania błędu wyjścia: sc = b0 x + b1 x1 + p * sc_prev  (sc_prev nieznane -> filtrujemy x)
        rows1.append((x,att,scr*sgn))
    def r2(v):
        b0,zz,pp=v; out=[]
        for x,att,t in rows1:
            s=b0*lfilter([1,-zz],[1,-pp],x); out.append((s[att]-t)/np.abs(t))
        return np.concatenate(out)
    q=least_squares(r2,[1.0,z,p],x_scale='jac'); b0,z,p=q.x; e=np.abs(q.fun)
    T=T+20*math.log10(b0)  # wchłoń skalę do progu
    print(f'it{it}: a {aa:.7f} (1-a {1-aa:.6f}) T {T:.5f} | zero {z:.8f} pole {p:.8f} ({-math.log(p)*48000/2/math.pi:.3f} Hz) b0 {b0:.6f} | rel err p50 {np.median(e):.2e} p90 {np.percentile(e,90):.2e} p99 {np.percentile(e,99):.2e}',flush=True)
json.dump(dict(a_att=aa,T=T,zero=z,pole=p),open(B/'out/etap3/sc_arx1.json','w'))
