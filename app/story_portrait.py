"""The notch shares an activity clock with the selected companion."""
from math import sin,cos
import json
from pathlib import Path
from functools import lru_cache
from PySide6.QtCore import Qt,QRectF,QPointF
from PySide6.QtGui import QPainter,QColor,QPen
from motion import clamp
from kinds import wear
import acts
from suit_fx import line,tile,ring,flare
from stories import profile,module


@lru_cache(None)
def hats():
    return {d['id']:d['outfit']['hat'] for d in json.loads(
        Path(__file__).with_name('wardrobe.json').read_text('utf8')) if 'hat' in d.get('outfit',{})}


def costume(outfit,kinds,options):
    if (outfit or {}).get('hat'):return outfit
    choice={'Crown':'crown','Wizard':'wizard','Beanie':'knit-scarf'}.get(options.get('hat'))
    if 'holiday' in kinds or options.get('scene')=='Christmas':choice='knit-scarf'
    if choice and choice in hats():return {**(outfit or {}),'hat':hats()[choice]}
    return outfit


def expression(turn,phase,t,kinds,options):
    if not phase:return 0,0,0
    pitch=clamp(options.get('suit_pitch',0),-1,1)
    gaze=clamp(turn,-1,1)
    tilt=gaze*5
    if 'peek' in kinds:pitch=.93
    if 'throw' in kinds:tilt+=sin(22*t)*12
    if 'pull' in kinds:tilt+=sin(29*t)*6
    if 'nap' in kinds:pitch=.5+.24*sin(t*2.6)
    return gaze,pitch,tilt


def badge(p,look,kinds,t,side):
    if not set(kinds).intersection(('craft','encounter','festival','playtime','token')):return
    p.save()
    p.translate(8*side,-3+sin(t*5))
    p.rotate(13*sin(t*3.4))
    p.scale(.32,.32)
    module(look.id).icon(p,look.id,t)
    p.restore()


def miniature(p,look,x,base,unit,phase,turn,kinds,t,side,outfit,options):
    """Centre authored cutouts by their actual bounds. Heads are not top-left anchored."""
    parts=look.parts
    box=parts.box['head']
    colour=profile(look.id)[1]
    options=options or {}
    outfit=costume(outfit,kinds,options)
    t=t if phase else 1.4
    gaze,pitch,tilt=expression(turn,phase,t,kinds,options)
    dx,dy,bob=acts.bob(kinds,t) if phase and kinds else (0,0,0)
    shut=bool(phase and acts.closed(kinds,t)) or 'nap' in kinds
    hat=(outfit or {}).get('hat')
    scale=min(14.5/box.width(),(10.5 if hat else 12.8)/box.height())
    w,h=box.width()*scale,box.height()*scale
    p.save()
    p.setRenderHint(QPainter.SmoothPixmapTransform)
    p.setRenderHint(QPainter.Antialiasing)
    p.translate(x+unit*(dx+.85*gaze),base+unit*(dy+.68*pitch-h/2))
    p.rotate(tilt+bob)
    p.scale(unit,unit)
    p.save()
    p.scale(scale,scale)
    p.translate(-box.center().x(),-box.center().y())
    parts.draw(p,'head-shut' if shut else 'head')
    p.restore()
    eye={'batman':.22,'princess-leia':.13,'ross-geller':0,'marty-mcfly':.14,
         'dwight-schrute':.06,'michael-scott':-.01,'r2-d2':-.05}.get(look.id,.075)
    f=acts.Face(-w/2,w/2,-h/2,h*eye,1.4,h*.30,h/2)
    if hat:
        # Centre each wardrobe hat on the crown, even for the wide droid dome.
        width=len(hat['rows'][0])
        hat={**hat,'y':5-len(hat['rows']),'x':2+w/2-width/2}
        p.save()
        p.scale(clamp((w+1.2)/width,.5,1),1)
        wear(p,{'hat':hat},f)
        p.restore()
        outfit={k:v for k,v in outfit.items() if k!='hat'}
    if outfit:wear(p,outfit,f)
    props=acts.Props(p,f,t,side=side)
    props.draw(k for k in kinds if k not in ('music','calls'))
    if 'nap' in kinds:
        # Several supplied sheets use the same art for head and head-shut.
        # Rest a sleep mask on the eye line while keeping the breath visible.
        p.save()
        p.translate(0 if look.body=='astromech' else .85,f.eye)
        p.rotate(-3)
        span=w*.44
        tile(p,-span,-1.66,span*2,3.5,1.42,'#273556',colour)
        for dx in (-span*.46,span*.46):
            line(p,dx-.75,-.06,dx,.29,'#deefff',.34)
            line(p,dx,.29,dx+.75,-.06,'#deefff',.34)
        p.restore()
    elif 'music' in kinds or 'calls' in kinds:
        from suit_views import headphones
        p.save()
        p.scale(clamp(w/15.6,.6,1.),1.)
        headphones(p,f,t,'calls' in kinds)
        p.restore()
    elif 'shades' in kinds or 'weld' in kinds:
        from suit_views import _lenses
        p.save()
        p.scale(clamp(w/13,.68,1.),1.)
        _lenses(p,f,t,'weld' in kinds)
        p.restore()
    elif 'focus' in kinds or 'scan' in kinds or acts.glasses(kinds):
        if 'focus' in kinds or 'scan' in kinds:
            tile(p,-w*.45,f.eye-1.5,w*.93,3.1,1.1,'#255584','#96ddff')
            flare(p,sin(3*t)*w*.31,f.eye,1.7,'#95efff',.96)
        else:
            for j in (-1,1):
                tile(p,.52+j*w*.194-w*.149,f.eye-1.4,w*.314,2.9,.67,'#664497c2','#121824')
            line(p,-.25,f.eye,1.48,f.eye,'#121824',.45)
    if 'throw' in kinds or 'pull' in kinds:
        if 'pull' in kinds:props.sweat()
        else:
            for j in (-1,1):props.g('star',j*7,-4+sin(4*t+j),'#ffe67a',.6,1,(t*180)%360)
    badge(p,look,kinds,t,side)
    if phase and options.get('suit_mask',0)>.2:
        ring(p,0,0,max(w,h)*.55,colour,.58,t*90,81)
    p.restore()
