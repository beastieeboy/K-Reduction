import sys,json,math; sys.path.insert(0,str(__import__('pathlib').Path.home()/'K_REDUCTION_BADANIE/repo'))
import numpy as np
from scipy.signal import lfilter
from harness.jst_fit import FX, load
from nulltest.jst_model import JSTParams, JSTModel, _body_f2x2
p0=JSTParams.from_dict(json.load(open(str(__import__('pathlib').Path.home()/'K_REDUCTION_BADANIE/repo/harness/params_default_v9.json'))))
bq=_body_f2x2(p0)
def inv(y): u=np.zeros_like(y); nz=y!=0; yy=y[nz]; u[nz]=(1-np.sqrt(1-np.clip(yy,-1,1)**2))*2/yy; return u
def traces(n,d,s):
    x=load(FX/f'{n}.wav')[:,0].astype(np.float32).astype(np.float64); y=load(f'out/{d}/{n}.wav')[:,0]
    u=lfilter([1,bq[3],bq[4]],[bq[0],bq[1],bq[2]],inv(y))
    ok=np.abs(x)>0.05*np.max(np.abs(x)); eref=np.full(len(x),np.nan); eref[ok]=np.abs(x[ok]/u[ok])*10**(-3/20)   # 1/G_lin * 10^(gain-rmax)
    _,gr=JSTModel(p0.with_(slay=100.0)).process(x[:,None],return_gr=True); e100=10**(-(gr[:,0]+3)/20)
    a=(math.exp(-0.08*s)-math.exp(-8))/(1-math.exp(-8))
    return x,eref,e100,a
if __name__=='__main__':
    for n in ['05_pink','04_multitone','06_level_steps']:
        for s,d in [(10,'ref3/slay_10'),(25,'ref3/slay_25'),(50,'ref3/slay_50')]:
            x,er,e1,a=traces(n,d,s); ok=np.isfinite(er)&(e1<10**(-0.1/20)*1.0)
            h=(er-e1)/a
            # korelacje h z pochodną env i z poziomem
            de=np.r_[0,np.diff(e1)]
            print(f'{n:15s} slay {s:3d}: h median {np.nanmedian(h[ok]):.3f}  p5 {np.nanpercentile(h[ok],5):.3f} p95 {np.nanpercentile(h[ok],95):.3f}  corr(h,e100) {np.corrcoef(h[ok],e1[ok])[0,1]:+.2f}  corr(h,log e100) {np.corrcoef(h[ok],np.log(e1[ok]))[0,1]:+.2f}')
