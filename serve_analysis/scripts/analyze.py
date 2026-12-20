import json, numpy as np
from collections import Counter
S='/tmp/claude-0/s/662561404551/scratchpad'
imps=json.load(open(S+'/impacts.json'))
def sm(x,w=5):
    x=np.asarray(x,float); k=np.ones(w)/w
    p=np.pad(x,((w//2,w//2),)+((0,0),)*(x.ndim-1),mode='edge')
    return np.apply_along_axis(lambda c: np.convolve(c,k,'valid'),0,p)
def ang(a,b,c):
    v1=a-b; v2=c-b; return np.degrees(np.arccos(np.clip(np.sum(v1*v2,-1)/np.linalg.norm(v1,axis=-1)/np.linalg.norm(v2,axis=-1),-1,1)))
R={}
for i in range(1,7):
    d=json.load(open(f'{S}/pose/s{i}.json')); F=d['frames']; fps=d['fps']
    T=np.array([f['t'] for f in F]); ti=imps[str(i)]; ki=int(np.argmin(abs(T-ti)))
    I=np.array([f['img'] for f in F]); W=np.array([f['world'] for f in F])
    I=sm(I,3); W=sm(W,5)
    # ball backward track from impact
    c=Counter()
    for f in F:
        for x,y,s in f['balls']: c[(int(x//12),int(y//12))]+=1
    static={k for k,v in c.items() if v>len(F)*0.15}
    pos=np.array(F[ki]['balls'][0][:2]) if False else None
    mv=[b for b in F[ki]['balls'] if (int(b[0]//12),int(b[1]//12)) not in static and b[2]>150]
    lw=I[ki,15,:2]
    pos=np.array(max(mv,key=lambda b: np.linalg.norm(np.array(b[:2])-lw))[:2])
    track={ki:pos}
    k=ki-1; miss=0
    while k>0 and miss<4:
        cand=[np.array(b[:2]) for b in F[k]['balls'] if b[2]>60]
        cand=[p for p in cand if np.linalg.norm(p-pos)<60+20*miss]
        if cand:
            pos=min(cand,key=lambda p:np.linalg.norm(p-pos)); track[k]=pos; miss=0
        else: miss+=1
        k-=1
    ks=sorted(track); ys=np.array([track[k][1] for k in ks])
    kb=ks[int(np.argmax(ys))]
    # release: earliest k where ball still near left wrist going backward -> first frame ball separated
    kr=None
    for k in ks:
        if np.linalg.norm(track[k]-I[k,15,:2])>40: kr=k; break
    # backswing top: right wrist highest (min y) in [kr-60, ki]
    a0=max(0,ki-120)
    seg=range(a0,ki)
    ktop=a0+int(np.argmin(I[a0:ki,16,1]))
    # finish: wrist highest after impact within 1.5s
    kf=ki+int(np.argmin(I[ki:ki+45,16,1]))
    # rotations (world, x-z plane), deg
    def yaw(l,r):
        v=W[:,l]-W[:,r]; return np.degrees(np.unwrap(np.arctan2(v[:,2],v[:,0])))
    pel=yaw(23,24); sho=yaw(11,12); xf=sho-pel
    pv=np.gradient(pel)*fps; sv=np.gradient(sho)*fps
    wv=np.linalg.norm(np.gradient(W[:,16],axis=0),axis=1)*fps  # m/s
    ev=np.linalg.norm(np.gradient(W[:,14],axis=0),axis=1)*fps
    w0,w1=ktop,min(ki+6,len(F)-1)
    def pk(x): 
        j=w0+int(np.argmax(np.abs(x[w0:w1+1]))); return j
    kp,ks_,ke,kw=pk(pv),pk(sv),pk(ev),pk(wv)
    hipw=np.linalg.norm(I[:,23,:2]-I[:,24,:2],axis=1)
    stance=np.linalg.norm(I[ki,27,:2]-I[ki,28,:2])/np.linalg.norm(W[ki,23]-W[ki,24])  # px per (m hip)
    stance_ratio=np.linalg.norm(W[ki,27]-W[ki,28])/np.linalg.norm(W[ki,11]-W[ki,12])
    kneeL=ang(W[:,23],W[:,25],W[:,27]); kneeR=ang(W[:,24],W[:,26],W[:,28])
    elbR=ang(W[:,12],W[:,14],W[:,16])
    # trunk lean from vertical (world y down)
    mh=(W[:,23]+W[:,24])/2; ms=(W[:,11]+W[:,12])/2; tv=ms-mh
    lean=np.degrees(np.arccos(np.clip(-tv[:,1]/np.linalg.norm(tv,axis=1),-1,1)))
    # pelvis center image x relative to feet (weight shift): fraction between back(R ankle 28) and front (L ankle 27)
    pcx=(I[:,23,0]+I[:,24,0])/2
    def shift(k): 
        b,f=I[k,28,0],I[k,27,0]; return (pcx[k]-b)/(f-b)
    nose=I[:,0,:2]
    headmove=np.linalg.norm(nose[ki]-nose[ktop])/np.mean(hipw[ktop:ki+1])
    # contact height: ball y relative to knee/hip (img)
    by=track[ki][1]; hipy=(I[ki,23,1]+I[ki,24,1])/2; kny=I[ki,25,1]; any_=I[ki,27,1]
    ch=(any_-by)/(any_-hipy)  # 0=ankle,1=hip
    # contact x relative to front foot, in hip-width units (+ = ahead toward target = +x)
    cx=(track[ki][0]-I[ki,27,0])/hipw[ki]
    # back heel lift at impact: R heel (30) y vs R toe (32) y in px
    heel=I[ki,32,1]-I[ki,30,1]
    # finish wrist height above shoulder (img, hip-width units)
    fin=(I[kf,12,1]-I[kf,16,1])/hipw[kf]
    r=dict(t_release=T[kr] if kr else None,t_bounce=T[kb],t_top=T[ktop],t_impact=ti,t_finish=T[kf],
      drop_to_impact=ti-T[kr] if kr else None, bounce_to_impact=ti-T[kb], downswing=ti-T[ktop], top_minus_release=T[ktop]-T[kr] if kr else None,
      pel_range=float(pel[ktop:ki+1].max()-pel[ktop:ki+1].min()), sho_range=float(sho[ktop:ki+1].max()-sho[ktop:ki+1].min()),
      pel_turn_top_to_imp=float(pel[ki]-pel[ktop]), sho_turn_top_to_imp=float(sho[ki]-sho[ktop]),
      pel_turn_imp_to_fin=float(pel[kf]-pel[ki]), sho_turn_imp_to_fin=float(sho[kf]-sho[ki]),
      xfactor_top=float(xf[ktop]-np.median(xf[max(0,kr-30) if kr else 0:kr or 30])), xfactor_max=float(np.max(np.abs(xf[ktop-15:ki+1]-xf[ki]))),
      seq_pelvis=float(T[kp]-ti), seq_trunk=float(T[ks_]-ti), seq_elbow=float(T[ke]-ti), seq_wrist=float(T[kw]-ti),
      pel_vmax=float(abs(pv[kp])), sho_vmax=float(abs(sv[ks_])), wrist_vmax=float(wv[kw]),
      kneeL_top=float(kneeL[ktop]), kneeL_imp=float(kneeL[ki]), kneeR_top=float(kneeR[ktop]), kneeR_imp=float(kneeR[ki]), kneeL_fin=float(kneeL[kf]),
      elbow_imp=float(elbR[ki]), lean_top=float(lean[ktop]), lean_imp=float(lean[ki]), lean_fin=float(lean[kf]),
      shift_top=float(shift(ktop)), shift_imp=float(shift(ki)), shift_fin=float(shift(kf)),
      head_move=float(headmove), contact_height=float(ch), contact_x=float(cx), stance_ratio=float(stance_ratio), heel_lift_px=float(heel), finish_height=float(fin))
    R[i]=r
    np.savez(f'{S}/pose/ts{i}.npz',t=T-ti,pel=pel-pel[ki],sho=sho-sho[ki],pv=pv,sv=sv,wv=wv,ev=ev,kneeL=kneeL,kneeR=kneeR,lean=lean,shift=[shift(k) for k in range(len(F))])
json.dump(R,open(S+'/metrics.json','w'),indent=1)
import pandas as pd
pd.set_option('display.width',250)
print(pd.DataFrame(R).round(3).to_string())
