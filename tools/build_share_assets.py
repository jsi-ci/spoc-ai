#!/usr/bin/env python3
"""Draw the study's favicon and share-preview card with bundled website fonts."""
import csv,json
from urllib.parse import urlsplit
from PIL import Image, ImageDraw, ImageFont
from common import ROOT

ASSETS=ROOT/'docs/assets'
NAVY='#102d3a'
ICON_BG='#172b36'
TEAL='#79d6c6'
ORANGE='#efa36c'
BENCHMARK='#a9b5b9'
WHITE='#f6fafb'
MUTED='#c5d9de'


def icon(size,opaque=False):
    """Two schematic incumbent curves, with the orange curve overtaking later."""
    resolution=512
    scale=resolution/64
    im=Image.new('RGBA',(resolution,resolution),ICON_BG if opaque else (0,0,0,0))
    d=ImageDraw.Draw(im)
    def point(x,y):return (round(x*scale),round(y*scale))
    d.rounded_rectangle((*point(1,1),*point(63,63)),radius=round(13*scale),fill=ICON_BG)
    for x in range(9,55,8):
        d.line([point(x,35),point(min(x+4,55),35)],fill=BENCHMARK,width=round(2.5*scale))
    def curve(points,color):
        px=[point(*p) for p in points]
        width=round(3.5*scale)
        d.line(px,fill=color,width=width,joint='curve')
        for x,y in px:
            r=width/2
            d.ellipse((x-r,y-r,x+r,y+r),fill=color)
    curve([(10,12),(18,12),(18,24),(24,24),(24,43),(53,43)],TEAL)
    curve([(24,13),(34,13),(34,25),(42,25),(42,52),(53,52)],ORANGE)
    return im.resize((size,size),Image.Resampling.LANCZOS)


def social_preview():
    # The card uses compact study-level counts, not counts of individual vectors.
    with (ROOT/'results/summary.csv').open(newline='',encoding='utf-8') as f:
        rows=list(csv.DictReader(f))
    challenges=len({r['challenge'] for r in rows})
    problems=len({(r['challenge'],r['problem_id']) for r in rows})
    validated=sum(r['verification_status']=='independently_verified_official_evaluator'
                  and r['feasible']=='True' for r in rows)
    s=2
    im=Image.new('RGB',(1200*s,630*s),NAVY)
    d=ImageDraw.Draw(im)
    fonts=ASSETS/'fonts'
    lora=fonts/'lora/Lora_400Regular.ttf'
    plex=fonts/'ibm-plex-sans/IBMPlexSans_400Regular.ttf'
    bold=fonts/'ibm-plex-sans/IBMPlexSans_700Bold.ttf'
    def text(x,y,value,font,size,fill=WHITE,anchor='lt'):
        d.text((x*s,y*s),value,font=ImageFont.truetype(str(font),size*s),fill=fill,anchor=anchor)
    def line(x1,y1,x2,y2,fill,width=1):
        d.line((x1*s,y1*s,x2*s,y2*s),fill=fill,width=width*s)

    text(64,58,'ESA Space Optimization Competition',plex,24,MUTED)
    text(64,118,'AI finds better solutions',lora,54)
    text(64,184,'to hard optimization problems',lora,54)
    text(66,275,'Two frontier language models. A simple prompt per challenge.',plex,25,MUTED)
    # The approved favicon is reproduced at a larger size, not a separate chart.
    logo=icon(250*s)
    im.paste(logo,(884*s,77*s),logo)

    line(64,362,1136,362,'#45616b')
    for x,n,label in [(64,challenges,'challenges'),(432,problems,'optimization problems'),
                      (800,validated,'validated results')]:
        text(x,395,str(n),bold,62)
        text(x,478,label,plex,24,MUTED)
    line(390,400,390,507,'#45616b')
    line(758,400,758,507,'#45616b')
    line(64,545,1136,545,'#45616b')
    text(64,572,'Tea Tušar and Jordan N. Cork',plex,22,MUTED)
    url=urlsplit(json.loads((ROOT/'tools/website_links.json').read_text(encoding='utf-8'))['website_url'])
    text(1136,572,url.netloc+url.path.rstrip('/'),plex,22,MUTED,anchor='rt')
    return im.resize((1200,630),Image.Resampling.LANCZOS)


def main():
    icon(32).save(ASSETS/'favicon-32.png',optimize=True)
    icon(180,opaque=True).save(ASSETS/'apple-touch-icon.png',optimize=True)
    icon(256).save(ROOT/'docs/favicon.ico',sizes=[(16,16),(32,32),(48,48),(64,64)])
    social_preview().save(ASSETS/'social-preview.png',optimize=True)


if __name__=='__main__':main()
