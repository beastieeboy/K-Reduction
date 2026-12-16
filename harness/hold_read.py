import sys,json; sys.path.insert(0,str(__import__('pathlib').Path.home()/'K_REDUCTION_BADANIE/repo')); sys.path.insert(0,str(__import__('pathlib').Path.home()/'K_REDUCTION_BADANIE/skrypty'))
import numpy as np, soundfile as sf
from scipy.signal import lfilter, find_peaks
from slay_dyn import bq, inv
def onsets(xf,yf,meta,thr=1e-6):
    x=sf.read(xf,always_2d=True)[0][:,0].astype(np.float32).astype(np.float64); y=sf.read(yf,always_2d=True)[0][:,0]
    u=lfilter([1,bq[3],bq[4]],[bq[0],bq[1],bq[2]],inv(y)); m=json.load(open(meta)); res=[]
    for d,t0 in zip(m['deltas'],m['marks']):
        pk,_=find_peaks(x[t0-2000:t0+23000]); pk=pk+t0-2000
        g=20*np.log10(np.abs(u[pk]/x[pk])); base=np.median(g[(pk>t0-1000)&(pk<t0-10)])
        ch=pk[(pk>t0+48)&(np.abs(g-base)>thr*20)]
        res.append(int(ch[0]-t0) if len(ch) else None)
    return m['deltas'],res
if __name__=='__main__':
    B='out/fix_hold'
    for L in [30,20,10]:
        for s in [100,90,50,25]:
            d,r=onsets(f'{B}/hold_L{L}.wav',f'out/hold/s{s}/hold_L{L}.wav',f'{B}/hold_L{L}.json')
            print(f'L-{L} slay {s:3d}: '+' '.join(f'{dd:g}:{"held" if v is None else v}' for dd,v in zip(d,r)))
