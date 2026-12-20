import json, cv2, numpy as np, matplotlib
matplotlib.use('Agg'); import matplotlib.pyplot as plt
from matplotlib import font_manager as fm
fm.fontManager.addfont('/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc')
plt.rcParams['font.family']='WenQuanYi Zen Hei'
S='/tmp/claude-0/s/662561404551/scratchpad'; O='/home/user/Lin/serve_analysis'
V='/mnt/user-data/uploads/78d462e4-ea97-41d1-91ab-55f8fe17e7de/DJI_20261220192254_0003_D.MP4'
TS=json.load(open(S+'/timeseries.json'))
EDG=[(11,12),(11,13),(13,15),(12,14),(14,16),(11,23),(12,24),(23,24),(23,25),(25,27),(24,26),(26,28),(27,29),(29,31),(28,30),(30,32)]
R={12,14,16,24,26,28,30,32}
cap=cv2.VideoCapture(V); fps=cap.get(cv2.CAP_PROP_FPS)
def frame(i,t):
    d=json.load(open(f'{S}/pose/s{i}.json')); F=d['frames']; T=np.array([f['t'] for f in F])
    cap.set(cv2.CAP_PROP_POS_FRAMES,int(round(t*fps))); ok,fr=cap.read()
    P=np.array(F[int(np.argmin(abs(T-t)))]['img'])
    for u,v in EDG:
        c=(0,140,255) if u in R and v in R else (255,200,0)
        cv2.line(fr,tuple(P[u,:2].astype(int)),tuple(P[v,:2].astype(int)),c,5)
    for q in [11,12,13,14,15,16,23,24,25,26,27,28]: cv2.circle(fr,tuple(P[q,:2].astype(int)),8,(255,255,255),-1)
    return cv2.cvtColor(fr[0:820,230:1130],cv2.COLOR_BGR2RGB)
cols=[('準備/引拍開始','back',0),('頂點/放球','top',0),('下揮 -100ms','impact',-0.8),('擊球','impact',0),('隨揮 +100ms','impact',0.8),('收拍','finish',0)]
fig,ax=plt.subplots(1,6,figsize=(18,4.3))
vt=TS['1']['video_t']
for c,(n,k,o) in enumerate(cols):
    ax[c].imshow(frame(1,vt[k]+o)); ax[c].set_title(n,fontsize=14); ax[c].axis('off')
plt.tight_layout(); plt.savefig(O+'/serve1_phases_skeleton.jpg',dpi=80); plt.close()
fig,ax=plt.subplots(2,6,figsize=(18,8.6))
for i in range(1,7):
    vt=TS[str(i)]['video_t']
    ax[0,i-1].imshow(frame(i,vt['impact'])); ax[0,i-1].set_title(f'第{i}球 擊球',fontsize=14); ax[0,i-1].axis('off')
    ax[1,i-1].imshow(frame(i,vt['top'])); ax[1,i-1].set_title(f'第{i}球 頂點',fontsize=14); ax[1,i-1].axis('off')
plt.tight_layout(); plt.savefig(O+'/impact_top_skeleton.jpg',dpi=80); plt.close()
# per-serve radar-ish bar comparison
import pandas as pd
df=pd.read_csv(O+'/metrics.csv',index_col=0)
fig,axs=plt.subplots(1,4,figsize=(16,3.8))
for a,(c,t) in zip(axs,[('ball_kmh','出球速度 km/h (下限)'),('wri_v','手腕峰值速度 m/s'),('sho_turn_back_top','引拍轉肩 °'),('sho_turn_imp_fin','擊球後才轉的肩 °')]):
    a.bar(range(1,7),df[c],color=['#1f77b4','#ff7f0e','#2ca02c','#d62728','#9467bd','#8c564b']); a.set_title(t,fontsize=13); a.set_xticks(range(1,7)); a.set_xticklabels([f'{i}' for i in range(1,7)]); a.set_xlabel('球次')
    lo=df[c].min(); a.set_ylim(lo*0.8,df[c].max()*1.05); a.grid(alpha=.3,axis='y')
plt.tight_layout(); plt.savefig(O+'/per_serve_bars.png',dpi=90); plt.close()
print('ok')
