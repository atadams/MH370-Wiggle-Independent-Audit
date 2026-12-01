"""Use original Adobe dispatcher numerical block for fixed predictions, training phase and scale only on first 120 frames."""
import subprocess, pathlib, json, csv, fractions
import numpy as np
from config import SCRIPTS, OUT, require_bee
B=str(require_bee())
P=fractions.Fraction
def binary_series(phase,fps):
    cases=[]
    for p,s,f in [(10,1,12),(11,2,13)]:
        for n in range(240):
            t=(P(n+36)+phase)/fps
            cases.append(f'w {p} {s} {t.numerator} {t.denominator} {f} 1 1 0.5')
    return cases
phases=[P(i,100) for i in range(-50,51)]
fpss=[P(24000,1001),P(24)]
lines=[line for fp in fpss for ph in phases for line in binary_series(ph,fp)]
out=subprocess.run([str(SCRIPTS/'adobe_runner'),B],input='\n'.join(lines)+'\n',text=True,capture_output=True,check=True).stdout
ad=np.loadtxt(out.splitlines())[:,0].reshape(2,len(phases),2,240)
def solve(Y):
    # fit on steps inside frames 0:120; predict steps within frames 120:240.
    D=np.diff(Y,axis=1); scores=[]
    for i,fp in enumerate(fpss):
        best=None
        for j,ph in enumerate(phases):
            A=np.column_stack([np.diff(ad[i,j],axis=1).T,np.ones(239)])
            co=np.linalg.lstsq(A[:119],D[:,:119].T,rcond=None)[0]
            pred=A@co
            train=np.sqrt(np.mean((D[:,:119].T-pred[:119])**2,axis=0))
            test=np.sqrt(np.mean((D[:,120:].T-pred[120:])**2,axis=0))
            score=float(np.sum(train**2))
            if best is None or score<best[0]:best=(score,j,co,train,test,pred)
        _,j,co,tr,te,pred=best
        baseline=np.sqrt(np.mean((D[:,120:]-D[:,:119].mean(axis=1,keepdims=True))**2,axis=1))
        # held-out r computed on frame-to-frame movement, not refitted.
        r=[float(np.corrcoef(D[k,120:],pred[120:,k])[0,1]) for k in range(2)]
        scores.append(dict(fps=float(fp),phase=float(phases[j]),train_rmse=tr.tolist(),test_rmse=te.tolist(),constant_step_baseline_rmse=baseline.tolist(),test_r=r,coefficients=co.tolist()))
    return scores
m=np.genfromtxt(OUT/'independent_motion.csv',delimiter=',',names=True)
r=np.genfromtxt(OUT/'remeasured.csv',delimiter=',',names=True)
results={'independent_edges':solve(np.array([m['wing_shift'],m['nose_shift']])), 'repo_edges':solve(np.array([r['wing_y'],r['nose_x']])), 'repo_robust_nose':solve(np.array([r['wing_y'],r['nose_x_robust']]))}
print(json.dumps(results,indent=2))
(OUT/'independent_fit_results.json').write_text(json.dumps(results,indent=2))
