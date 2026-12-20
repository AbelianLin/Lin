import json, cv2, numpy as np, matplotlib
matplotlib.use('Agg'); import matplotlib.pyplot as plt
from matplotlib import font_manager as fm
fm.fontManager.addfont('/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc')
plt.rcParams['font.family']='WenQuanYi Zen Hei'; plt.rcParams['axes.unicode_minus']=False
S='/tmp/claude-0/s/662561404551/scratchpad'; O='/home/user/Lin/serve_analysis'
V='/mnt/user-data/uploads/78d462e4-ea97-41d1-91ab-55f8fe17e7de/DJI_20261220192254_0003_D.MP4'
TS=json.load(open(S+'/timeseries.json')); SL=8
cap=cv2.VideoCapture(V); fps=cap.get(cv2.CAP_PROP_FPS)
cols=[('引拍開始','back',0),('頂點/放球','top',0),('下揮中段 (-100ms)','impact',-0.8),('擊球','impact',0),('隨揮 (+100ms)','impact',0.8),('收拍最高點','finish',0)]
fig,ax=plt.subplots(6,6,figsize=(18,21))
for r in range(6):
    vt=TS[str(r+1)]['video_t']
    for c,(name,key,off) in enumerate(cols):
        t=vt[key]+off; cap.set(cv2.CAP_PROP_POS_FRAMES,int(round(t*fps))); ok,fr=cap.read()
        fr=cv2.cvtColor(fr[0:820,230:1130],cv2.COLOR_BGR2RGB)
        a=ax[r,c]; a.imshow(fr); a.set_xticks([]); a.set_yticks([])
        if r==0: a.set_title(name,fontsize=16)
        if c==0: a.set_ylabel(f'第{r+1}球',fontsize=16)
plt.tight_layout(); plt.savefig(O+'/keyframes_compare.jpg',dpi=70); plt.close()
# kinematic curves
col=['#1f77b4','#ff7f0e','#2ca02c','#d62728','#9467bd','#8c564b']
fig,axs=plt.subplots(2,2,figsize=(14,9))
for i in range(1,7):
    s=TS[str(i)]; t=np.array(s['t'])*1000; m=(t>-800)&(t<450)
    axs[0,0].plot(t[m],np.array(s['pv'])[m],color=col[i-1],label=f'第{i}球')
    axs[0,1].plot(t[m],np.array(s['sv'])[m],color=col[i-1])
    axs[1,0].plot(t[m],np.array(s['wv'])[m],color=col[i-1])
    axs[1,1].plot(t[m],np.array(s['shift'])[m],color=col[i-1])
for a,tt,yl in [(axs[0,0],'骨盆(轉髖)角速度','°/s'),(axs[0,1],'肩膀(軀幹)角速度','°/s'),(axs[1,0],'持拍手腕線速度','m/s'),(axs[1,1],'重心位置 (0=後腳, 1=前腳)','比例')]:
    a.axvline(0,color='k',ls='--',lw=1); a.set_title(tt,fontsize=14); a.set_ylabel(yl); a.set_xlabel('相對擊球時間 (ms, 真實時間)'); a.grid(alpha=.3)
axs[0,0].legend(); plt.tight_layout(); plt.savefig(O+'/kinematics_curves.png',dpi=90); plt.close()
# kinematic sequence timing
M=json.load(open(S+'/metrics_final.json'))
fig,a=plt.subplots(figsize=(11,5))
segs=[('t_pel_ms','骨盆'),('t_sho_ms','肩/軀幹'),('t_elb_ms','手肘'),('t_wri_ms','手腕')]
for j,(k,n) in enumerate(segs):
    v=[M[str(i)][k] for i in range(1,7)]
    a.scatter(v,[j]*6,c=col,s=80,zorder=3); a.plot([np.mean(v)]*2,[j-.3,j+.3],'k',lw=3)
a.set_yticks(range(4)); a.set_yticklabels([n for _,n in segs],fontsize=13)
a.axvline(0,color='r',ls='--'); a.text(2,3.35,'擊球',color='r')
a.set_xlabel('峰值速度出現時間 (ms, 相對擊球)'); a.set_title('動力鏈順序：理想應為 骨盆→軀幹→手肘→手腕 依序越來越晚（由上而下越靠右）\n實測：手肘最早、骨盆最晚 → 順序顛倒',fontsize=13)
a.invert_yaxis(); a.grid(alpha=.3); plt.tight_layout(); plt.savefig(O+'/kinetic_chain_sequence.png',dpi=90); plt.close()
print('ok')
