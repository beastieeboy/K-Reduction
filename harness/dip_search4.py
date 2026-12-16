import sys,itertools,math,json; sys.path.insert(0,str(__import__('pathlib').Path.home()/'K_REDUCTION_BADANIE/repo')); sys.path.insert(0,str(__import__('pathlib').Path.home()/'K_REDUCTION_BADANIE/skrypty'))
import numpy as np
from harness.jst_fit import pair
from f32_det import dips, inv
from dip_search3 import det_bq
from dip_search import det
from nulltest.jst_model import _shelf_coefs, JSTParams, JSTModel
names=sys.argv[1].split(','); REF={}; DATA={}
for n in names:
    x,y=pair('g0_b0',n); x64=x[:,0].astype(np.float32).astype(np.float64); u=inv(y[:,0]); ok=np.abs(x64)>0.02
    gr=np.full(len(x64),np.nan); gr[ok]=20*np.log10(np.abs(u[ok]/x64[ok])); REF[n]=dips(np.nan_to_num(10**((-30-gr)/20),nan=1.0),ok)[:8]; DATA[n]=(x64,ok)
    print(n,'ref',REF[n][:5])
C={}
for gexpr,g in {'10**(-6/40)':10**(-6/40),'10**(-3/20)':10**(-3/20),'10**(-0.15)':10**(-0.15)}.items():
    c=_shelf_coefs('f2',120.0,g,48000.)
    C[gexpr+'|prod']=('bq',np.array([c[0]*c[0],2.0*c[0]*c[1],c[1]*c[1],2.0*c[2],c[2]*c[2]]))
    C[gexpr+'|prod2']=('bq',np.array([c[0]*c[0],c[0]*c[1]*2.0,c[1]*c[1],c[2]*2.0,c[2]*c[2]]))
    C[gexpr+'|casc']=('casc',c)
aa=0.8840535; o2=json.load(open(str(__import__('pathlib').Path.home()/'K_REDUCTION_BADANIE/out/etap3/onestep2.json')))
res=[]
for (cn,(kind,c)),form,ef,cf in itertools.product(C.items(),range(4),range(3),range(2)):
    hit=0;M0=None
    for n in names:
        x64,ok=DATA[n]
        e=det_bq(x64,c,aa,o2['a_rel'],630,form,ef,cf) if kind=='bq' else det(x64,c[0],c[1],c[2],aa,o2['a_rel'],630,form,ef,cf)
        M=dips(e,ok)[:8]; hit+=len(set(M)&set(REF[n])); M0=M0 or M[:4]
    res.append((hit,cn,form,ef,cf,M0))
res.sort(key=lambda t:-t[0])
for r in res[:6]: print(r)
