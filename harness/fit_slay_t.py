import sys,json; sys.path.insert(0,str(__import__('pathlib').Path.home()/'K_REDUCTION_BADANIE/repo'))
import numpy as np
from scipy.optimize import least_squares
from harness.jst_fit import FX, load
from nulltest.jst_model import JSTParams, render
p0=JSTParams.from_dict(json.load(open(str(__import__('pathlib').Path.home()/'K_REDUCTION_BADANIE/repo/harness/params_default_v8.json')))).with_(slay_law=1)
s=float(sys.argv[1]); d=sys.argv[2]
F=['06_level_steps','05_pink','04_multitone']
D=[(load(FX/f'{n}.wav').astype(np.float32).astype(np.float64),load(f'out/{d}/{n}.wav')) for n in F]
def res(v):
    p=p0.with_(slay=s,attack_ms=v[0],release_ms=v[1],hold_samples=int(round(v[2])))
    return np.concatenate([((render(p,x)-y)/np.sqrt(np.mean(y**2)))[::7].ravel() for x,y in D])
def rel(v): r=res(v); return 10*np.log10(np.mean(r**2))
best=None
for H in [0,100,300,630,1000]:
    r=least_squares(lambda v: res([v[0],v[1],H]),[0.169,28.0],bounds=([0.01,1],[50,500]),x_scale=[0.1,5],diff_step=1e-3,max_nfev=60)
    q=rel([*r.x,H]); print(f'slay {s} hold {H}: att {r.x[0]:.4f} ms rel {r.x[1]:.3f} ms -> {q:.1f} dB',flush=True)
    if best is None or q<best[0]: best=(q,*r.x,H)
print('BEST',best)
