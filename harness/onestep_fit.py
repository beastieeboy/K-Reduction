"""Stałe detektora z predykcji jednokrokowej obwiedni referencji (g0_b0, odwrócony saturator)."""
import sys,json,math; sys.path.insert(0,str(__import__('pathlib').Path.home()/'K_REDUCTION_BADANIE/repo'))
import numpy as np
from scipy.signal import lfilter
from scipy.optimize import least_squares
from harness.jst_fit import pair
def inv(y): u=np.zeros_like(y); nz=y!=0; yy=y[nz]; u[nz]=(1-np.sqrt(1-yy**2))*2/yy; return u
D=[]
for n in ['05_pink','05_white','04_sweep_log','06b_level_steps_noise','09_automation_carrier','04_multitone','07_burst_20ms','06_level_steps']:
    x,y=pair('g0_b0',n); x=x[:,0].astype(np.float32).astype(np.float64); u=inv(y[:,0]); ok=np.abs(x)>2e-2
    g=np.full(len(x),np.nan); g[ok]=20*np.log10(np.abs(u[ok]/x[ok]))
    i=np.nonzero(ok[1:]&ok[:-1])[0]+1; i=i[i>2000]
    d=g[i]-g[i-1]; att=i[d< -2e-5]; rel=i[d>2e-5]
    D.append((n,x,g,att,rel))
def res(v):
    p,z,aa,ar,T=v; out=[]
    for n,x,g,att,rel in D:
        sc=np.abs(lfilter([1,-z],[1,-p],x)); env=10**((T-g)/20)
        out.append(20*np.log10(((1-aa)*sc[att]+aa*env[att-1])/env[att]))
        out.append(20*np.log10(((1-ar)*sc[rel]+ar*env[rel-1])/env[rel]))
    return np.concatenate(out)
v0=[0.97795,0.98895,0.8839,1-7.45e-4,-30.05]
r=least_squares(res,v0,x_scale='jac',loss='soft_l1',f_scale=0.01)
p,z,aa,ar,T=r.x; e=r.fun
print('rms %.5f dB, median|e| %.2e, p99 %.4f'%(np.sqrt(np.mean(e**2)),np.median(np.abs(e)),np.percentile(np.abs(e),99)))
print('pole %.8f (%.3f Hz) zero %.8f (%.3f Hz) ratio %.5f'%(p,-math.log(p)*48000/2/math.pi,z,-math.log(z)*48000/2/math.pi,math.log(z)/math.log(p)))
print('a_att %.7f -> attack_ms %.5f ; a_rel %.8f -> release_ms %.4f ; T %.5f'%(aa,-1/(48*math.log(aa)),ar,-1/(48*math.log(ar)),T))
json.dump(dict(pole=p,zero=z,a_att=aa,a_rel=ar,T=T),open(str(__import__('pathlib').Path.home()/'K_REDUCTION_BADANIE/out/etap3/onestep.json'),'w'))
