import sys,json,math; sys.path.insert(0,str(__import__('pathlib').Path.home()/'K_REDUCTION_BADANIE/repo'))
import numpy as np
from scipy.signal import lfilter
from scipy.optimize import least_squares
from harness.jst_fit import pair
o=json.load(open(str(__import__('pathlib').Path.home()/'K_REDUCTION_BADANIE/out/etap3/onestep.json')))
def inv(y): u=np.zeros_like(y); nz=y!=0; yy=y[nz]; u[nz]=(1-np.sqrt(1-yy**2))*2/yy; return u
D=[]
for n in ['05_pink','05_white','04_sweep_log','06b_level_steps_noise']:
    x,y=pair('g0_b0',n); x=x[:,0].astype(np.float32).astype(np.float64); u=inv(y[:,0]); ok=np.abs(x)>2e-2
    g=np.full(len(x),np.nan); g[ok]=20*np.log10(np.abs(u[ok]/x[ok]))
    i=np.nonzero(ok[1:]&ok[:-1])[0]+1; i=i[i>3000]; d=g[i]-g[i-1]; att=i[d< -1e-4]
    D.append((x,g,att))
def sc(x,v,casc):
    if casc: z1,p1,z2,p2=v; return np.abs(lfilter([1,-z2],[1,-p2],lfilter([1,-z1],[1,-p1],x)))
    z,p=v; return np.abs(lfilter([1,-z],[1,-p],x))
def res(v,casc):
    aa,T=v[-2],v[-1]; out=[]
    for x,g,att in D:
        s=sc(x,v[:-2],casc); env=10**((T-g)/20)
        out.append(20*np.log10(((1-aa)*s[att]+aa*env[att-1])/env[att]))
    return np.concatenate(out)
for casc,v0 in [(False,[o['zero'],o['pole']]),(True,[0.9844,0.978,0.9844,0.978]),(True,[0.99,0.98,0.97,0.96])]:
    r=least_squares(res,v0+[o['a_att'],o['T']],args=(casc,),x_scale='jac',max_nfev=200)
    e=np.abs(r.fun); print('casc' if casc else 'single','|e| dB p50 %.2e p90 %.2e p99 %.2e'%tuple(np.percentile(e,[50,90,99])),np.round(r.x,7),flush=True)
    if casc: json.dump(r.x.tolist(),open(str(__import__('pathlib').Path.home()/'K_REDUCTION_BADANIE/out/etap3/sc_casc.json'),'w'))
