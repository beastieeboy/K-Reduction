import sys; sys.path.insert(0,str(__import__('pathlib').Path.home()/'K_REDUCTION_BADANIE/repo'))
import numpy as np, soundfile as sf
B=__import__('pathlib').Path.home()/'K_REDUCTION_BADANIE/out'
sub=sys.argv[1] if len(sys.argv)>1 else 'real_cpp'
def ld(p): return sf.read(p,dtype='float64',always_2d=True)[0]
print(f'{"nagranie":10s} slay  całość   okna100ms: mediana  p90   najgorsze  (t[s])')
for n in ['wokal','sekcja','perkusja','kontrabas','werbel']:
    for s in [100,50,25]:
        y=ld(B/f'real/s{s}/{n}.wav'); c=ld(B/f'{sub}/s{s}/{n}.wav')
        e=c-y; tot=20*np.log10(np.sqrt(np.mean(e**2))/np.sqrt(np.mean(y**2))+1e-300)
        W=4800; k=len(y)//W; ew=np.sqrt(np.mean(e[:k*W].reshape(k,W,-1)**2,axis=(1,2))); yw=np.sqrt(np.mean(y[:k*W].reshape(k,W,-1)**2,axis=(1,2)))
        ok=yw>1e-3*np.max(yw); r=20*np.log10(ew[ok]/yw[ok]+1e-300); idx=np.where(ok)[0]
        w=idx[np.argmax(r)]
        print(f'{n:10s} {s:4d}  {tot:7.1f}   {np.median(r):7.1f} {np.percentile(r,90):6.1f} {r.max():8.1f}  ({w*0.1:.1f})')
