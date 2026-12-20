import json, numpy as np
S='/tmp/claude-0/s/662561404551/scratchpad'; SL=8.0
E=json.load(open(S+'/events.json'))
def sm(x,w):
    p=np.pad(x,((w//2,w//2),)+((0,0),)*(x.ndim-1),mode='edge'); k=np.ones(w)/w
    return np.apply_along_axis(lambda c: np.convolve(c,k,'valid'),0,p)
def ang(a,b,c):
    v1=a-b; v2=c-b; return np.degrees(np.arccos(np.clip(np.sum(v1*v2,-1)/np.linalg.norm(v1,axis=-1)/np.linalg.norm(v2,axis=-1),-1,1)))
M={}; TS={}
for i in range(1,7):
    e=E[str(i)]; d=json.load(open(f'{S}/pose/s{i}.json')); F=d['frames']; fps=d['fps']
    T=np.array([f['t'] for f in F]); ki=int(np.argmin(abs(T-e['impact'])))
    I=sm(np.array([f['img'] for f in F])[:,:,:2],3); W=sm(np.array([f['world'] for f in F]),7)
    ws=np.linalg.norm(np.gradient(I[:,16],axis=0),axis=1)*fps
    ktop=int(np.argmin(abs(T-e['top'])))
    kb=ktop-15
    while kb>6 and not all(ws[kb-j]<70 for j in range(6)): kb-=1
    kf=ki+int(np.argmin(I[ki:ki+int(3.5*fps),16,1]))
    kr=int(np.argmin(abs(T-e['release'])))
    def yaw(l,r):
        v=W[:,l]-W[:,r]; return np.degrees(np.unwrap(np.arctan2(v[:,2],v[:,0])))
    pel=yaw(23,24); sho=yaw(11,12)
    pv=np.gradient(pel)*fps*SL; sv=np.gradient(sho)*fps*SL   # real deg/s
    ev=np.linalg.norm(np.gradient(W[:,14],axis=0),axis=1)*fps*SL
    wv=np.linalg.norm(np.gradient(W[:,16],axis=0),axis=1)*fps*SL
    w0,w1=ktop,min(ki+8,len(F)-1)
    sgn=np.sign(pel[ki]-pel[ktop])
    def pk(x,signed=True):
        y=x[w0:w1+1]*(sgn if signed else 1); j=w0+int(np.argmax(y)); return j
    kp,ks,ke,kw=pk(pv),pk(sv),pk(ev,False),pk(wv,False)
    kneeL=ang(W[:,23],W[:,25],W[:,27]); kneeR=ang(W[:,24],W[:,26],W[:,28]); elb=ang(W[:,12],W[:,14],W[:,16])
    mh=(W[:,23]+W[:,24])/2; ms=(W[:,11]+W[:,12])/2; tv=ms-mh
    lean=np.degrees(np.arccos(np.clip(-tv[:,1]/np.linalg.norm(tv,axis=1),-1,1)))
    pcx=(I[:,23,0]+I[:,24,0])/2
    shift=(pcx-I[:,28,0])/(I[:,27,0]-I[:,28,0])
    hipy=(I[:,23,1]+I[:,24,1])/2
    nose=I[:,0]; pxm=480.
    ms_t=lambda k:(T[k]-T[ki])/SL*1000
    shoy=I[:,12,1]
    M[i]=dict(
      takeback_s=(T[ktop]-T[kb])/SL, downswing_s=(T[ki]-T[ktop])/SL, release_to_imp_s=(e['impact']-e['release'])/SL,
      release_vs_top_ms=(e['release']-T[ktop])/SL*1000, followthru_s=(T[kf]-T[ki])/SL, total_s=(T[kf]-T[kb])/SL,
      drop_h_m=e['drop_h_m'], contact_h_m=e['ball_h_imp_m'],
      contact_ahead_front_ankle_m=(F[ki]['balls'] and 0) or 0,
      pel_turn_top_imp=abs(pel[ki]-pel[ktop]), sho_turn_top_imp=abs(sho[ki]-sho[ktop]),
      pel_turn_imp_fin=abs(pel[kf]-pel[ki]), sho_turn_imp_fin=abs(sho[kf]-sho[ki]),
      sep_top=(sho[ktop]-pel[ktop])-(sho[kb]-pel[kb]), pel_turn_back_top=abs(pel[ktop]-pel[kb]), sho_turn_back_top=abs(sho[ktop]-sho[kb]),
      t_pel_ms=ms_t(kp), t_sho_ms=ms_t(ks), t_elb_ms=ms_t(ke), t_wri_ms=ms_t(kw),
      pel_v=abs(pv[kp]), sho_v=abs(sv[ks]), wri_v=wv[kw],
      kneeL_top=kneeL[ktop], kneeL_imp=kneeL[ki], kneeR_top=kneeR[ktop], kneeR_imp=kneeR[ki],
      elbow_imp=elb[ki], lean_top=lean[ktop], lean_imp=lean[ki], lean_fin=lean[kf],
      shift_ready=shift[kb], shift_top=shift[ktop], shift_imp=shift[ki], shift_fin=shift[kf],
      head_dx_cm=(nose[ki,0]-nose[ktop,0])/pxm*100, head_dy_cm=(nose[ki,1]-nose[ktop,1])/pxm*100,
      head_drift_cm=np.linalg.norm(nose[ki]-nose[ktop])/pxm*100,
      hip_drop_cm=(hipy[ki]-hipy[kb])/pxm*100,
      fin_wrist_above_sho_cm=(shoy[kf]-I[kf,16,1])/pxm*100,
      heel_lift_cm=(I[ki,32,1]-I[ki,30,1])/pxm*100,
    )
    # contact position relative to front (L) ankle, + toward target (image +x)
    bx=[b for b in F[ki]['balls'] if b[2]>600]
    bx=max(bx,key=lambda b:b[2])[0] if bx else np.nan
    M[i]['contact_ahead_front_ankle_m']=(bx-I[ki,27,0])/pxm
    M[i]['stance_w_m']=abs(I[ki,27,0]-I[ki,28,0])/pxm
    rel=(T-T[ki])/SL
    TS[i]=dict(t=rel.tolist(),pel=(pel-pel[ki]).tolist(),sho=(sho-sho[ki]).tolist(),pv=(pv*sgn).tolist(),sv=(sv*sgn).tolist(),wv=wv.tolist(),ev=ev.tolist(),shift=shift.tolist(),kneeL=kneeL.tolist(),kneeR=kneeR.tolist(),lean=lean.tolist(),wy=((I[ki,29,1]-I[:,16,1])/pxm).tolist(),
       ev_t=dict(back=(T[kb]-T[ki])/SL, top=(T[ktop]-T[ki])/SL, release=(e['release']-e['impact'])/SL, finish=(T[kf]-T[ki])/SL),
       frames=dict(back=int(kb),top=int(ktop),release=int(kr),impact=int(ki),finish=int(kf),mid=int(np.argmin(abs(T-(T[ki]-0.8))))), video_t=dict(back=T[kb],top=T[ktop],release=e['release'],impact=e['impact'],finish=T[kf]))
json.dump({str(k):{kk:float(vv) for kk,vv in v.items()} for k,v in M.items()},open(S+'/metrics_final.json','w'),indent=1)
json.dump(TS,open(S+'/timeseries.json','w'))
import pandas as pd; pd.set_option('display.width',250)
df=pd.DataFrame(M); df['mean']=df.mean(axis=1); df['sd']=df.iloc[:,:6].std(axis=1); df['cv%']=(df['sd']/df['mean'].abs()*100)
print(df.round(3).to_string())
