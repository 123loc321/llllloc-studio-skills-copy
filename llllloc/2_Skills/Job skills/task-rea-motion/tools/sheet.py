# usage: sheet.py framesdir start end step cols out [x0 y0 x1 y1 crop]
import cv2,sys,numpy as np
d,a,b,s,c,out=sys.argv[1],*map(int,sys.argv[2:6]),sys.argv[6]
crop=list(map(int,sys.argv[7:11])) if len(sys.argv)>7 else None
ims=[]
for i in range(a,b+1,s):
    im=cv2.imread(f'{d}/f_{i:04d}.png')
    if crop: im=im[crop[1]:crop[3],crop[0]:crop[2]]
    w=384; im=cv2.resize(im,(w,int(im.shape[0]*w/im.shape[1])))
    cv2.putText(im,str(i),(5,24),0,0.8,(0,0,255),2); ims.append(im)
while len(ims)%c: ims.append(np.zeros_like(ims[0]))
rows=[np.hstack(ims[r:r+c]) for r in range(0,len(ims),c)]
cv2.imwrite(out,np.vstack(rows))
