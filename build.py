#!/usr/bin/env python3
"""Generate real glyph-based ASCII assets and emit a deployable stylesheet."""
import argparse, io, math, urllib.request, re
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageOps
import numpy as np
ROOT=Path(__file__).resolve().parent
ASSETS=ROOT/'assets'
BANNERS={'7':'https://i.imgur.com/UknYY1W.png','1':'https://i.imgur.com/sdN6Llt.jpg','2':'https://i.imgur.com/Hfy48Im.png','3':'https://i.imgur.com/HWwrG5j.png','4':'https://i.imgur.com/67d8nq4.png','6':'https://i.imgur.com/H1VMP6L.jpg'}
AVATAR='https://media1.giphy.com/media/v1.Y2lkPTc5MGI3NjExYmo0a3FjaHlmcGp1Nnc4ZmNsM2JmNDcxbncxamxmMGw5YzZ0YzZ4cSZlcD12MV9pbnRlcm5hbF9naWZfYnlfaWQmY3Q9Zw/aRYFUxBt0CtFJqFDqa/giphy.gif'
HOVER='https://media0.giphy.com/media/v1.Y2lkPTc5MGI3NjExd3NzeTNiYnRqZGp5dm15ZjBhbjRmZGVtd3M5OGVhM2ZqdWw0N2ljOSZlcD12MV9pbnRlcm5hbF9naWZfYnlfaWQmY3Q9Zw/nBNNawOfHhZBXbtPo8/giphy.gif'
RAMP=" .'`^\",:;Il!i><~+_-?][}{1)(|\\/*tfjrxnuvczXYUJCLQ0OZmwqpdbkhao*#MW&8%B@$"

def font(size):
    for name in ['DejaVuSansMono.ttf','C:/Windows/Fonts/consola.ttf','/System/Library/Fonts/Menlo.ttc']:
        try:return ImageFont.truetype(name,size)
        except OSError:pass
    raise RuntimeError('Install DejaVu Sans Mono or Consolas first.')

def ascii_image(im, cols=300, cell=(8,12), colored=False):
    # Native aspect is preserved using a grid of rectangular monospaced cells.
    cw,ch=cell; rows=max(1,round(im.height/im.width*cols*cw/ch)); im=im.convert('RGB')
    rgb=np.array(im.resize((cols,rows),Image.Resampling.BOX),dtype=np.float32)
    lum=(rgb @ np.array([.2126,.7152,.0722]))/255
    # Preserve fine local contrast, without allowing dark sky to become noisy.
    gy,gx=np.gradient(lum); edge=np.sqrt(gx*gx+gy*gy)
    values=np.clip(np.maximum(0,lum-.025)**.78+edge*.24,0,1); values[(lum<.035)&(edge<.025)]=0
    f=font(ch); canvas=Image.new('RGBA' if colored else 'RGB',(cols*cw,rows*ch),(0,0,0,0) if colored else (2,2,2))
    draw=ImageDraw.Draw(canvas)
    # Rank glyphs by ink coverage in the actual chosen font, rather than by guesswork.
    def ink(c):
        m=Image.new('L',(cw,ch)); ImageDraw.Draw(m).text((0,-1),c,font=f,fill=255); return np.asarray(m).sum()
    ramp=sorted(set(RAMP),key=ink); indices=np.rint(values*(len(ramp)-1)).astype(int)
    for y in range(rows):
        for x in range(cols):
            c=ramp[indices[y,x]]
            if c==' ':continue
            if colored:
                r,g,b=rgb[y,x]; color=(int(r),int(g),int(b),255)
            else:
                v=int(65+190*lum[y,x]**.45)
                color=tuple(int(c) for c in np.clip(
                    v+0.6*(rgb[y,x]-lum[y,x]*255),0,255
                ))
            draw.text((x*cw,y*ch-1),c,font=f,fill=color)
    return canvas

def waves():
    # Four periodic fields inspired by the portfolio renderer, deterministic seamless loop.
    cols,rows,cw,ch=144,52,8,14; f=font(12)
    yy,xx=np.mgrid[0:rows,0:cols]; x=xx/cols;y=yy/rows
    frames=[]; n=64
    glyphs=[]
    for c in RAMP:
        im=Image.new('L',(cw,ch)); ImageDraw.Draw(im).text((0,0),c,font=f,fill=255);glyphs.append(np.asarray(im))
    glyphs=np.array(glyphs)
    for k in range(n):
        t=2*math.pi*k/n; v=.2*np.sin((x-.7*y)*2*math.pi+t)
        prev=None
        for a,fx,phase,speed in [(0.9,1.02,.2,1),(.78,1.5,1.1,-1),(.66,.85,2.5,2),(.54,1.25,4.5,-2)]:
            h=np.sin((x*fx+y*.5)*2*math.pi+phase+speed*t)
            gain=a if prev is None else a*(.65+.35*np.maximum(0,1-abs(h-prev)))
            v+=gain*h;prev=h
        idx=np.clip(((v+3)/6*len(RAMP)).astype(int),0,len(RAMP)-1)
        pixels=glyphs[idx].transpose(0,2,1,3).reshape(rows*ch,cols*cw)
        frames.append(Image.fromarray((2+pixels.astype(np.float32)*.125).astype('uint8'),'L').convert('RGB'))
    frames[0].save(ASSETS/'waves.webp',save_all=True,append_images=frames[1:],duration=80,loop=0,quality=48,method=3)

def get(url):
    req=urllib.request.Request(url,headers={'User-Agent':'Mozilla/5.0 (compatible; ArsunolTheme/1.0)'})
    with urllib.request.urlopen(req,timeout=30) as r:return r.read()

def build_remote():
    failures=[]
    for status,url in BANNERS.items():
        try:
            im=ImageOps.exif_transpose(Image.open(io.BytesIO(get(url)))).convert('RGB')
            # Same original coordinate system: both layers use matching CSS cover scaling.
            im.thumbnail((2400,1600)); im.save(ASSETS/f'banner-{status}.webp',quality=93)
            ascii_image(im,cols=min(300,max(8,im.width//6)),colored=True).resize(im.size,Image.Resampling.LANCZOS).save(ASSETS/f'banner-{status}-ascii.webp',lossless=True)
            print('banner',status,im.size)
        except Exception as e: failures.append(f'banner {status}: {e}')
    for name,url in [('avatar',AVATAR),('hover',HOVER)]:
        try:
            raw=get(url); im=Image.open(io.BytesIO(raw)); print(name,im.size,im.n_frames,'frames'); (ASSETS/f'{name}.gif').write_bytes(raw)
            im.seek(0); im.convert('RGBA').save(ASSETS/f'{name}-still.webp',lossless=True)
        except Exception as e:failures.append(f'{name}: {e}')
    if failures: print('ASSETS NOT VERIFIED:\n'+'\n'.join(failures))
    return failures

def emit(base):
    css=(ROOT/'theme.template.css').read_text(); base=base.rstrip('/')
    css=css.replace('@@ASSET_BASE@@',base)
    # Original remote images remain a fallback if the generated local image is missing.
    for s,url in BANNERS.items():
        orig=f'{base}/banner-{s}.webp' if (ASSETS/f'banner-{s}.webp').exists() else url
        css=css.replace(f'@@BANNER_{s}@@',orig)
        if not (ASSETS/f'banner-{s}-ascii.webp').exists():
            css=css.replace(f"url('{base}/banner-{s}-ascii.webp')",'none')
    for name,url in [('AVATAR',AVATAR),('HOVER',HOVER)]:
        css=css.replace(f'@@{name}@@',f'{base}/{name.lower()}.gif' if (ASSETS/f'{name.lower()}.gif').exists() else url)
    if not (ASSETS/'avatar-still.webp').exists():
        css=css.replace(f"url('{base}/avatar-still.webp')",'none')
    (ROOT/'theme.css').write_text(css)

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--asset-base',default='assets');p.add_argument('--offline',action='store_true');p.add_argument('--skip-waves',action='store_true');a=p.parse_args()
    ascii_image(Image.open(ASSETS/'sakura-source.webp'),cols=360,cell=(8,12)).save(ASSETS/'sakura-ascii.webp',lossless=True)
    if not a.skip_waves or not (ASSETS/'waves.webp').exists():waves()
    failures=[] if a.offline else build_remote();emit(a.asset_base)
    if failures: raise SystemExit(1)
