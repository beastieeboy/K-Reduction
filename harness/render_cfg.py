import sys,json,numpy as np,soundfile as sf
from pathlib import Path
from pedalboard import load_plugin
PLUG='/Library/Audio/Plug-Ins/VST3/GainReduction.vst3'; B=Path.home()/'K_REDUCTION_BADANIE'; import os; FX=Path(os.environ.get('FXDIR',str(B/'out/fixtures_48000')))
out=B/'out'/sys.argv[1]; st=json.loads(sys.argv[2]); only=sys.argv[3].split(',') if len(sys.argv)>3 else None; out.mkdir(parents=True,exist_ok=True)
for f in json.load(open(FX/'manifest.json'))['fixtures']:
    if only and f['name'] not in only: continue
    x,fs=sf.read(FX/f['file'],dtype='float64',always_2d=True); p=load_plugin(PLUG)
    for k,v in st.items(): setattr(p,k,v)
    p.reset(); PRE=int(os.environ.get('PREROLL','48000')); x0=x; x=np.concatenate([np.zeros((PRE,x.shape[1])),x]); y=np.zeros_like(x); xt=x.T.copy()
    BS=int(os.environ.get("BLOCK","512"))
    for s in range(0,len(x),BS): e=min(s+BS,len(x)); y[s:e]=p.process(xt[:,s:e],fs,buffer_size=BS,reset=False).T
    sf.write(out/f['file'],y[PRE:],fs,subtype='DOUBLE')
json.dump(st,open(out/'settings.json','w'))
