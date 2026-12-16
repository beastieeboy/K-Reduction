import sys,json; sys.path.insert(0,'repo')
import numpy as np, soundfile as sf
from harness.jst_fit import pair, FX, load
from nulltest.compare import compare
names=sorted(f.stem for f in FX.glob('*.wav')); REAL=['wokal','sekcja','perkusja','kontrabas','werbel']
def rel(e,y): 
    a=np.sqrt(np.mean(e**2)); return -np.inf if a==0 else 20*np.log10(a/np.sqrt(np.mean(y**2)))
out={}
print('slay  S0/S1/S2  med   worst (fixture)              | realne: całość najgorsza / najgorsze okno 100ms')
for s in [int(a) for a in sys.argv[1].split(',')]:
    cfg=f'slay_{s}'; vj=[];lv=[];d={}
    for n in names:
        x,y=pair(cfg,n); c=load(f'out/cpp/{cfg}/{n}.wav'); r=compare(y,c,name=n,latency=0); lv.append(r.level)
        rr=[q.relative_error_dB for q in r.channels if q.relative_error_dB is not None]; v=-np.inf if r.level=='S0' else (max(rr) if rr else -np.inf); vj.append(v); d[n]=v
    vj=np.array(vj); wn=max(d,key=d.get)
    rw=[];ww=[]
    for n in REAL:
        y=sf.read(f'out/real/s{s}/{n}.wav',always_2d=True)[0]; c=sf.read(f'out/real_cpp2/s{s}/{n}.wav',always_2d=True)[0]; e=c-y
        W=4800;k=len(y)//W; ew=np.sqrt(np.mean(e[:k*W].reshape(k,W,-1)**2,axis=(1,2))); yw=np.sqrt(np.mean(y[:k*W].reshape(k,W,-1)**2,axis=(1,2))); ok=yw>1e-3*yw.max()
        rw.append(rel(e,y)); ww.append(20*np.log10(max((ew[ok]/yw[ok]).max(),1e-30)))
    out[s]=dict(S=[lv.count('S0'),lv.count('S1'),lv.count('S2')],med=float(np.median(vj)),worst=float(vj.max()),worst_name=wn,real=max(rw),real_win=max(ww),real_names=dict(zip(REAL,[round(float(v),1) for v in ww])))
    print(f"{s:4d}  {lv.count('S0'):2d}/{lv.count('S1'):2d}/{lv.count('S2'):2d}  {np.median(vj):6.1f} {vj.max():6.1f} ({wn:22s}) | {max(rw):6.1f} / {max(ww):6.1f} {out[s]['real_names']}",flush=True)
json.dump(out,open(f'out/etap3/slay_table_{sys.argv[1].replace(",","_")[:20]}.json','w'),indent=1)
