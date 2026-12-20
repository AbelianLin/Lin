import sys, json, cv2, numpy as np, mediapipe as mp
from mediapipe.tasks.python import vision, BaseOptions
V, start, dur, out = sys.argv[1], float(sys.argv[2]), float(sys.argv[3]), sys.argv[4]
opts = vision.PoseLandmarkerOptions(base_options=BaseOptions(model_asset_path='/tmp/claude-0/s/662561404551/scratchpad/pose_heavy.task'),
        running_mode=vision.RunningMode.VIDEO, num_poses=1, min_pose_detection_confidence=0.5)
lm = vision.PoseLandmarker.create_from_options(opts)
cap = cv2.VideoCapture(V); fps = cap.get(cv2.CAP_PROP_FPS)
f0 = int(round(start*fps)); cap.set(cv2.CAP_PROP_POS_FRAMES, f0)
res = []
for k in range(int(dur*fps)):
    ok, fr = cap.read()
    if not ok: break
    t = (f0+k)/fps
    rgb = cv2.cvtColor(fr, cv2.COLOR_BGR2RGB)
    r = lm.detect_for_video(mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb), int(t*1000))
    # ball: yellow-green blobs
    hsv = cv2.cvtColor(fr, cv2.COLOR_BGR2HSV)
    m = cv2.inRange(hsv, (28, 90, 120), (45, 255, 255))
    n, lab, st, cen = cv2.connectedComponentsWithStats(m)
    balls = [[float(cen[i][0]), float(cen[i][1]), int(st[i][4])] for i in range(1, n) if 40 < st[i][4] < 2500]
    d = {'t': t, 'balls': balls}
    if r.pose_landmarks:
        d['img'] = [[p.x*fr.shape[1], p.y*fr.shape[0], p.visibility] for p in r.pose_landmarks[0]]
        d['world'] = [[p.x, p.y, p.z] for p in r.pose_world_landmarks[0]]
    res.append(d)
json.dump({'fps': fps, 'frames': res}, open(out, 'w'))
print(out, len(res))
