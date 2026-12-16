"""Dopasowanie detektora na g0_b0: porównanie wzmocnienia PRZED saturatorem (odwrócony saturator), próbka po próbce."""
import sys,json; sys.path.insert(0,str(__import__('pathlib').Path.home()/'K_REDUCTION_BADANIE/repo'))
import numpy as np
from scipy.optimize import least_squares
from harness.jst_fit import pair
from nulltest.jst_model import JSTParams, JSTModel
FXS=sys.argv[2].split(',')
def inv(y): u=np.zeros_like(y); nz=y!=0; yy=y[nz]; u[nz]=(1-np.sqrt(1-yy**2))*2/yy; return u
D=[]
for n in FXS:
    x,y=pair('g0_b0',n); x=x.astype(np.float32).astype(np.float64); u=inv(y)
    ok=np.abs(x)>3e-3; D.append((x,u,ok))
base=JSTParams.from_dict(json.load(open(sys.argv[1]))).with_(gain_db=0.,body_db=0.,use_body_coef=False,sat='none')
names=['tu_db','attack_ms','release_ms','sc_fc','hold_tol_db']
def res(v,hs,rm):
    p=base.with_(**dict(zip(names,v)),hold_samples=hs,rel_mode=rm); out=[]
    for x,u,ok in D:
        m=JSTModel(p).process(x)
        g_ref=20*np.log10(np.abs(u[ok])/np.abs(x[ok])); g_m=20*np.log10(np.abs(m[ok])/np.abs(x[ok]))
        out.append(g_ref-g_m)
    return np.concatenate(out)
best=None
for rm in [1]:
  for hs in [int(h) for h in sys.argv[3].split(',')]:
    x0=[getattr(base,n) for n in names]
    r=least_squares(res,x0,args=(hs,rm),bounds=([-3,0.01,1,20,0],[3,3,200,1000,3]),x_scale='jac',diff_step=1e-6,max_nfev=60)
    e=r.fun; print(f'rel_mode {rm} hold {hs}: RMS {np.sqrt(np.mean(e**2)):.5f} dB max {np.abs(e).max():.4f} dB', dict(zip(names,np.round(r.x,5))),flush=True)
    if best is None or np.sqrt(np.mean(e**2))<best[0]: best=(np.sqrt(np.mean(e**2)),r.x,hs,rm)
p=base.with_(**dict(zip(names,best[1])),hold_samples=best[2],rel_mode=best[3])
json.dump(p.to_dict(),open(sys.argv[4],'w'),indent=1); print('best',best)
