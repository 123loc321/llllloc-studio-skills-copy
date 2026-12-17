"""Pick the closest real font for a text line in the reference (his rule 8 Dec 2026: text is real text in an
installed or open-source font, never a cut-out matte).
Usage: python font_match.py "<exact text>" <crop.png> [--italic] [extra font files ...]
crop.png = a tight crop of that one line, text on a clean ground (over a photo: colour-key or matte it first).
The text is the minority class after Otsu.
Step 1 keeps the 60 fonts whose width/cap-height ratio is closest. Step 2 renders each at the fitted size and
letter-spacing and scores the overlap (IoU) with the crop, which also catches weight and shape.
Not installed? Download the open-source candidate (fonts.google.com) into the job's assets/fonts and pass it."""
import sys,glob,os,numpy as np,cv2
from PIL import Image,ImageDraw,ImageFont
text=sys.argv[1]; crop=cv2.imread(sys.argv[2],0); italic='--italic' in sys.argv
extra=[a for a in sys.argv[3:] if not a.startswith('--')]
_,m=cv2.threshold(crop,0,255,cv2.THRESH_BINARY+cv2.THRESH_OTSU)
if (m>0).mean()>0.5: m=255-m
ys,xs=np.nonzero(m); m=m[ys.min():ys.max()+1,xs.min():xs.max()+1]>0; H,W=m.shape
dirs=['/System/Library/Fonts','/System/Library/Fonts/Supplemental','/Library/Fonts',os.path.expanduser('~/Library/Fonts')]
files=list(dict.fromkeys(extra+[f for d in dirs for f in glob.glob(d+'/**/*.[ot]t[fc]',recursive=True)]))
def render(f,idx,size,ls):
    F=ImageFont.truetype(f,size,index=idx); x=0; im=Image.new('L',(int(W*1.6)+200,int(H*3)+50),0); d=ImageDraw.Draw(im)
    for ch in text: d.text((x+20,20),ch,font=F,fill=255); x+=F.getlength(ch)+ls
    a=np.array(im)>127; ys,xs=np.nonzero(a); return a[ys.min():ys.max()+1,xs.min():xs.max()+1] if len(xs) else None
cand=[]
for f in files:
    for idx in range(12):
        try:
            F=ImageFont.truetype(f,200,index=idx); fam,sty=F.getname()
            if italic!=('italic' in sty.lower() or 'oblique' in sty.lower()): continue
            r=render(f,idx,200,0)
            if r is None: continue
            size=200*H/r.shape[0]; ls=(W-r.shape[1]*size/200)/max(len(text)-1,1)
            cand.append((abs(ls)/size,fam,sty,size,ls,f,idx))
        except Exception: break
out=[]
for _,fam,sty,size,ls,f,idx in sorted(cand)[:60]:
    try:
        r=render(f,idx,int(round(size)),ls)
        r=cv2.resize(r.astype(np.uint8),(W,H),interpolation=cv2.INTER_NEAREST)>0
        out.append(((r&m).sum()/max((r|m).sum(),1),fam,sty,round(size,1),round(ls,2),f,idx))
    except Exception: pass
for r in sorted(out,reverse=True)[:8]: print(f'IoU {r[0]:.3f} | {r[1]} {r[2]} | size {r[3]} px | letter-spacing {r[4]} px | {r[5]}#{r[6]}')
