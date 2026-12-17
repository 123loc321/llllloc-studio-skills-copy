"""Whole-frame mean difference per frame -> diffs.txt (cuts are big jumps, holds are near 0). Run: python cuts.py"""
from common import *
prev=None; out=[]
for i in range(1,N+1):
    g=cv2.cvtColor(cv2.resize(frame(i),(479,270)),cv2.COLOR_BGR2GRAY).astype(float)
    if prev is not None: out.append(f'{i} {np.abs(g-prev).mean():.2f}')
    prev=g
open(os.path.join(ROOT,'diffs.txt'),'w').write('\n'.join(out)+'\n'); print('wrote diffs.txt; biggest jumps:',sorted(out,key=lambda l:-float(l.split()[1]))[:12])
