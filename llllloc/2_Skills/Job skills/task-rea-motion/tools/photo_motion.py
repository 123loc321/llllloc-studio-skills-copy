"""Estimate photo layer motion (scale + translation) per frame against a reference frame, with ECC.
Text/UI areas can be masked out. Output: frame, scale, tx, ty (reference-frame pixels; mapping ref->frame)."""
from common import *
def ecc(ref,img,mask=None,init=None):
    a=cv2.cvtColor(ref,cv2.COLOR_BGR2GRAY).astype(np.float32); b=cv2.cvtColor(img,cv2.COLOR_BGR2GRAY).astype(np.float32)
    a=cv2.GaussianBlur(a,(5,5),0); b=cv2.GaussianBlur(b,(5,5),0)
    W=np.eye(2,3,dtype=np.float32) if init is None else init.astype(np.float32)
    crit=(cv2.TERM_CRITERIA_EPS|cv2.TERM_CRITERIA_COUNT,200,1e-6)
    # pyramid: coarse to fine
    for s in (0.25,0.5,1.0):
        As=cv2.resize(a,None,fx=s,fy=s); Bs=cv2.resize(b,None,fx=s,fy=s)
        Ms=None if mask is None else cv2.resize(mask,None,fx=s,fy=s,interpolation=cv2.INTER_NEAREST)
        Ws=W.copy(); Ws[:,2]*=s
        _,Ws=cv2.findTransformECC(As,Bs,Ws,cv2.MOTION_AFFINE,crit,Ms,5)
        W=Ws.copy(); W[:,2]/=s
    return W
def params(W):
    sx=np.hypot(W[0,0],W[1,0]); sy=np.hypot(W[0,1],W[1,1]); rot=np.degrees(np.arctan2(W[1,0],W[0,0]))
    return sx,sy,rot,W[0,2],W[1,2]
if __name__=='__main__':
    import sys
    ref=int(sys.argv[1]); fr=list(map(int,sys.argv[2].split(',')))
    box=list(map(int,sys.argv[3].split(','))) if len(sys.argv)>3 else None  # x0,y0,x1,y1 region to IGNORE
    R=frame(ref); mask=np.full(R.shape[:2],255,np.uint8)
    if box: mask[box[1]:box[3],box[0]:box[2]]=0
    W=None
    for f in fr:
        W=ecc(R,frame(f),mask,W)
        sx,sy,rot,tx,ty=params(W); print(f,round(sx,5),round(sy,5),round(rot,3),round(tx,2),round(ty,2))
