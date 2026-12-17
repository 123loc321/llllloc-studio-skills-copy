"""Shared helpers. Paths come from job.json beside this file:
{"frames": "<abs folder of f_0001.png ...>", "renders": "<abs HyperFrames renders folder>", "n_frames": 480}"""
import cv2,numpy as np,json,os
ROOT=os.path.dirname(os.path.abspath(__file__))
JOB=json.load(open(os.path.join(ROOT,'job.json')))
FR=JOB['frames']; N=int(JOB['n_frames'])
def frame(i,d=FR): return cv2.imread(f'{d}/f_{i:04d}.png')
def unique_frames(thr=0.25):
    """Approximate: whole-frame diff misses small elements and catches grain. Use each element's own track for its samples."""
    d=dict((int(a),float(b)) for a,b in (l.split() for l in open(os.path.join(ROOT,'diffs.txt'))))
    return [1]+[i for i in range(2,N+1) if d[i]>thr]
def edge_x(row, thr=40):
    """Sub-pixel x positions of strong colour edges along one image row."""
    g=np.abs(np.diff(row.astype(float),axis=0)).sum(1)
    xs=[x for x in range(1,len(g)-1) if g[x]>thr and g[x]>=g[x-1] and g[x]>=g[x+1]]
    out=[]
    for x in xs:
        a,b,c=g[x-1],g[x],g[x+1]; den=a-2*b+c
        out.append(x+0.5+(0.5*(a-c)/den if den else 0))
    return out
def cadence(samples, period=10):
    """Print where an element's samples land in the frame cycle. A fixed set of offsets = a lower source frame rate.
    Then test the clock: fit once on display frames and once on an even grid; the lower error wins."""
    offs=sorted(set(f%period for f in samples)); print('offsets mod',period,offs); return offs
