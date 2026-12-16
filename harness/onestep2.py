import sys,json,math; sys.path.insert(0,str(__import__('pathlib').Path.home()/'K_REDUCTION_BADANIE/repo'))
import numpy as np
from scipy.signal import lfilter
from scipy.optimize import least_squares
from harness.jst_fit import pair
from nulltest.jst_model import _shelf_coefs
B=__import__('pathlib').Path.home()/'K_REDUCTION_BADANIE'
def inv(y): u=np.zeros_like(y); nz=y!=0; yy=y[nz]; u[nz]=(1-np.sqrt(1-yy**2))*2/yy; return u
FC=float(sys.argv[1]) if len(sys.argv)>1 else 142.6192; T=-30.0
c=_shelf_coefs('blt',FC,10**(-3/20),48000.)
def scf(x): return np.abs(lfilter([c[0],c[1]],[1,c[2]],lfilter([c[0],c[1]],[1,c[2]],x)))
# impuls
x,y=pair('g0_b0','01_impulse_1s'); yy=float(y[48000,0]); u=(1-math.sqrt(1-yy*yy))*2/yy; g1=20*math.log10(u/float(x[48000,0]))
env1=10**((T-g1)/20); print('impuls: 1-a = %.7f -> a %.7f'%(env1/c[0]**2,1-env1/c[0]**2))
D=[]
for n in ['05_pink','05_white','04_sweep_log','06b_level_steps_noise','09_automation_carrier']:
    x,y=pair('g0_b0',n); x=x[:,0].astype(np.float32).astype(np.float64); u=inv(y[:,0]); ok=np.abs(x)>2e-2
    g=np.full(len(x),np.nan); g[ok]=20*np.log10(np.abs(u[ok]/x[ok])); env=10**((T-g)/20); s=scf(x)
    i=np.nonzero(ok[1:]&ok[:-1])[0]+1; i=i[i>3000]; d=g[i]-g[i-1]
    D.append((n,s,env,i[d< -1e-5],i[d>1e-5]))
def res(v,which):
    aa,ar=v; out=[]
    for n,s,env,att,rel in D:
        if which in ('a','b'): out.append(20*np.log10(((1-aa)*s[att]+aa*env[att-1])/env[att]))
        if which in ('r','b'): out.append(20*np.log10(((1-ar)*s[rel]+ar*env[rel-1])/env[rel]))
    return np.concatenate(out)
r=least_squares(res,[0.884,0.99925],args=('b',),x_scale='jac'); aa,ar=r.x
for w in 'ar': e=np.abs(res(r.x,w)); print(w,'|e| dB p50 %.2e p90 %.2e p99 %.2e max %.2e'%tuple(list(np.percentile(e,[50,90,99]))+[e.max()]))
print('a_att %.8f (attack_ms %.6f)  a_rel %.9f (release_ms %.5f)'%(aa,-1/(48*math.log(aa)),ar,-1/(48*math.log(ar))))
json.dump(dict(fc=FC,a_att=aa,a_rel=ar),open(B/'out/etap3/onestep2.json','w'))
