import sys,json,math; sys.path.insert(0,str(__import__('pathlib').Path.home()/'K_REDUCTION_BADANIE/repo'))
import numpy as np
from scipy.signal import lfilter
from scipy.optimize import least_squares
from harness.jst_fit import pair
o=json.load(open(str(__import__('pathlib').Path.home()/'K_REDUCTION_BADANIE/out/etap3/onestep.json')))
def inv(y): u=np.zeros_like(y); nz=y!=0; yy=y[nz]; u[nz]=(1-np.sqrt(1-yy**2))*2/yy; return u
D=[]
for n in ['05_pink','05_white','06b_level_steps_noise','04_sweep_log']:
    x,y=pair('g0_b0',n); x=x[:,0].astype(np.float32).astype(np.float64); u=inv(y[:,0]); ok=np.abs(x)>2e-2
    g=np.full(len(x),np.nan); g[ok]=20*np.log10(np.abs(u[ok]/x[ok]))
    i=np.nonzero(ok[1:]&ok[:-1])[0]+1; i=i[i>3000]; d=g[i]-g[i-1]; att=i[d< -1e-4]
    D.append((x,g,att))
def sc_of(x,v,form):
    if form=='iir1': return np.abs(lfilter([1,-v[0]],[1,-v[1]],x))
    if form=='iir2': return np.abs(lfilter([1,v[0],v[1]],[1,v[2],v[3]],x))
def res(v,form,dom,npar):
    aa,T=v[-2],v[-1]; out=[]
    for x,g,att in D:
        sc=sc_of(x,v[:npar],form); L=T-g
        if dom=='lin':
            env=10**(L/20); pred=(1-aa)*sc[att]+aa*env[att-1]; out.append(20*np.log10(pred/env[att]))
        else:
            Ls=20*np.log10(np.maximum(sc[att],1e-12)); pred=(1-aa)*Ls+aa*L[att-1]; out.append(pred-L[att])
    return np.concatenate(out)
for form,v0 in [('iir1',[o['zero'],o['pole']]),('iir2',[-o['zero'],0.0,-o['pole'],0.0])]:
    for dom in ['lin','db']:
        npar=len(v0)
        r=least_squares(res,v0+[o['a_att'],o['T']],args=(form,dom,npar),x_scale='jac')
        e=np.abs(r.fun); print(form,dom,'|e| dB p50 %.2e p90 %.2e p99 %.2e'%tuple(np.percentile(e,[50,90,99])),np.round(r.x,7),flush=True)
