"""Fit a cubic-bezier move to tracked samples.
value(t) = v0 + (v1-v0) * ease((t - start)/dur), ease = CSS cubic-bezier(x1,y1,x2,y2).
t is in reel frames (29.97 fps). y1/y2 may leave 0..1 (overshoot / anticipation)."""
import numpy as np
from scipy.optimize import least_squares

NAMED={'linear':(0,0,1,1),'ease':(.25,.1,.25,1),'ease-out':(0,0,.58,1),'ease-in-out':(.42,0,.58,1),
 'easeOutCubic':(.33,1,.68,1),'easeInOutCubic':(.65,0,.35,1),'easeOutQuart':(.25,1,.5,1),
 'easeOutExpo':(.16,1,.3,1),'easeOutBack':(.34,1.56,.64,1),'material-std':(.2,0,0,1),
 'material-emph-decel':(.05,.7,.1,1),'easeInCubic':(.32,0,.67,0)}

def bez(u,x1,y1,x2,y2):
    u=np.clip(np.asarray(u,float),0,1); t=u.copy()
    for _ in range(30):  # Newton on x(t)=u, then bisection-safe clamp
        x=3*(1-t)**2*t*x1+3*(1-t)*t*t*x2+t**3
        dx=3*(1-t)**2*x1+6*(1-t)*t*(x2-x1)+3*t*t*(1-x2)
        t=np.clip(t-(x-u)/np.where(np.abs(dx)<1e-6,1e-6,dx),0,1)
    return 3*(1-t)**2*t*y1+3*(1-t)*t*t*y2+t**3

def model(p,t,v0=None,v1=None):
    s,d,x1,y1,x2,y2=p[:6]
    k=6; a=v0 if v0 is not None else p[k]; k+= v0 is None
    b=v1 if v1 is not None else p[k]
    return a+(b-a)*bez((np.asarray(t)-s)/d,x1,y1,x2,y2)

def fit(t,v,v0=None,v1=None,start=None,dur=None):
    t=np.asarray(t,float); v=np.asarray(v,float)
    a=v[0] if v0 is None else v0; b=v[-1] if v1 is None else v1
    moving=np.where(np.abs(v-a)>0.02*abs(b-a)+1e-9)[0]
    s0=t[max(moving[0]-1,0)] if start is None and len(moving) else (start or t[0])
    e0=t[moving[-1]] if len(moving) else t[-1]
    d0=dur or max(e0-s0,1)
    best=None
    for name,c in NAMED.items():
        for ds in (-1,0,1):
          for dd in (0.8,1,1.3):
            p0=[s0+ds,d0*dd,*c]+([] if v0 is not None else [a])+([] if v1 is not None else [b])
            lo=[t[0]-30,0.5,0,-1.5,0,-1.5]+([-np.inf] if v0 is None else [])+([-np.inf] if v1 is None else [])
            hi=[t[-1]+5,200,1,2.5,1,2.5]+([np.inf] if v0 is None else [])+([np.inf] if v1 is None else [])
            p0=np.clip(p0,np.array(lo)+1e-6,np.array(hi)-1e-6)
            r=least_squares(lambda p:model(p,t,v0,v1)-v,p0,bounds=(lo,hi))
            if best is None or r.cost<best[0].cost: best=(r,name)
    r=best[0]; res=model(r.x,t,v0,v1)-v
    p=r.x
    k=6; A=v0 if v0 is not None else p[k]; k+= v0 is None
    B=v1 if v1 is not None else p[k]
    out=dict(start=float(p[0]),frames=float(p[1]),bezier=[round(float(x),3) for x in p[2:6]],
             v0=float(A),v1=float(B),max_err=float(np.abs(res).max()),rms=float(np.sqrt((res**2).mean())),n=len(t))
    u=np.linspace(0,1,101); fb=bez(u,*p[2:6])
    out['closest']=min(NAMED,key=lambda k:np.abs(bez(u,*NAMED[k])-fb).max())
    return out

def selftest():
    rng=np.random.default_rng(1)
    true=(.16,1,.3,1); s,d,a,b=10.0,20.0,100.0,700.0
    # reel-style sampling: new content on frame offsets 9,0,2,4,6 of every 10
    frames=[f for f in range(0,60) if f%10 in (9,0,2,4,6)]
    v=a+(b-a)*bez((np.array(frames)-s)/d,*true)+rng.normal(0,.3,len(frames))
    o=fit(frames,v)
    u=np.linspace(0,1,101); err=np.abs(bez(u,*o['bezier'])-bez(u,*true)).max()
    shape_px=err*(b-a)
    print('selftest',o,'curve err',round(err,4),'=',round(shape_px,2),'px')
    # what matters for the copy: value error at every 29.97 frame
    ff=np.arange(0,60); dv=np.abs(model([o['start'],o['frames'],*o['bezier']],ff,a,b)-(a+(b-a)*bez((ff-s)/d,*true)))
    print('max px error on every frame',round(dv.max(),2))
    assert dv.max()<3, 'fit does not reproduce the move'
if __name__=='__main__': selftest()
