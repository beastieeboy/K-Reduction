import sys,json,numpy as np
from pedalboard import load_plugin
PLUG='/Library/Audio/Plug-Ins/VST3/GainReduction.vst3'
vals=[float(v) for v in sys.argv[1].split(',')]; d=float(sys.argv[2])
fs=48000; x=np.full((2,24000),d,dtype=np.float32); res={}
for s in vals:
    p=load_plugin(PLUG); p.slay=s; p.reset()
    pre=np.zeros((2,48000),dtype=np.float32)
    p.process(pre,fs,buffer_size=512,reset=False)
    y=np.concatenate([p.process(x[:,i:i+512],fs,buffer_size=512,reset=False) for i in range(0,24000,512)],axis=1)
    res[str(s)]=[float(y[0,-1]), float(p.slay)]
print(json.dumps(res))
