import sys,json; sys.path.insert(0,str(__import__('pathlib').Path.home()/'K_REDUCTION_BADANIE/repo'))
import numpy as np
from harness.jst_fit import pair
from nulltest.jst_model import JSTParams, JSTModel
def inv(y): u=np.zeros_like(y); nz=y!=0; yy=y[nz]; u[nz]=(1-np.sqrt(1-yy**2))*2/yy; return u
FX=['06_level_steps','07_burst_20ms','05_white','06b_level_steps_noise','04_sweep_log','03_sine_1kHz_-6dB' ]
D=[]
for n in FX:
    try: x,y=pair('g0_b0',n)
    except Exception: continue
    x=x.astype(np.float32).astype(np.float64); u=inv(y); D.append((n,x,u,np.abs(x)>3e-3))
base=JSTParams.from_dict(json.load(open(sys.argv[1]))).with_(gain_db=0.,body_db=0.,use_body_coef=False,sat='none',det_mode=1,rel_mode=1,f32_det=bool(int(sys.argv[2])))
for hs in [int(v) for v in sys.argv[3].split(',')]:
  for tol in [float(v) for v in sys.argv[4].split(',')]:
    p=base.with_(hold_samples=hs,hold_tol_db=tol); row=[]
    for n,x,u,ok in D:
        m=JSTModel(p).process(x); e=20*np.log10(np.abs(u[ok])/np.abs(m[ok])); row.append(np.sqrt(np.mean(e**2)))
    print(hs,tol,' '.join(f'{v:.4f}' for v in row),flush=True)
print([d[0] for d in D])
