"""Independent measurement from luma edge-profile registration, no target model involved."""
import numpy as np, subprocess, pathlib, csv
from config import OUT, REPO, verify_file, VIDEO_HASH
V=REPO/'videos/drone.mp4'
verify_file(V,VIDEO_HASH)
N=240
buf=subprocess.run(['ffmpeg','-v','error','-i',str(V),'-map','0:v:0','-frames:v',str(N),'-pix_fmt','gray','-f','rawvideo','-'],capture_output=True,check=True).stdout
frames=np.frombuffer(buf,np.uint8).reshape(-1,720,1280)
# Use wide bands selected from first frame. Register gradient profiles individually,
# with separate per-line reference edge positions, then aggregate robustly.
def measure(traces):
    # traces = frame x profiles x axis; light->dark gradient
    edge=np.maximum(traces[:,:,:-1].astype(float)-traces[:,:,1:].astype(float),0)
    center=np.argmax(edge[0],axis=1)
    # 17 samples from first-frame reference and ±8 trial shifts.
    ii=np.arange(-8,9)+center[:,None]
    shifts=np.arange(-8,9)
    ref=edge[0,np.arange(len(center))[:,None],ii]
    ref/=np.maximum(np.linalg.norm(ref,axis=1,keepdims=True),1e-12)
    scores=[]
    for sh in shifts:
        z=edge[:,np.arange(len(center))[:,None],ii+sh]
        z/=np.maximum(np.linalg.norm(z,axis=2,keepdims=True),1e-12)
        scores.append(np.sum(ref[None,:,:]*z,axis=2))
    sc=np.stack(scores,axis=2)
    i=np.clip(np.argmax(sc,axis=2),1,len(shifts)-2)
    y0=np.take_along_axis(sc,(i-1)[...,None],axis=2)[...,0]
    y1=np.take_along_axis(sc,i[...,None],axis=2)[...,0]
    y2=np.take_along_axis(sc,(i+1)[...,None],axis=2)[...,0]
    denom=y0-2*y1+y2
    corr=np.divide(.5*(y0-y2),denom,out=np.zeros_like(y0),where=abs(denom)>1e-9)
    d=shifts[i]+np.clip(corr,-.5,.5)
    return d
# Wing: take separate columns, axis y, use region y20:160; nose take rows, axis x, use x160:350.
# Restrict nose to y330:510 since geometry becomes sharp/turns further below.
wing=measure(frames[:,20:160,260:1041:10].transpose(0,2,1))
nose=measure(frames[:,330:511:5,160:350])
wy=np.median(wing,axis=1)
nx=np.median(nose,axis=1)
out=OUT/'independent_motion.csv'
with out.open('w') as f:
    w=csv.writer(f);w.writerow(['frame','wing_shift','nose_shift','wing_iqr','nose_iqr'])
    w.writerows(zip(range(N),wy,nx,np.ptp(np.quantile(wing,[.25,.75],axis=1),axis=0),np.ptp(np.quantile(nose,[.25,.75],axis=1),axis=0)))
print('independent shifts SD',wy.std(),nx.std())
