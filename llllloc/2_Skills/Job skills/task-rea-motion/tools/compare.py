"""Compare a render (PNG sequence, frame_000001 = reel frame 1) with the reel.
hold(n): reel frame n shows the sample first shown at frame h<=n; the held render uses render frame h."""
from common import *
from skimage.metrics import structural_similarity as ssim
import json,sys,csv
RD=JOB['renders']
def rframe(n,run):
    im=cv2.imread(f'{RD}/{run}/frame_{n:06d}.png',cv2.IMREAD_UNCHANGED)
    if im.shape[2]==4:
        a=im[...,3:4]/255.0; im=(im[...,:3]*a).astype(np.uint8)
    return im
def holdmap(new_frames,first,last):
    h={}; cur=first
    s=set(new_frames)
    for n in range(first,last+1):
        if n in s: cur=n
        h[n]=cur
    return h
def score(a,b,mask=None):
    ga=cv2.cvtColor(a,cv2.COLOR_BGR2GRAY); gb=cv2.cvtColor(b,cv2.COLOR_BGR2GRAY)
    s,full=ssim(ga,gb,full=True,data_range=255)
    if mask is not None: s=float(full[mask==0].mean())
    return float(s)
