# Builds one labelled contact sheet per beat folder and STOCK-INDEX.md from every mp4 in STOCK/<beat>/.
# Run: python3 -P build_index.py <STOCK folder>   (needs ffmpeg, ffprobe, Pillow; optional <STOCK>/_INDEX/magnific_urls.tsv and clip_notes.tsv)
import os, re, json, subprocess, io, sys
from PIL import Image, ImageDraw, ImageFont
ROOT = os.path.abspath(sys.argv[1]) if len(sys.argv) > 1 else os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = next((d for d in (os.path.join(ROOT,"_INDEX"), os.path.join(ROOT,"_SCRIPTS")) if os.path.isdir(d)), os.path.join(ROOT,"_INDEX"))
F = '/System/Library/Fonts/Helvetica.ttc'
f16, f26 = ImageFont.truetype(F, 16), ImageFont.truetype(F, 26)
def probe(p):
    j = json.loads(subprocess.run(['ffprobe','-v','error','-select_streams','v:0','-show_entries',
        'stream=codec_name,width,height,r_frame_rate:format=duration','-of','json',p],capture_output=True,text=True).stdout)
    s = j['streams'][0]; n,d = s['r_frame_rate'].split('/'); 
    return dict(codec=s['codec_name'], w=s['width'], h=s['height'], fps=round(int(n)/int(d),3), dur=float(j['format']['duration']))
def frame(p, t):
    out = subprocess.run(['ffmpeg','-v','error','-ss',str(t),'-i',p,'-frames:v','1','-vf','scale=420:-2','-f','image2pipe','-vcodec','mjpeg','-'],capture_output=True).stdout
    return Image.open(io.BytesIO(out)).convert('RGB')
MAG = {}
_mf = os.path.join(DATA, 'magnific_urls.tsv')
if os.path.exists(_mf):
    for l in open(_mf):
        c = l.rstrip('\n').split('\t')
        if len(c) > 1: MAG[c[0]] = c[1]
def src(name):
    m = re.search(r'_YouTube_([A-Za-z0-9_-]{11})(?=_|\.)', name) and ('YouTube', re.search(r'_YouTube_([A-Za-z0-9_-]{11})(?=_|\.)', name).group(1))
    if not m:
        mm = re.search(r'_(Magnific|Pexels|Mixkit|Envato|Pixabay)_([A-Za-z0-9-]+)', name)
        if not mm: return ('?','?','?')
        m = mm.groups()
    s, i = m
    url = {'Magnific': MAG.get(i, f'Magnific stock video id {i}'),
           'YouTube': f'https://www.youtube.com/watch?v={i}', 'Pexels': f'https://www.pexels.com/video/{i}/',
           'Mixkit': f'https://mixkit.co/free-stock-video/{i}/', 'Envato': MAG.get(i, f'https://app.envato.com/stock-video/{i}')}.get(s, i)
    lic = {'Magnific':'Magnific (Freepik) premium licence, his Business plan','YouTube':'YouTube: internal-only use, not cleared',
           'Pexels':'Pexels free licence','Mixkit':'Mixkit free licence (check per clip)','Envato':'Envato Elements, per-project licence (registration not confirmed)'}.get(s,'?')
    return s, url, lic
_nf = os.path.join(DATA,'clip_notes.tsv')
NOTES = [l.rstrip('\n').split('\t',1) for l in (open(_nf) if os.path.exists(_nf) else []) if '\t' in l]
def note(c): return next((n for k,n in NOTES if c.startswith(k)), '')
rows = []
for beat in sorted(d for d in os.listdir(ROOT) if re.match(r'B\d\d_', d)):
    bd = os.path.join(ROOT, beat)
    clips = sorted(c for c in os.listdir(bd) if c.endswith('.mp4') and not c.startswith('_'))
    if not clips: continue
    W, H, C = 420, 236, 3; tiles = []
    for c in clips:
        p = os.path.join(bd, c); m = probe(p); s, url, lic = src(c)
        rows.append((beat, c, m, s, url, lic))
        strip = Image.new('RGB', (W, H), (0,0,0))
        try: im = frame(p, m['dur']*0.5); im.thumbnail((W, H)); strip.paste(im, ((W-im.width)//2, (H-im.height)//2))
        except Exception: pass
        tiles.append((strip, c, f"{s} | {m['w']}x{m['h']} | {m['fps']} fps | {m['dur']:.1f} s"))
    r = (len(tiles)+C-1)//C
    sheet = Image.new('RGB', (C*W+(C+1)*12, 64 + r*(H+58) + 12), (14,20,40)); d = ImageDraw.Draw(sheet)
    d.text((12,16), f'{beat}  ·  {len(tiles)} options  ·  stock', fill=(0,176,240), font=f26)
    for i,(im,name,meta) in enumerate(tiles):
        x = 12+(i%C)*(W+12); y = 64+(i//C)*(H+58)
        sheet.paste(im, (x,y)); d.text((x,y+H+4), f'{i+1}. '+name[:52], fill=(255,255,255), font=f16); d.text((x,y+H+24), meta, fill=(150,200,230), font=f16)
    out = os.path.join(bd, f'{beat}_CONTACT SHEET.jpg'); sheet.save(out, quality=88); print('SHEET', out)
L = ['# STOCK-INDEX', '', 'Built by build_index.py from the files on disk (ffprobe). One row per clip.', '',
     '| Beat | File | Res | fps | Dur (s) | Codec | Source | Source link / id | Licence | Notes |', '|---|---|---|---|---|---|---|---|---|---|']
for beat,c,m,s,url,lic in rows:
    L.append(f"| {beat.split('_')[0]} | {c} | {m['w']}x{m['h']} | {m['fps']} | {m['dur']:.1f} | {m['codec']} | {s} | {url} | {lic} | {note(c)} |")
L += ['', f'Total clips: {len(rows)}. Below 1080p: {sum(1 for r in rows if r[2]["h"]<1080)}. Not H.264: {sum(1 for r in rows if r[2]["codec"]!="h264")}.']
open(os.path.join(ROOT,'STOCK-INDEX.md'),'w').write('\n'.join(L)+'\n'); print('INDEX', len(rows))
