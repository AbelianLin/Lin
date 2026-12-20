import json, cv2, numpy as np, subprocess, sys
S='/tmp/claude-0/s/662561404551/scratchpad'; O='/home/user/Lin/serve_analysis'
V='/mnt/user-data/uploads/78d462e4-ea97-41d1-91ab-55f8fe17e7de/DJI_20261220192254_0003_D.MP4'
TS=json.load(open(S+'/timeseries.json')); SL=8.0
EDG=[(11,12),(11,13),(13,15),(12,14),(14,16),(11,23),(12,24),(23,24),(23,25),(25,27),(24,26),(26,28),(27,29),(29,31),(28,30),(30,32)]
i=sys.argv[1]; ts=TS[i]; vt=ts['video_t']; imp=vt['impact']
a=vt['back']-1.5; b=min(vt['finish']+1.5,199.9)
# plain clip (H.264, original slow motion)
subprocess.run(['ffmpeg','-v','error','-y','-ss',f'{a:.3f}','-to',f'{b:.3f}','-i',V,'-map','0:v:0','-c:v','libx264','-crf','23','-preset','medium','-pix_fmt','yuv420p','-movflags','+faststart',f'{O}/clips/serve{i}.mp4'],check=True)
d=json.load(open(f'{S}/pose/s{i}.json')); F=d['frames']; T=np.array([f['t'] for f in F])
cap=cv2.VideoCapture(V); fps=cap.get(cv2.CAP_PROP_FPS); cap.set(cv2.CAP_PROP_POS_FRAMES,int(round(a*fps)))
p=subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','bgr24','-s','1280x720','-r',str(fps),'-i','-','-c:v','libx264','-crf','23','-pix_fmt','yuv420p','-movflags','+faststart',f'{O}/clips/serve{i}_skeleton.mp4'],stdin=subprocess.PIPE)
ph=[('準備',-99),('引拍',vt['back']),('頂點/放球',vt['top']),('下揮',vt['top']+0.3),('擊球',imp-0.02),('隨揮',imp+0.15),('收拍',vt['finish'])]
for k in range(int((b-a)*fps)):
    ok,fr=cap.read()
    if not ok: break
    t=(int(round(a*fps))+k)/fps
    j=int(np.argmin(abs(T-t)))
    if abs(T[j]-t)<0.02 and 'img' in F[j]:
        P=np.array(F[j]['img'])
        for u,v in EDG:
            c=(0,140,255) if u in (12,14,16,24,26,28,30,32) and v in (12,14,16,24,26,28,30,32) else (255,200,0)
            cv2.line(fr,tuple(P[u,:2].astype(int)),tuple(P[v,:2].astype(int)),c,4)
        for q in [11,12,13,14,15,16,23,24,25,26,27,28]: cv2.circle(fr,tuple(P[q,:2].astype(int)),7,(255,255,255),-1)
    lab=[n for n,s in ph if t>=s][-1]
    rel=(t-imp)/SL*1000
    fr=cv2.resize(fr,(1280,720))
    # text via putText (ASCII) + phase in English mapping
    en={'準備':'READY','引拍':'TAKEBACK','頂點/放球':'TOP / DROP','下揮':'DOWNSWING','擊球':'IMPACT','隨揮':'FOLLOW-THROUGH','收拍':'FINISH'}[lab]
    cv2.rectangle(fr,(0,0),(1280,60),(0,0,0),-1)
    cv2.putText(fr,f'Serve {i}   {en}',(20,42),cv2.FONT_HERSHEY_SIMPLEX,1.2,(0,255,255),3)
    cv2.putText(fr,f'real t = {rel:+5.0f} ms (vs impact)   8x slow-mo',(640,42),cv2.FONT_HERSHEY_SIMPLEX,0.85,(255,255,255),2)
    if abs(t-imp)<0.05: cv2.rectangle(fr,(0,0),(1279,719),(0,0,255),12)
    p.stdin.write(fr.tobytes())
p.stdin.close(); p.wait(); print('done',i)
