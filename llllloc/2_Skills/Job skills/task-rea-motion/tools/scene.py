"""HyperFrames scene writer for a frame-exact copy.
scene(sid, first, last, html, css, js, hold, ondisplay) writes compositions/<sid>.html.
- js keys a GSAP timeline `tl` in SOURCE-CLOCK time; helpers: fr(n) = n frames in seconds, cb(x1,y1,x2,y2) = cubic-bezier ease.
- hold = [[display_frame, clock_frame], ...]: on every display frame the scene shows the sample the reference shows.
  <html data-smooth="1"> ignores hold and gives the smooth master.
- ondisplay = JS run with n = display frame (for poses computed in onUpdate, which does not fire on a seek to 0).
index(table) writes index.html from [(sid, first, last), ...] for every composition file that exists.
Paths and size come from job.json: "project", "width", "height", "fps_num", "fps_den", "n_frames"."""
import json,os
_J=json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'job.json')))
OUT=_J['project']; W,H=_J['width'],_J['height']; NF=_J['n_frames']
FPS=_J['fps_num']/_J['fps_den']
def T(f): return (f-1)/FPS          # reel frame -> seconds (frame 1 = 0 s)
def D(n): return n/FPS
EASE_JS="""
function cb(x1,y1,x2,y2){return function(u){if(u<=0)return 0;if(u>=1)return 1;let t=u;for(let i=0;i<30;i++){const x=3*(1-t)*(1-t)*t*x1+3*(1-t)*t*t*x2+t*t*t;const dx=3*(1-t)*(1-t)*x1+6*(1-t)*t*(x2-x1)+3*t*t*(1-x2);t=Math.min(1,Math.max(0,t-(x-u)/(Math.abs(dx)<1e-6?1e-6:dx)));}return 3*(1-t)*(1-t)*t*y1+3*(1-t)*t*t*y2+t*t*t;};}
"""
SCENES=[]
def scene(sid,first,last,html,css,js,hold=None,ondisplay=''):
    """hold: list of [display_frame, clock_frame] (reel frames). The scene shows, on every frame, the sample the reel shows."""
    hold=hold or []
    dur=D(last-first+1)
    doc=f"""<template>
<style>
#root{{position:absolute;inset:0;overflow:hidden;background:#000}}
{css}
</style>
<div id="root" data-composition-id="{sid}" data-width="{W}" data-height="{H}">
{html}
</div>
<script>
{EASE_JS}
const F={FPS};const fr=n=>n/F; // local frames -> seconds
const HOLD={json.dumps(hold)};const FIRST={first};const SMOOTH=(document.documentElement.dataset.smooth==="1");
function clock(t){{const n=Math.round(t*F)+FIRST;let c=null;for(const h of HOLD){{if(h[0]<=n)c=h;else break;}}return (SMOOTH||!c)?t:(c[1]-FIRST)/F;}}
const tl=gsap.timeline({{paused:true}});   // content timeline, in clock time
{js}
tl.set({{}},{{}},{dur:.6f});
tl.progress(1,true);tl.progress(0,true);
const drive=gsap.timeline({{paused:true}});const px={{t:0}};
drive.fromTo(px,{{t:0}},{{t:{dur:.6f},duration:{dur:.6f},ease:"none",immediateRender:false,onUpdate:()=>{{tl.seek(clock(px.t),false);const n=Math.round(px.t*F)+FIRST;{ondisplay}}}}},0);
((n)=>{{{ondisplay}}})(FIRST);
window.__timelines["{sid}"]=drive;
</script>
</template>
"""
    open(f'{OUT}/compositions/{sid}.html','w').write(doc)
    SCENES.append((sid,first,last))


def index(table):
    have=[(sid,a,z) for sid,a,z in table if os.path.exists(f'{OUT}/compositions/{sid}.html')]
    hosts="\n".join(f'<div id="{sid}" data-composition-id="{sid}" data-composition-src="compositions/{sid}.html" data-start="{T(a):.6f}" data-duration="{D(z-a+1):.6f}" data-track-index="1" data-track-kind="graphics" data-width="{W}" data-height="{H}"></div>' for sid,a,z in have)
    open(f'{OUT}/index.html','w').write(f"""<!doctype html>
<html lang="en"><head><meta charset="UTF-8"><title>Reel copy</title>
<script src="assets/gsap.min.js"></script>
<style>html,body{{margin:0;width:{W}px;height:{H}px;overflow:hidden;background:#000}}#main{{position:relative;width:{W}px;height:{H}px;background:#000}}</style></head>
<body><div id="main" data-composition-id="main" data-start="0" data-duration="{D(NF):.6f}" data-width="{W}" data-height="{H}">
{hosts}
</div>
<script>window.__timelines=window.__timelines||{{}};window.__timelines["main"]=gsap.timeline({{paused:true}});</script>
</body></html>""")
    return have
