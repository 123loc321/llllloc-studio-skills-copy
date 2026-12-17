# usage: python3 -I sheet.py out.jpg title < lines   ; each line: image_path_or_url<TAB>label
import sys, io, urllib.request
from PIL import Image, ImageDraw, ImageFont
out, title = sys.argv[1], sys.argv[2]
rows=[l.rstrip('\n').split('\t',1) for l in sys.stdin if l.strip()]
W,H,C=480,270,3
try: f=ImageFont.truetype('/System/Library/Fonts/Helvetica.ttc',17); ft=ImageFont.truetype('/System/Library/Fonts/Helvetica.ttc',26)
except: f=ft=ImageFont.load_default()
n=len(rows); r=(n+C-1)//C
sheet=Image.new('RGB',(C*W+(C+1)*10, r*(H+36)+(r+1)*10+50),(14,20,40))
d=ImageDraw.Draw(sheet); d.text((12,12),title,fill=(0,176,240),font=ft)
for i,(src,lab) in enumerate(rows):
    try:
        data=urllib.request.urlopen(src,timeout=30).read() if src.startswith('http') else open(src,'rb').read()
        im=Image.open(io.BytesIO(data)).convert('RGB'); im.thumbnail((W,H))
    except Exception as e:
        im=Image.new('RGB',(W,H),(60,0,0))
    x=10+(i%C)*(W+10); y=60+(i//C)*(H+46)
    sheet.paste(im,(x+(W-im.width)//2,y+(H-im.height)//2))
    d.text((x,y+H+6),f"{i+1}. {lab}"[:58],fill=(255,255,255),font=f)
sheet.save(out,quality=88); print("OK",out,n)
