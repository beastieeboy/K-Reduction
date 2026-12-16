import sys,json,math; sys.path.insert(0,str(__import__('pathlib').Path.home()/'K_REDUCTION_BADANIE/repo'))
import numpy as np
from scipy.signal import lfilter
from scipy.optimize import least_squares
from harness.jst_fit import pair
o=json.load(open(str(__import__('pathlib').Path.home()/'K_REDUCTION_BADANIE/out/etap3/onestep.json')))
def inv(y): u=np.zeros_like(y); nz=y!=0; yy=y[nz]; u[nz]=(1-np.sqrt(1-yy**2))*2/yy; return u
D=[]
for n in ['05_pink','05_white','04_sweep_log','06b_level_steps_noise','09_automation_carrier']:
    x,y=pair('g0_b0',n); x=x[:,0].astype(np.float32).astype(np.float64); u=inv(y[:,0]); ok=np.abs(x)>2e-2
    g=np.full(len(x),np.nan); g[ok]=20*np.log10(np.abs(u[ok]/x[ok]))
    i=np.nonzero(ok[1:]&ok[:-1])[0]+1; i=i[i>3000]; d=g[i]-g[i-1]; att=i[d< -1e-4]; rel=i[d>1e-4]
    D.append((x,g,att,rel))
def res(v):
    z,p,aa,ar,T,k=v; out=[]
    for x,g,att,rel in D:
        sc=np.abs(lfilter([1,-z],[1,-p],x)); env=10**((T-g)/k/20)
        out.append(20*np.log10(((1-aa)*sc[att]+aa*env[att-1])/env[att]))
        out.append(20*np.log10(((1-ar)*sc[rel]+ar*env[rel-1])/env[rel]))
    return np.concatenate(out)
r=least_squares(res,[o['zero'],o['pole'],o['a_att'],o['a_rel'],o['T'],1.0],x_scale='jac')
e=np.abs(r.fun); z,p,aa,ar,T,k=r.x
print('|e| dB p50 %.2e p90 %.2e p99 %.2e'%tuple(np.percentile(e,[50,90,99])))
print('zero %.8f pole %.8f (%.3f Hz) a_att %.7f (%.5f ms) a_rel %.8f (%.4f ms) T %.5f k %.6f'%(z,p,-math.log(p)*48000/2/math.pi,aa,-1/(48*math.log(aa)),ar,-1/(48*math.log(ar)),T,k))
json.dump(dict(zero=z,pole=p,a_att=aa,a_rel=ar,T=T,k=k),open(str(__import__('pathlib').Path.home()/'K_REDUCTION_BADANIE/out/etap3/onestep_k.json'),'w'))
