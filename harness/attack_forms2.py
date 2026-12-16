import sys,json,math; sys.path.insert(0,str(__import__('pathlib').Path.home()/'K_REDUCTION_BADANIE/repo'))
import numpy as np
from scipy.signal import lfilter
from scipy.optimize import least_squares
from harness.jst_fit import pair
o=json.load(open(str(__import__('pathlib').Path.home()/'K_REDUCTION_BADANIE/out/etap3/onestep.json')))
def inv(y): u=np.zeros_like(y); nz=y!=0; yy=y[nz]; u[nz]=(1-np.sqrt(1-yy**2))*2/yy; return u
D=[]
for n in ['05_pink','05_white','04_sweep_log']:
    x,y=pair('g0_b0',n); x=x[:,0].astype(np.float32).astype(np.float64); u=inv(y[:,0]); ok=np.abs(x)>2e-2
    g=np.full(len(x),np.nan); g[ok]=20*np.log10(np.abs(u[ok]/x[ok]))
    i=np.nonzero(ok[1:]&ok[:-1]&ok[:-1])[0]+1; i=i[(i>3000)]; i=i[ok[i-2]]; d=g[i]-g[i-1]; att=i[d< -1e-4]
    D.append((x,g,att))
def res(v,var):
    z,p,aa,T=v; out=[]
    for x,g,att in D:
        s=lfilter([1,-z],[1,-p],x); L=T-g; env=10**(L/20)
        if var=='base': S=np.abs(s[att]); pred=(1-aa)*S+aa*env[att-1]
        elif var=='delay': S=np.abs(s[att-1]); pred=(1-aa)*S+aa*env[att-1]
        elif var=='rect_then_filter':
            S=lfilter([1,-z],[1,-p],np.abs(x))[att]; pred=(1-aa)*S+aa*env[att-1]
        elif var=='sq': S=s[att]**2; pred=np.sqrt((1-aa)*S+aa*env[att-1]**2)
        elif var=='bilin': S=np.abs(s[att]); Sp=np.abs(s[att-1]); pred=(1-aa)*0.5*(S+Sp)+aa*env[att-1]
        out.append(20*np.log10(np.maximum(pred,1e-12)/env[att]))
    return np.concatenate(out)
for var in ['base','delay','sq','bilin','rect_then_filter']:
    r=least_squares(res,[o['zero'],o['pole'],o['a_att'],o['T']],args=(var,),x_scale='jac')
    e=np.abs(r.fun); print(var,'|e| dB p50 %.2e p90 %.2e p99 %.2e'%tuple(np.percentile(e,[50,90,99])),np.round(r.x,7),flush=True)
