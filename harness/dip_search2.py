import sys,json,itertools,math; sys.path.insert(0,str(__import__('pathlib').Path.home()/'K_REDUCTION_BADANIE/repo')); sys.path.insert(0,str(__import__('pathlib').Path.home()/'K_REDUCTION_BADANIE/skrypty'))
import numpy as np
from harness.jst_fit import pair
from f32_det import dips, inv
from dip_search import det
fs=48000.; f0=120.0; dB=-3.0
def variants():
    V={}
    for gn,(G,r) in {'G=10^(dB/20),r=sqrtG':(10**(dB/20),math.sqrt(10**(dB/20))),'r=10^(dB/40),G=r*r':(10**(dB/40)**2,10**(dB/40)),
                     'r=10^(dB/40),G=10^(dB/20)':(10**(dB/20),10**(dB/40)),'pow':(math.pow(10,dB/20),math.pow(10,dB/40)),
                     'exp':(math.exp(dB/20*math.log(10)),math.exp(dB/40*math.log(10)))}.items():
        for kn,K in {'tan(pi f/fs)':math.tan(math.pi*f0/fs),'tan(pi*(f/fs))':math.tan(math.pi*(f0/fs)),'tan(w/2)':math.tan(2*math.pi*f0/fs/2),'tan(0.5w)':math.tan(0.5*(2*math.pi*f0/fs))}.items():
            d=1+K/r; V[f'{gn}|{kn}|A']=((1+r*K)/d,(r*K-1)/d,(K/r-1)/d)
            d2=r+K; V[f'{gn}|{kn}|B']=((r+G*K)/d2,(G*K-r)/d2,(K-r)/d2)
            inv_d=1.0/(1+K/r); V[f'{gn}|{kn}|C']=((1+r*K)*inv_d,(r*K-1)*inv_d,(K/r-1)*inv_d)
    U={}
    for k,v in V.items(): U.setdefault(v,k)
    return {k:v for v,k in U.items()}
if __name__=='__main__':
    names=sys.argv[1].split(',')
    REF={}; DATA={}
    for n in names:
        x,y=pair('g0_b0',n); x64=x[:,0].astype(np.float32).astype(np.float64); u=inv(y[:,0]); ok=np.abs(x64)>0.02
        gr=np.full(len(x64),np.nan); gr[ok]=20*np.log10(np.abs(u[ok]/x64[ok])); REF[n]=dips(np.nan_to_num(10**((-30-gr)/20),nan=1.0),ok)[:8]; DATA[n]=(x64,ok)
        print(n,'ref',REF[n])
    V=variants(); print('wariantów współczynników',len(V)); res=[]
    for (cn,cc),form,ef,cf in itertools.product(V.items(),range(4),range(3),range(2)):
        hit=0; M0=None
        for n in names:
            x64,ok=DATA[n]; M=dips(det(x64,cc[0],cc[1],cc[2],0.8840535,0.999256322,630,form,ef,cf),ok)[:8]; hit+=len(set(M)&set(REF[n])); M0=M0 or M[:4]
        res.append((hit,cn,form,ef,cf,M0))
    res.sort(key=lambda t:-t[0])
    for r in res[:10]: print(r)
