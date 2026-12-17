"""Template tracker with sub-pixel peak. track(ref_frame, box, frames, search=pad) -> [(f, x, y, score)] (top-left of box)."""
from common import *
def subpx(r,x,y):
    def p(a,b,c):
        d=a-2*b+c; return 0 if d==0 else 0.5*(a-c)/d
    dx=p(r[y,x-1],r[y,x],r[y,x+1]) if 0<x<r.shape[1]-1 else 0
    dy=p(r[y-1,x],r[y,x],r[y+1,x]) if 0<y<r.shape[0]-1 else 0
    return x+dx,y+dy
def track(ref,box,frames,pad=120,mask=None,gray=True,prev_follow=True):
    x0,y0,x1,y1=box; R=frame(ref); T=R[y0:y1,x0:x1]
    if gray: T=cv2.cvtColor(T,cv2.COLOR_BGR2GRAY)
    out=[]; cx,cy=x0,y0
    for f in frames:
        I=frame(f); I=cv2.cvtColor(I,cv2.COLOR_BGR2GRAY) if gray else I
        sx0=max(int(cx-pad),0); sy0=max(int(cy-pad),0); sx1=min(int(cx+(x1-x0)+pad),I.shape[1]); sy1=min(int(cy+(y1-y0)+pad),I.shape[0])
        S=I[sy0:sy1,sx0:sx1]
        r=cv2.matchTemplate(S,T,cv2.TM_CCOEFF_NORMED,mask=mask)
        _,mx,_,loc=cv2.minMaxLoc(r); x,y=subpx(r,*loc)
        x+=sx0; y+=sy0; out.append((f,round(float(x),2),round(float(y),2),round(float(mx),3)))
        if prev_follow: cx,cy=x,y
    return out
