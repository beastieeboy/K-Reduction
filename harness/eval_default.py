import sys,json; sys.path.insert(0,str(__import__('pathlib').Path.home()/'K_REDUCTION_BADANIE/repo'))
import numpy as np
from harness.jst_fit import pair, FX
from nulltest.jst_model import JSTParams, render
from nulltest.compare import compare
def ev(p, names=None, f32=True):
    names = names or sorted(f.stem for f in FX.glob('*.wav'))
    out=[]
    for n in names:
        x,y=pair('default',n)
        xi = x.astype(np.float32).astype(np.float64) if f32 else x
        m=render(p,xi)
        if f32: m=m.astype(np.float32).astype(np.float64)
        r=compare(y,m,name=n,latency=0)
        rel=[c.relative_error_dB for c in r.channels if c.relative_error_dB is not None]
        out.append(dict(n=n,rel=max(rel) if rel else None,maxabs=max(c.max_abs_error for c in r.channels),lvl=r.level,
                        first=min([c.first_divergence for c in r.channels if c.first_divergence is not None],default=None)))
    return out
def summ(o):
    r=np.array([a['rel'] for a in o if a['rel'] is not None and np.isfinite(a['rel'])])
    return dict(median=float(np.median(r)),worst=float(r.max()),best=float(r.min()),maxabs=float(max(a['maxabs'] for a in o)),
                S0=sum(a['lvl']=='S0' for a in o),n=len(o))
if __name__=='__main__':
    p=JSTParams.from_dict(json.load(open(sys.argv[1]))['params'] if 'fit_params' in sys.argv[1] else json.load(open(sys.argv[1])))
    o=ev(p); print(summ(o))
    for a in sorted(o,key=lambda a:-(a['rel'] or -999))[:12]: print(' ',a)
