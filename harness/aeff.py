import sys,json,math; sys.path.insert(0,str(__import__('pathlib').Path.home()/'K_REDUCTION_BADANIE/repo')); sys.path.insert(0,str(__import__('pathlib').Path.home()/'K_REDUCTION_BADANIE/skrypty'))
import numpy as np, soundfile as sf
from scipy.signal import lfilter
from slay_dyn import bq, inv
from nulltest.jst_model import _shelf_coefs
c=_shelf_coefs('f2',120.0,10**(-6/40),48000.)
AA=math.exp(-1/(0.16905000420255203e-3*48000)); AR=math.exp(-1/(28.003487187606037e-3*48000)); TOL=10**(-1e-6/20)
def rawenv(x):
    sc=np.abs(lfilter([c[0],c[1]],[1,c[2]],lfilter([c[0],c[1]],[1,c[2]],x))); env=0.0; cnt=0; out=np.zeros(len(x))
    for i,pk in enumerate(sc):
        if pk>=env*TOL:
            if pk>env: env=pk+AA*(env-pk)
            cnt=630
        elif cnt>0: cnt-=1
        else: env=pk+AR*(env-pk)
        out[i]=env
    return out,sc
def aeff(x,y):
    u=lfilter([1,bq[3],bq[4]],[bq[0],bq[1],bq[2]],inv(y)); ok=np.abs(x)>0.3*np.max(np.abs(x))
    E=np.full(len(x),np.nan); E[ok]=np.abs(x[ok]/u[ok])*10**(-3/20); env,sc=rawenv(x); return E-env, E, env
