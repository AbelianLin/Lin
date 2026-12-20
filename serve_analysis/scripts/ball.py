import json, numpy as np, sys
from collections import Counter
i=int(sys.argv[1]); a,b=float(sys.argv[2]),float(sys.argv[3])
d=json.load(open(f'/tmp/claude-0/s/662561404551/scratchpad/pose/s{i}.json'))
F=d['frames']
# static blobs: quantized positions appearing often
c=Counter()
for f in F:
    for x,y,s in f['balls']: c[(int(x//12),int(y//12))]+=1
static={k for k,v in c.items() if v>len(F)*0.15}
for f in F:
    if not(a<=f['t']<=b): continue
    mv=[(round(x),round(y),s) for x,y,s in f['balls'] if (int(x//12),int(y//12)) not in static]
    w=f['img'][16][:2] if 'img' in f else None
    hip=f['img'][24][1] if 'img' in f else None
    print('%.2f'%f['t'], 'Rwrist',[round(v) for v in w], 'Rhip_y',round(hip), mv)
