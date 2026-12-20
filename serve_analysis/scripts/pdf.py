import pandas as pd
from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.lib.units import mm
from reportlab.lib.styles import ParagraphStyle
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, Image, PageBreak, KeepTogether
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from PIL import Image as PI
pdfmetrics.registerFont(TTFont('W','/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc',subfontIndex=0))
O='/home/user/Lin/serve_analysis'
C1=colors.HexColor('#1F4E79'); C2=colors.HexColor('#D9E2F3'); GOOD=colors.HexColor('#E2F0D9'); BAD=colors.HexColor('#FBE5D6')
st=lambda n,**k: ParagraphStyle(n,fontName='W',wordWrap='CJK',**k)
H0=st('h0',fontSize=24,leading=32,textColor=C1,alignment=1)
H1=st('h1',fontSize=16,leading=22,textColor=C1,spaceBefore=10,spaceAfter=6)
H2=st('h2',fontSize=12.5,leading=18,textColor=C1,spaceBefore=8,spaceAfter=4)
B=st('b',fontSize=10,leading=15.5,spaceAfter=4)
SM=st('sm',fontSize=8.5,leading=12,textColor=colors.HexColor('#555555'))
TC=st('tc',fontSize=8.5,leading=11.5)
TH=st('th',fontSize=8.5,leading=11.5,textColor=colors.white)
CAP=st('cap',fontSize=8.5,leading=12,textColor=colors.HexColor('#555555'),alignment=1,spaceAfter=8)
W=A4[0]-36*mm
def P(t,s=B): return Paragraph(t,s)
def img(p,w=W,cap=None):
    a,b=PI.open(p).size; out=[Image(p,width=w,height=w*b/a)]
    if cap: out.append(P(cap,CAP))
    return out
def tbl(rows,cw=None,hl=None):
    data=[[P(str(c),TH if r==0 else TC) for c in row] for r,row in enumerate(rows)]
    t=Table(data,colWidths=cw,repeatRows=1)
    s=[('BACKGROUND',(0,0),(-1,0),C1),('GRID',(0,0),(-1,-1),0.4,colors.HexColor('#999999')),('VALIGN',(0,0),(-1,-1),'MIDDLE'),
       ('ROWBACKGROUNDS',(0,1),(-1,-1),[colors.white,colors.HexColor('#F3F6FA')]),('TOPPADDING',(0,0),(-1,-1),2.5),('BOTTOMPADDING',(0,0),(-1,-1),2.5)]
    for (r,c,col) in (hl or []): s.append(('BACKGROUND',(c,r),(c,r),col))
    t.setStyle(TableStyle(s)); return t
df=pd.read_csv(O+'/metrics.csv',index_col=0)
def row(name,col,fmt='{:.0f}',unit='',best=None):
    v=list(df[col]); m=sum(v)/6; import statistics as s; cv=s.stdev(v)/abs(m)*100
    return [name]+[fmt.format(x)+unit for x in v]+[fmt.format(m)+unit,f'{cv:.0f}%']
hdr=['指標','第1球','第2球','第3球','第4球','第5球','第6球','平均','CV']
cw=[44*mm]+[15*mm]*7+[11*mm]
story=[]
# ---- cover
story+= [Spacer(1,30*mm),P('匹克球發球<br/>動力鏈分析報告',H0),Spacer(1,6*mm),
  P('Pickleball Serve Kinetic-Chain Analysis',st('en',fontSize=13,alignment=1,textColor=colors.grey)),Spacer(1,12*mm)]
story+= img(O+'/serve1_phases_skeleton.jpg',W,'第 1 球（6 球中球速最快）的六個動作階段，附姿勢骨架（橘色＝右側／持拍側，藍色＝左側）')
story+= [Spacer(1,8*mm),tbl([['項目','內容'],['影片','DJI_20261220192254_0003_D.MP4（3 分 20 秒，1080p，240 fps 慢動作）'],
  ['分析對象','右手持拍，正面機位，共 6 次發球'],['分析方法','逐格球體追蹤、MediaPipe 姿勢估計（33 個關節點）、拋物線擬合、運動學計算'],
  ['報告日期','2026-12-20']],[30*mm,W-30*mm]),PageBreak()]
# ---- 1 summary
story+=[P('1. 結論摘要',H1),
 P('<b>一句話：</b>你的放球節奏和擊球點穩定得像機器一樣，但力量主要來自手臂從頭頂往下擺的大圓弧。軀幹的旋轉要到球已經離開拍面之後才達到最快，這部分力量沒有傳到球上。最值得改進的是<b>讓「骨盆 → 軀幹」的旋轉提早，在擊球前完成加速</b>。'),Spacer(1,3*mm)]
story.append(tbl([['','發現','證據（6 球平均）','信心'],
 ['○','節奏與擊球點非常穩定','放球到擊球 350±8 ms（CV 2%）；擊球高度 28±2 cm；放球高度 63±2 cm；站距 51±1.5 cm','高'],
 ['○','擊球點、手臂伸展、重心轉移、收拍平衡都到位','擊球點在前腳前方 23 cm；擊球時手肘 161°；重心到前腳 0.76；後腳跟離地 16 cm','高'],
 ['×1','轉體太晚，大部分旋轉發生在擊球後','擊球前：轉髖 26°、轉肩 52°；擊球後：轉髖 49°、轉肩 81°；肩的角速度峰值在擊球後 +120~160 ms','中高'],
 ['×2','動力鏈順序顛倒（「手打」）','峰值時間：手肘 -102 ms → 手腕 -60 ms → 肩 -26 ms → 骨盆 -22 ms（3 球的骨盆峰值在擊球後）','中'],
 ['×3','引拍時幾乎沒有轉肩蓄力','引拍時轉肩 18°、轉髖 10°，X-factor 約 9°','中'],
 ['×4','手腕在擊球前就減速','峰值約 10.5 m/s 出現在 -60 ms，擊球瞬間約 6–7 m/s','中'],
 ['×5','上半身往前衝、重心太早前移','頭部前移 31 cm，約為骨盆的 2 倍；舉拍到頂點時重心已移到 0.46','中']],
 [9*mm,45*mm,W-68*mm,14*mm],[(1,0,GOOD),(2,0,GOOD),(3,0,BAD),(4,0,BAD),(5,0,BAD),(6,0,BAD),(7,0,BAD)]))
story+=[Spacer(1,4*mm),P('2. 資料與方法',H1),P('2.1 關鍵發現：影片是 8 倍慢動作',H2),
 P('影片標示 30 fps，但球自由落體的加速度只有 70–74 px/s²。以匹克球直徑 74 mm（畫面中約 35.5 px，相當於 480 px/m）換算，真實重力應為 ≈ 4,700 px/s²；√(4707/73.8) = <b>7.99 倍</b>（第 2 球算出 8.26 倍，拋物線擬合殘差只有 0.2–0.8 px）。由此可知原始拍攝是 240 fps。<b>本報告所有時間都已換算成真實時間</b>，時間解析度為 1/240 秒 ≈ 4.2 ms。'),
 P('2.2 分析流程',H2),
 P('① <b>擊球瞬間</b>：以 HSV 顏色追蹤球，取球的水平速度突然暴增的那一格，6 球都已逐格目視確認（±1 格）。② <b>放球瞬間</b>：擬合下落軌跡的拋物線，取頂點（速度 = 0）。③ <b>姿勢</b>：MediaPipe Pose heavy 模型逐格取 2D 與 3D 關節點。④ <b>轉髖／轉肩</b>：左右髖（肩）連線在水平面上的角度。⑤ <b>重心</b>：骨盆中心在「後腳踝 → 前腳踝」連線上的比例（0 = 後腳，1 = 前腳）。⑥ <b>球速</b>：擊球後 10–13 格的球軌跡做線性擬合。'),
 P('2.3 限制',H2),
 P('• 只有正面一個機位，轉體角度依賴模型估計的深度，絕對值的誤差無法量化（經驗上大約 ±10°，但沒有驗證過）；<b>球與球之間的比較比絕對值可靠</b>。<br/>• 球速只算得到畫面平面內的分量，是<b>下限</b>。<br/>• 看不到球的落點，所以無法判斷哪一球的結果最好。<br/>• 樣本只有 6 球，相關係數都<b>未達統計顯著</b>（n=6 時需要 |r| > 0.81）。'),PageBreak()]
# ---- 3 video analysis
story+=[P('3. 影片分析：剪輯與關鍵影格',H1),
 P('影片中共辨識出 6 次發球，每一次都剪成獨立片段（原始慢動作版，以及加上骨架、階段標示和真實毫秒數的標註版）。'),
 tbl([['球次','擊球時間（影片）','片段檔案','骨架標註版'],['1','0:16.45','clips/serve1.mp4','clips/serve1_skeleton.mp4'],['2','0:42.88','clips/serve2.mp4','clips/serve2_skeleton.mp4'],
  ['3','1:40.43','clips/serve3.mp4','clips/serve3_skeleton.mp4'],['4','2:07.69','clips/serve4.mp4','clips/serve4_skeleton.mp4'],['5','2:50.40','clips/serve5.mp4','clips/serve5_skeleton.mp4'],['6','3:15.96','clips/serve6.mp4','clips/serve6_skeleton.mp4']],
  [15*mm,35*mm,(W-50*mm)/2,(W-50*mm)/2]),Spacer(1,4*mm)]
story+=img(O+'/keyframes_compare.jpg',W*0.92,'圖 1　6 球 × 6 個關鍵階段對照（各欄的時間點都相同，可以直接左右比較）')
story+=[PageBreak()]
story+=img(O+'/impact_top_skeleton.jpg',W,'圖 2　各球「擊球」（上排）與「頂點」（下排）的骨架。頂點時兩肩連線幾乎與鏡頭平行，代表胸口仍正對鏡頭，引拍時沒有轉肩')
story+=[P('<b>目視觀察（6 球共同的模式）</b>',H2),
 tbl([['階段','觀察','評價'],
 ['準備','雙腳寬站（約 51 cm），拍子在腰前，胸口正對鏡頭，重心偏後腳（0.34）','○ 穩定'],
 ['引拍','「風車式」大引拍：拍子從腰前往後、往上繞到頭頂後方；手臂完全伸直上舉，但胸口和兩肩仍然正對鏡頭','△ 手舉高了，但軀幹沒有轉'],
 ['放球','拍子到最高點前約 30 ms 放球，左手同時還握著一顆備用球','○ 時機一致'],
 ['下揮','手臂以大圓弧往下擺；重心往前移，前膝彎曲；上半身向目標方向傾倒','△ 手先走、身體後到'],
 ['擊球','擊球點離地 28 cm、在前腳前方約 23 cm；手臂接近伸直；後腳跟離地；拍頭朝下','○ 擊球點好 × 軀幹轉得不夠'],
 ['隨揮','擊球後 100 ms 胸口才大幅轉向目標','× 旋轉太晚'],
 ['收拍','拍子收到左肩上方，胸口朝向目標，後腳腳尖著地，軀幹直立','○ 平衡好，△ 高度不一致']],[18*mm,W-58*mm,40*mm]),PageBreak()]
# ---- 4 phase tables
story+=[P('4. 逐階段、逐球比較',H1),P('CV = 變異係數，越小越穩定。時間都是真實時間。',SM),P('4.1 時間結構',H2),
 tbl([hdr,row('引拍（開始→頂點）s','takeback_s','{:.3f}'),row('下揮（頂點→擊球）s','downswing_s','{:.3f}'),row('放球→擊球 s','release_to_imp_s','{:.3f}'),
      row('放球相對頂點 ms','release_vs_top_ms','{:.0f}'),row('隨揮（擊球→收拍）s','followthru_s','{:.3f}'),row('整個揮拍 s','total_s','{:.3f}')],cw,[(2,1,GOOD)]),
 P('拍子到最高點前約 30 ms 放球，6 球都一樣，所以擊球時間非常一致（放球到擊球 CV 只有 2%）。下揮時間越短，球速越快（r = -0.80，接近顯著）；第 1 球下揮最快（0.296 s），球速也最高。'),
 P('4.2 準備 → 引拍',H2),
 tbl([hdr,row('重心，準備時（0=後腳）','shift_ready','{:.2f}'),row('重心，頂點時','shift_top','{:.2f}'),row('引拍轉肩 °','sho_turn_back_top'),row('引拍轉髖 °','pel_turn_back_top'),
      row('頂點時 X-factor °','sep_top'),row('頂點時前膝角度 °','kneeL_top'),row('頂點時後膝角度 °','kneeR_top'),row('頂點時軀幹前傾 °','lean_top')],cw,[(3,1,GOOD),(4,1,GOOD),(6,1,GOOD)]),
 P('轉肩只有 18°、X-factor 約 9°，拍子的高度是靠手臂舉起來的。舉拍到頂點時重心已經從 0.34 移到 0.46，後腳沒有「坐住」。第 1 球的引拍轉體最多、前膝蹲最深（124°），也是球速最快的一球。'),
 P('X-factor 的正負號只代表方向，要看的是絕對值。',SM),PageBreak(),
 P('4.3 下揮 → 擊球',H2),
 tbl([hdr,row('頂點→擊球的轉髖 °','pel_turn_top_imp'),row('頂點→擊球的轉肩 °','sho_turn_top_imp'),row('骨盆最大角速度 °/s','pel_v'),row('肩最大角速度（擊球前）°/s','sho_v'),
      row('手腕最大速度 m/s','wri_v','{:.1f}'),row('擊球高度 m','contact_h_m','{:.2f}'),row('擊球點在前腳踝前方 m','contact_ahead_front_ankle_m','{:.2f}'),row('擊球時手肘 °','elbow_imp'),
      row('擊球時前膝 °','kneeL_imp'),row('擊球時後膝 °','kneeR_imp'),row('後腳跟離地 cm','heel_lift_cm'),row('擊球時軀幹前傾 °','lean_imp'),row('擊球時重心','shift_imp','{:.2f}'),
      row('頭部前移 cm','head_dx_cm'),row('頭部下降 cm','head_dy_cm'),row('出球速度 km/h（下限）','ball_kmh'),row('出球仰角 °','launch_deg','{:.1f}')],cw,
      [(16,1,GOOD),(16,2,BAD),(5,4,BAD),(7,5,BAD),(12,4,BAD),(17,5,BAD)]),
 P('○ 擊球點低且在身體前方，手臂接近伸直，後腳跟離地並轉動，重心有到前腳，而且都很穩定。<br/>× 擊球時身體大致仍正對鏡頭（圖 2 上排），要到隨揮才大幅轉向目標。<br/>× 頭部前移 31 cm，約是骨盆（約 16 cm）的 2 倍，代表上半身往前倒。第 4 球最明顯（前傾 29°、頭部下降 11 cm），手腕速度也最低。<br/>× 第 5 球的擊球點最靠近身體（15 cm），出球仰角最平（9.9°），等於球「吃進來」了，掛網風險較高（但看不到網，無法確認）。'),
 P('4.4 隨揮 → 收拍',H2),
 tbl([hdr,row('擊球後轉髖 °','pel_turn_imp_fin'),row('擊球後轉肩 °','sho_turn_imp_fin'),row('收拍手腕高於肩 cm','fin_wrist_above_sho_cm'),row('收拍軀幹前傾 °','lean_fin'),row('收拍時重心','shift_fin','{:.2f}')],cw,
     [(2,4,BAD),(2,5,BAD)]),
 P('收拍完整、平衡良好。但<b>擊球後的轉肩（81°）比擊球前（52°）還多</b>，這部分對球沒有任何貢獻。第 4、5 球擊球後轉得最多，球速卻不是最快的（擊球後轉肩量與球速 r = -0.35）。收拍高度 CV 達 39%，表示收拍是被帶過去的，而不是有意識地指向目標。'),PageBreak()]
story+=img(O+'/per_serve_bars.png',W,'圖 3　逐球比較：出球速度、手腕峰值速度、引拍轉肩、擊球後才轉的肩')
story+=[tbl([['球次','評語'],
 ['第 1 球','最佳（82 km/h）：引拍轉體最多（肩 23°、髖 13°）、前膝蹲最深、下揮最快、骨盆峰值最早（-75 ms）。<b>請以這一球作為改動作的參考</b>'],
 ['第 2 球','最慢（68 km/h）：肩的角速度最低（504°/s），放球時機最接近頂點（-17 ms）'],
 ['第 3 球','76 km/h，仰角最高（15.4°）；擊球前轉肩最多（58°），但骨盆峰值落在擊球後（+29 ms）'],
 ['第 4 球','71 km/h，手腕速度最低（9.2 m/s）；上半身前傾最多（29°），頭部下降 11 cm；擊球後才轉肩 94°，力量浪費最多'],
 ['第 5 球','76 km/h，但擊球點最靠近身體（15 cm）、仰角最平（9.9°）；骨盆角速度最低（317°/s），峰值在擊球後'],
 ['第 6 球','77 km/h；引拍轉體最少（肩 14°、髖 7°），頂點時前傾最大（28°）；骨盆峰值在擊球後']],[18*mm,W-18*mm],[(1,0,GOOD),(2,0,BAD),(4,0,BAD)]),PageBreak()]
# ---- 5 kinetic chain
story+=[P('5. 動力鏈分析（Kinetic Chain）',H1),P('5.1 第一性原理',H2),
 P('• 出球速度 ≈ 拍面在擊球瞬間的速度 × 擊球效率（擊中甜蜜點、拍面角度）。<br/>• 拍面速度來自各身體環節的<b>速度疊加</b>：腿和骨盆質量大、角速度小，手和拍子質量小、速度快。<br/>• 能量要從大環節傳到小環節，必須依照 <b>地面 → 腿 → 骨盆 → 軀幹 → 上臂 → 前臂/手腕 → 拍</b> 的順序，每一節的速度峰值都比前一節晚一點，而最後一節的峰值要剛好落在擊球瞬間。<br/>• 如果骨盆、軀幹在擊球後才轉到最快，它的能量就傳不到球上，只會消耗在收拍。'),
 P('5.2 實測結果',H2)]
story+=img(O+'/kinetic_chain_sequence.png',W*0.9,'圖 4　各環節速度峰值的時間（黑線＝平均，每個點＝一球）')
story+=[tbl([['環節','實測峰值時間','理想'],['骨盆','-22 ms（-75 ~ +29；3 球在擊球後）','最早，約 -80 ~ -60 ms'],['肩/軀幹','-26 ms（擊球前的局部峰值；真正的最大值在 +120~160 ms）','第二'],
 ['手肘','-102 ms（最早）','第三'],['手腕','-60 ms','最晚，接近 0 ms']],[25*mm,W-70*mm,45*mm],[(3,1,BAD),(1,1,BAD)]),PageBreak()]
story+=img(O+'/kinematics_curves.png',W,'圖 5　骨盆角速度、軀幹角速度、手腕速度與重心位置的時間曲線（虛線＝擊球瞬間）')
story+=[P('<b>曲線解讀</b>',H2),
 P('① <b>骨盆</b>：約在 -80 ms 出現 ~400°/s 的峰值，但擊球前就掉下來，擊球後又出現第二個峰值：髖有啟動，但沒有一路帶到擊球。<br/>② <b>軀幹</b>：擊球前一直停在 400–600°/s，<b>真正的最大值（1000–1400°/s）在擊球後 120–160 ms</b>，這是最關鍵的發現。<br/>③ <b>手腕</b>：下揮的峰值在 -100 ~ -50 ms，擊球瞬間已經掉到約 6–7 m/s，表示手臂圓弧在到達最低點之前就已經最快。（約 -560 ms 的尖峰是舉拍動作，加上部分偵測雜訊。）<br/>④ <b>重心</b>：從 -550 ms 開始平順地前移，-30 ms 時到達 0.83；轉移量足夠，但起步太早（引拍還沒完成就開始移）。'),
 P('<b>結論：實際順序是 手肘 → 手腕 → 肩 → 骨盆，剛好和理想順序相反。</b>力量主要來自手臂從頭頂往下甩的大圓弧，軀幹則是被手帶著轉。「軀幹在擊球後才轉最快」有兩組獨立證據支持：角速度曲線，以及擊球前後轉體角度的比較（52° 對 81°）。手腕速度會受到動態模糊影響，信心為「中」。'),PageBreak()]
# ---- 6 pros/cons
story+=[P('6. 優缺點總整理',H1),
 tbl([['優點（要保留）','數據'],['放球高度一致','63 ± 2 cm'],['放球時機一致','頂點前約 30 ms'],['放球到擊球的時間極穩定','350 ± 8 ms（CV 2%）'],['擊球高度一致、合規','離地 28 ± 2 cm（遠低於腰部）'],
  ['擊球點在身體前方','前腳踝前方 23 cm'],['站姿穩定','站距 51 ± 1.5 cm'],['擊球時手臂伸展','手肘 161 ± 3°'],['重心有轉移到前腳','擊球時 0.76，收拍時 0.78'],['後腳有推蹬、轉動','後腳跟離地 16 cm'],['收拍平衡','軀幹直立（前傾 4°）、胸口朝向目標']],[W*0.55,W*0.45]),Spacer(1,4*mm),
 tbl([['缺點（要改進）','數據','影響'],['軀幹在擊球後才轉最快','擊球後轉肩 81° > 擊球前 52°','力量浪費在收拍'],['動力鏈順序顛倒','手肘 -102 → 骨盆 -22 ms','手打，球速有天花板，手臂負擔大'],
  ['引拍沒有轉體蓄力','轉肩 18°、X-factor 9°','沒有彈性能量可以釋放'],['引拍時重心太早前移','頂點時 0.46','後腳沒有蓄力'],['擊球前手腕減速','峰值在 -60 ms','擊球瞬間拍速下降'],
  ['上半身前衝','頭部前移 31 cm','擊球的穩定性和準度'],['收拍高度不一致','CV 39%','方向控制']],[W*0.33,W*0.35,W*0.32]),Spacer(1,4*mm),
 P('<b>規則提醒</b>：6 球都是放球後不落地直接擊打。按 USA Pickleball 規則，這屬於「截擊式發球（volley serve）」，而不是「落地發球（drop serve）」，需要符合三個條件：① 手臂以向上弧線揮動 ○；② 擊球點低於腰部 ○（28 cm）；③ 擊球瞬間拍頭不可高於手腕 ○。依影像判斷是合法的。我不確定最新版規則條文的完整措辭，比賽前請以當年度的官方規則書為準。'),PageBreak()]
# ---- 7 improvements
story+=[P('7. 改善建議（依優先順序）',H1),
 P('先講不知道的：我<b>沒有</b>匹克球發球各環節的公認標準數值（相關研究很少）。下面的「目標值」是依動力鏈原理，加上網球、高爾夫研究推估的<b>方向性目標</b>，不是驗證過的常模。',SM),Spacer(1,2*mm)]
recs=[('優先 1 ★★★　讓轉體「提早」，在擊球前完成加速','骨盆峰值 -80 ~ -50 ms；軀幹峰值 -40 ~ -15 ms；擊球前轉肩 ≥ 70°（目前 52°）；擊球後轉肩 ≤ 60°（目前 81°）',
  '① <b>頂點停頓練習</b>：在頂點停 1 秒（先不放球），用「皮帶扣轉向目標」啟動下揮，手臂先留在後面，感覺手是被身體拉下來的；熟練後再加入放球。<br/>② <b>雙手抱胸轉體</b>：不拿拍，用相同步法做「後腳推地 → 轉髖 → 轉肩」，強調髖比肩先轉。<br/>③ <b>彈力帶轉體</b>：彈力帶固定在後方，做慢速的轉髖帶肩。'),
 ('優先 2 ★★★　引拍時把軀幹轉進去，不只是把手舉高','引拍轉肩 ≥ 35~45°（目前 18°）；轉髖約 20°；X-factor 15~20°（目前 9°）',
  '引拍時前肩（左肩）往下巴收，胸口轉向後方；拍子<b>不一定要舉到頭頂</b>，可以改成收到後髖到肩的高度，用轉體取代舉臂。理由：風車式舉臂只是在垂直面上增加拍子的行程，貢獻的只有很小的重力位能，而且擊球前手臂會先減速。可以參考你的第 1 球。'),
 ('優先 3 ★★　引拍時重心留在後腳','頂點時重心 ≤ 0.35（目前 0.46），下揮時才轉移到 0.75~0.8',
  '引拍時後膝微蹲，「坐」在後腳上；放球的同時才開始推地前移。'),
 ('優先 4 ★★　揮「過」球，不要在擊球前減速','手腕速度峰值落在 -20 ~ 0 ms',
  '<b>甩毛巾或倒拿球拍空揮</b>，讓「咻」的聲音出現在擊球點或擊球點之後。收拍時拍面指向目標，停在頭部高度。'),
 ('優先 5 ★　頭部穩定，以身體中軸旋轉','頂點到擊球的頭部前移 ≤ 15~20 cm（目前 31 cm）',
  '擊球時眼睛停留在擊球點上，直到球離開拍面約 0.1 秒後再抬頭；想像頭頂有一根軸，身體繞著這根軸轉，而不是整個人往前倒。')]
for t,g,d in recs:
    story.append(KeepTogether([P(t,H2),tbl([['目標','方法 / 練習'],[g,d]],[W*0.32,W*0.68])]))
story+=[Spacer(1,3*mm),P('<b>要保留的優點（不要改壞）</b>：放球高度、放球時機、放球到擊球 350 ms 的節奏、擊球高度 28 cm、站距 51 cm。改動作時以這個節奏為基準，<b>一次只改一項</b>，每改一項就拍 15–20 球驗證。'),
 P('8. 建議的下一次拍攝與驗證',H1),
 tbl([['需要的條件','用途'],['側面或後方機位（底線延長線上），最好與正面同步拍攝','直接量測轉體角度，不必依賴模型估計的深度'],['球的落點（遠端攝影機，或記錄每球的落點／是否進區）','把動作和結果連起來'],
  ['測速槍球速','校正本報告估計的球速'],['你的發球目標（球速、深度、旋轉、穩定性）','不同目標的最佳動作不同'],['身體狀況（腰、膝、肩是否有傷）','決定轉體訓練的強度'],['改動作前後各 15–20 球','做有統計意義的前後比較']],[W*0.55,W*0.45]),
 Spacer(1,4*mm),P('附錄：完整逐球數據請見 metrics.csv；分析腳本放在 scripts/。',SM)]
def foot(c,d):
    c.saveState(); c.setFont('W',8); c.setFillColor(colors.grey)
    c.drawString(18*mm,10*mm,'匹克球發球動力鏈分析報告'); c.drawRightString(A4[0]-18*mm,10*mm,f'{d.page}'); c.restoreState()
doc=SimpleDocTemplate(O+'/發球動力鏈分析報告.pdf',pagesize=A4,leftMargin=18*mm,rightMargin=18*mm,topMargin=16*mm,bottomMargin=18*mm,title='匹克球發球動力鏈分析報告')
doc.build(story,onFirstPage=foot,onLaterPages=foot); print('built')
