"""Randomized test of the original Adobe numeric machine code against untouched repository functions."""
import csv, json, pathlib, subprocess, sys, hashlib, os
import numpy as np
from config import SCRIPTS, OUT, REPO, require_bee, verify_file, GENERATOR_HASH
BEE=require_bee()
sys.dont_write_bytecode=True
verify_file(REPO/'tools'/'ae_wiggle.py',GENERATOR_HASH)
sys.path.insert(0,str(REPO/'tools'))
import ae_wiggle as w
rng=np.random.default_rng(0x7D36A9E2)
def run(lines):
    return subprocess.run([str(SCRIPTS/'adobe_runner'),str(BEE)], input='\n'.join(lines)+'\n', text=True,capture_output=True,check=True).stdout
def summary(a,b):
    e=np.abs(a-b)
    return {'n':int(e.size),'bit_equal':int((np.asarray(a,dtype=np.float64).view(np.uint64)==np.asarray(b,dtype=np.float64).view(np.uint64)).sum()),'max_abs':float(e.max()),'mean_abs':float(e.mean()),'rmse':float(np.sqrt(np.mean(e**2))),'p99_abs':float(np.quantile(e,.99)), 'over_1e-10':int((e>1e-10).sum())}
results={}
tbl=np.loadtxt(run(['t']).splitlines())
g,p=w.tables('2014')
results['gradient']=summary(tbl[:,1:],g)
results['permutation']=summary(tbl[:,0],p)
groups={
 'random_uniform_2000':rng.uniform(-2000,2000,(20000,3)),
 'around_grid_boundaries':rng.integers(-10000,10000,(3000,3))+rng.choice([-1e-8,0.,1e-8,.5],(3000,3)),
 'large_in_signed_range':rng.uniform(-1e8,1e8,(3000,3)),
 'outside_int32':rng.uniform(2.2e9,3e9,(20,3)),
}
with open(OUT/'noise_comparison.csv','w',newline='') as f:
    writer=csv.writer(f);writer.writerow(['group','x','y','z','adobe','west','difference'])
    for label,coords in groups.items():
        ad=np.loadtxt(run(['n '+' '.join(map(repr, map(float,q))) for q in coords]).splitlines())
        west=w.noise3(*coords.T,version='2014')
        results[label]=summary(ad,west)
        writer.writerows([label,*q,x,y,x-y] for q,x,y in zip(coords,ad,west))
n=6500
p=rng.integers(1,256,n)
seed=rng.integers(-100,101,n)+rng.choice([0.,0.,.125,.75],n)
tn=rng.integers(-50000,50000,n)
td=rng.choice([24,25,30,60,1000,10000,30000,48000,1001,127],n)
freq=rng.uniform(.13,28.7,n)
amp=rng.uniform(-70,70,n)
octs=rng.choice([.3,1.,1.2,2.,3.,4.7,6.,8.,9.2,10.],n)
mult=rng.uniform(-.8,.85,n)
cases=list(zip(p,seed,tn,td,freq,amp,octs,mult))
ad=np.loadtxt(run(['w '+' '.join(str(x) for x in q) for q in cases]).splitlines())
west=np.array([[w.wiggle(tn[i]/td[i],freq[i],amp[i],p[i],seed[i],d,octs[i],mult[i],'2014') for d in range(3)] for i in range(n)])
results['wiggle_dispatcher_numeric_block']=summary(ad,west)
for d in range(3):results['wiggle_dim_'+str(d)]=summary(ad[:,d],west[:,d])
with open(OUT/'wiggle_comparison.csv','w',newline='') as f:
    writer=csv.writer(f);writer.writerow(['prop','seed','time_numerator','time_denominator','freq','amp','octaves','amp_mult','dim','adobe','west','difference'])
    writer.writerows([*q,d,ad[i,d],west[i,d],ad[i,d]-west[i,d]] for i,q in enumerate(cases) for d in range(3))
print(json.dumps(results,indent=2))
(OUT/'numeric_results.json').write_text(json.dumps(results,indent=2))
