import json, numpy as np
for i in range(1,7):
    d=json.load(open(f'/tmp/claude-0/s/662561404551/scratchpad/pose/s{i}.json'))
    F=d['frames']; t=np.array([f['t'] for f in F])
    det=np.mean(['img' in f for f in F])
    W=np.array([f['img'][16][:2] if 'img' in f else [np.nan,np.nan] for f in F])
    sp=np.r_[0,np.linalg.norm(np.diff(W,axis=0),axis=1)]*30
    k=np.nanargmax(sp)
    # top 3 peaks
    order=np.argsort(-np.nan_to_num(sp))[:5]
    print(i, f'det={det:.2f}', 'peakWristSpeed t=%.2f v=%.0f px/s'%(t[k],sp[k]), [round(t[j],2) for j in order])
