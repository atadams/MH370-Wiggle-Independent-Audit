"""Held-out search with an independent pixel measurement and cross-correlation implementation."""
import numpy as np, pathlib, sys, json, itertools, time, os
from multiprocessing import get_context
from config import OUT, REPO, verify_file, GENERATOR_HASH
sys.dont_write_bytecode=True
verify_file(REPO/'tools'/'ae_wiggle.py',GENERATOR_HASH)
sys.path.insert(0,str(REPO/'tools'))
import ae_wiggle as wig
obs=np.genfromtxt(OUT/'independent_motion.csv',delimiter=',',names=True)
Y=np.array([obs['wing_shift'],obs['nose_shift']])
TRAIN=120
VERSION=os.environ.get("AUDIT_VERSION","2014")
NULL_COUNT=int(os.environ.get("AUDIT_NULL_COUNT","16"))
def detrend(v):
    x=np.linspace(-1,1,len(v)); A=np.stack([np.ones(len(x)),x,x*x],axis=1)
    return v-A@np.linalg.lstsq(A,v,rcond=None)[0]
def norm(v):
    v=detrend(v); return v/np.linalg.norm(v)
targets=np.array([norm(y[:TRAIN]) for y in Y])
# Independent phase-randomized controls per measured axis (preserve detrended first-half amplitude spectrum).
rng=np.random.default_rng(0x1872B76)
nulls=[]
for y in targets:
    for j in range(NULL_COUNT):
        f=np.fft.rfft(y); ph=rng.uniform(-np.pi,np.pi,len(f));ph[0]=ph[-1]=0
        v=np.fft.irfft(f*np.exp(1j*ph),n=len(y))
        v-=v.mean();nulls.append(v/np.linalg.norm(v))
T=np.concatenate([targets,np.array(nulls).reshape(-1,TRAIN)])
def trial(args):
    p,s,f,fps,d=args
    period=int(np.floor(4096*fps/f))
    long=wig.wiggle(np.arange(period+240)/fps,f,1,p,s,d,version=VERSION)
    # Pearson correlation with centered target. Rolling centered sum of squares.
    c=np.r_[0.,np.cumsum(long)]
    c2=np.r_[0.,np.cumsum(long*long)]
    var=c2[TRAIN:]-c2[:-TRAIN]-(c[TRAIN:]-c[:-TRAIN])**2/TRAIN
    denominator=np.sqrt(np.maximum(var,1e-15))[:period]
    out=[]
    for j, v in enumerate(T):
        r=np.correlate(long,v,'valid')[:period]/denominator
        k=int(np.argmax(np.abs(r)))
        score=float(r[k])
        test=float(np.corrcoef(detrend(Y[j,TRAIN:]),long[k+TRAIN:k+240])[0,1]) if j<2 else None
        out.append((score,k,p,s,f,fps,d,test))
    return out,period
if __name__=='__main__':
    # Restricted independently specified grid; includes scalar vs vector property dimensionalities.
    props={2:3,3:3,4:3,5:1,6:1,10:1,11:1,12:1,28:3}
    args=[(p,s,f,fps,d) for p,nd in props.items() for s in range(0,5) for f in range(2,31) for fps in [24000/1001,24.,25.,30000/1001,30.] for d in range(nd)]
    print('candidates',len(args),flush=True)
    allrows=[[] for _ in T]; windows=0;t=time.time()
    with get_context('fork').Pool(8) as pool:
        for i,(rows,period) in enumerate(pool.imap_unordered(trial,args,chunksize=20)):
            for j,row in enumerate(rows):allrows[j].append(row)
            windows+=period
            if (i+1)%2500==0: print(i+1,round(time.time()-t,1),flush=True)
    report={'version':VERSION,'nulls_per_axis':NULL_COUNT,'candidate_components':len(args),'start_windows_per_target':windows,'fields':['r_train','start','prop','seed','freq','fps','dim','r_holdout'],'top20':[sorted(rows,key=lambda r:-abs(r[0]))[:20] for rows in allrows]}
    (OUT/f'independent_search_{VERSION}_{NULL_COUNT}_results.json').write_text(json.dumps(report,indent=2))
    print(json.dumps({**report,'top20':[r[:3] for r in report['top20']]},indent=2))
