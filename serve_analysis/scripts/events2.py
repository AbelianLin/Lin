import json, numpy as np
S='/tmp/claude-0/s/662561404551/scratchpad'
imps=json.load(open(S+'/impacts.json')); SL=8.0
def sm(x,w):
    p=np.pad(x,((w//2,w//2),)+((0,0),)*(x.ndim-1),mode='edge'); k=np.ones(w)/w
    return np.apply_along_axis(lambda c: np.convolve(c,k,'valid'),0,p)
def ang(a,b,c):
    v1=a-b; v2=c-b; return np.degrees(np.arccos(np.clip(np.sum(v1*v2,-1)/np.linalg.norm(v1,axis=-1)/np.linalg.norm(v2,axis=-1),-1,1)))
E={}
for i in range(1,7):
    d=json.load(open(f'{S}/pose/s{i}.json')); F=d['frames']; fps=d['fps']
    T=np.array([f['t'] for f in F]); ti=imps[str(i)]; ki=int(np.argmin(abs(T-ti)))
    I=sm(np.array([f['img'] for f in F])[:,:,:2],3); W=sm(np.array([f['world'] for f in F]),5)
    seq=[]
    for f in F:
        if ti-4<=f['t']<ti-0.02 and f['balls']:
            bb=max(f['balls'],key=lambda z:z[2])
            if bb[2]>600: seq.append((f['t'],bb[0],bb[1]))
    seq=np.array(seq)
    # keep contiguous falling segment ending at impact
    c=np.polyfit(seq[:,0],seq[:,2],2); trel=-c[1]/(2*c[0])
    res=np.std(seq[:,2]-np.polyval(c,seq[:,0]))
    kr=int(np.argmin(abs(T-trel)))
    pxm=480.0
    a0=max(0,ki-150)
    ktop=a0+int(np.argmin(I[a0:ki,16,1]))  # paddle hand highest
    # start of backswing: wrist starts rising from rest: last time before ktop where wrist speed < thresh
    ws=np.linalg.norm(np.gradient(I[:,16],axis=0),axis=1)*fps
    kb=ktop
    while kb>5 and ws[kb]>40: kb-=1
    kf=ki+int(np.argmin(I[ki:ki+60,16,1]))
    # finish settle: after kf speed < 40
    E[i]=dict(release=trel,back_start=T[kb],top=T[ktop],impact=ti,finish=T[kf],fit_res=res,
              drop_h_m=(np.polyval(c,ti)-np.polyval(c,trel))/pxm,
              ball_h_imp_m=(max(F[ki]['img'][29][1],F[ki]['img'][30][1],F[ki]['img'][31][1],F[ki]['img'][32][1])-np.polyval(c,ti))/pxm)
    e=E[i]
    print(i, ' '.join(f'{k}={v:.3f}' for k,v in e.items()),
      '| real: back→top %.3f, top→imp %.3f, release→imp %.3f, release-top %.3f, imp→fin %.3f'%((e['top']-e['back_start'])/SL,(ti-e['top'])/SL,(ti-trel)/SL,(trel-e['top'])/SL,(e['finish']-ti)/SL))
json.dump(E,open(S+'/events.json','w'),indent=1)
