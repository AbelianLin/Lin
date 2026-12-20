import json, numpy as np
from collections import Counter
out={}
for i in range(1,7):
    d=json.load(open(f'/tmp/claude-0/s/662561404551/scratchpad/pose/s{i}.json')); F=d['frames']
    c=Counter()
    for f in F:
        for x,y,s in f['balls']: c[(int(x//12),int(y//12))]+=1
    static={k for k,v in c.items() if v>len(F)*0.15}
    T=[f['t'] for f in F]; B=[]
    for f in F:
        mv=[(x,y,s) for x,y,s in f['balls'] if (int(x//12),int(y//12)) not in static and s>150]
        B.append(max(mv,key=lambda z:z[2]) if mv else None)
    imp=None
    for k in range(1,len(F)-3):
        if all(B[k+j] and B[k+j-1] and B[k+j][0]-B[k+j-1][0]>20 for j in range(3)):
            imp=k-1; break
    print(i,'impact t=%.3f'%T[imp], 'ball', [round(v) for v in B[imp][:2]])
    out[i]=T[imp]
json.dump(out,open('/tmp/claude-0/s/662561404551/scratchpad/impacts.json','w'))
