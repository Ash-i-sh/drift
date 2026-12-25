"""General things anybody may hold, made with clay.py: bun, apple, cookie, cup, bowl, book, book-shut, pad, pencil, brush, pan,
map, coin, weight, flask, wrench, letter. Sizes are units for a figure 32 tall; the tool shrinks them for a smaller one.
Food has a -1 and a -2 with one and two bites out of its upper right side (flip it when he looks to the right)."""
import math
from clay import Clay
def bitten(c,n,spots):
    for x,y,r in spots[:n]:
        for a in (-50,0,50):c.cut(x+.55*r*math.cos(math.radians(a+135)),y+.55*r*math.sin(math.radians(a+135)),r*.62)
        c.cut(x,y,r)
    return c
def bun(n=0):
    """Sweet bread with a scored sugar top."""
    c=Clay(7,6);c.ball(0,.35,2.55,1.75,(206,132,66),gloss=.3).ball(0,-.15,2.35,1.5,(232,168,92),base=.35,gloss=.25).ball(0,-.45,2.05,1.15,(250,206,190),base=.75,gloss=.3)
    for x in (-1.25,-.45,.45,1.25):c.score([(x*1.15,.45),(x*.75,-.55),(x*.35,-1.5)],.10,.9,.4)
    c.score([(-1.9,-.25),(0,-.62),(1.9,-.25)],.10,.9,.4);c.grain((255,236,220),.35,.22,3,.05)
    return bitten(c,n,[(2.05,-.95,1.05),(.55,-1.15,1.1)]).done((0,.2))
def apple(n=0,colour=(206,38,40)):
    c=Clay(6,7);c.ball(-.62,.45,1.65,1.95,colour,gloss=.5).ball(.62,.45,1.65,1.95,colour,gloss=.5).ball(0,.55,1.75,1.9,colour,gloss=.55).grain((240,150,60),.45,.7,5,.02,'last');c.score([(-.55,-1.28),(0,-1.02),(.55,-1.28)],.22,.8,.45);c.rod([(0,-1.05),(.12,-1.75),(.4,-2.2)],[.13,.10,.13],(104,66,34));c.ball(1.05,-1.95,.85,.36,(96,164,58),-22)
    return bitten(c,n,[(2.05,-.1,1.05),(1.25,1.15,1.1)]).done((0,.5))
def cookie(n=0):
    c=Clay(6,6);c.ball(0,0,2.1,2.1,(206,142,74),up=.35).grain((232,178,108),.5,.35,4,.12)
    for x,y in ((-.9,-.6),(.5,-1.1),(.9,.4),(-.3,.5),(-1.1,.9),(.3,1.3)):c.ball(x,y,.34,.28,(78,42,26),base=.6,gloss=.5)
    return bitten(c,n,[(1.7,-1.1,1.0),(.3,-1.6,1.0)]).done()
def cup(colour=(238,232,220),band=(196,72,58),drink=(96,54,30)):
    """The hand holds it by its ear or round the belly; steam: fx.steam at (0,-1.6) of it."""
    c=Clay(7,6);c.rod([(1.35,-.75),(2.35,-.7),(2.45,.35),(1.3,.75)],.26,colour,gloss=.6).slab([(-1.6,-1.4),(1.6,-1.4),(1.35,1.2),(.95,1.7),(-.95,1.7),(-1.35,1.2)],colour,1.1,.9,gloss=.6).score([(-1.5,-.35),(1.5,-.35)],.22,.1,colour=band).ball(0,-1.4,1.62,.46,colour,base=1.1,up=.2,gloss=.5).ball(0,-1.36,1.36,.32,drink,base=1.1,up=.05,gloss=.6);return c.done((0,.2))
def bowl(colour=(66,118,170),food=(246,240,226)):
    c=Clay(8,6);c.ball(0,-.75,2.1,.95,food,base=.6).grain((206,190,160),.4,.25,2,.12,'last').slab([(-2.5,-.7),(2.5,-.7),(2.1,.6),(1.2,1.5),(-1.2,1.5),(-2.1,.6)],colour,1.2,1.0,gloss=.6).rod([(-2.45,-.72),(2.45,-.72)],.18,(236,240,244),base=1.1);return c.done((0,.6))
def book(cover=(150,42,46)):
    """Open, seen from the reader's front: two hands at (-2.9,.9) and (2.9,.9)."""
    c=Clay(9,7);c.slab([(-3.6,-2.2),(-.1,-1.75),(3.6,-2.2),(3.6,1.95),(.1,2.35),(-3.6,1.95)],cover,.35,.3,gloss=.3);c.slab([(-3.3,-2.15),(-.2,-1.65),(-.1,1.95),(-3.3,1.6)],(248,238,214),.7,.5).slab([(3.3,-2.15),(.2,-1.65),(.1,1.95),(3.3,1.6)],(250,242,222),.7,.5)
    for i in range(5):y=-1.35+.55*i;c.score([(-2.8,y-.1),(-.65,y+.2)],.07,.0,colour=(150,138,122)).score([(.65,y+.2),(2.8-.9*(i==4),y-.1)],.07,.0,colour=(150,138,122))
    c.score([(0,-1.7),(0,2.1)],.22,.8,.45);return c.done((0,.9))
def book_shut(cover=(150,42,46)):
    c=Clay(6,7);c.slab([(-1.9,-2.3),(1.9,-2.3),(1.9,2.3),(-1.9,2.3)],(244,234,210),.5,.2).slab([(-1.9,-2.4),(1.7,-2.4),(1.7,2.2),(-1.9,2.2)],cover,.8,.25,gloss=.35).score([(-1.35,-2.3),(-1.35,2.1)],.12,.6).slab([(-.7,-1.4),(1.,-1.4),(1.,-.6),(-.7,-.6)],(232,196,110),.95,.12);return c.done((0,1.4))
def pad(paper=(252,246,230),back=(150,98,56)):
    """A small writing board with a sheet and a clip."""
    c=Clay(8,8);c.slab([(-2.5,-2.6),(2.5,-2.6),(2.5,2.7),(-2.5,2.7)],back,.5,.35,gloss=.3).slab([(-2.15,-2.),(2.15,-2.),(2.15,2.35),(-2.15,2.35)],paper,.7,.12);c.slab([(-.95,-3.),(.95,-3.),(1.1,-2.1),(-1.1,-2.1)],(206,176,96),1.,.3,gloss=.8)
    for i in range(4):y=-1.2+.85*i;c.score([(-1.65,y),(1.65-(.9 if i==3 else 0),y)],.10,.0,colour=(104,112,150))
    return c.done()
def pencil(colour=(246,180,44)):
    """Its tip is at (0,3.1); the hand holds it at the pivot."""
    c=Clay(3,8);c.rod([(0,-2.7),(0,-2.2)],.36,(226,112,120)).rod([(0,-2.2),(0,-1.9)],.38,(190,194,200),gloss=.8).rod([(0,-1.9),(0,1.9)],.36,colour,gloss=.4).score([(-.12,-1.9),(-.12,1.9)],.07,.6).rod([(0,1.9),(0,3.0)],[.36,.06],(240,208,160)).rod([(0,2.65),(0,3.1)],[.13,.05],(50,44,48));return c.done((0,1.3))
def brush(colour=(196,60,50),paint=(40,150,190)):
    c=Clay(3,8);c.rod([(0,-3.),(0,1.1)],[.16,.32],colour,gloss=.6).rod([(0,1.1),(0,1.7)],.36,(206,206,200),gloss=.9).rod([(0,1.7),(0,2.4),(0,3.2)],[.36,.44,.05],paint,gloss=.4);return c.done((0,.7))
def pan(food=(250,250,244),yolk=(250,176,40)):
    """Held at the end of its handle, which runs to the left; the middle of the pan is at (4.6,0)."""
    c=Clay(14,6);X=2.4;c.rod([(-4.6,.1),(-.2,.1)],[.36,.28],(58,50,50),gloss=.4).ball(X,.2,2.75,1.15,(52,54,62),gloss=.7).ball(X,-.05,2.4,.85,(34,35,42),base=.35,up=.15,gloss=.5)
    if food:c.ball(X-.1,-.15,1.75,.6,food,base=.6,up=.4).ball(X+.15,-.3,.72,.36,yolk,base=.9,up=.8,gloss=.8)
    return c.done((-4.1,.1))
def pan_empty():return pan(None)
def chart(paper=(232,204,150)):
    """A map with a route and a cross, held at (-3.,.6) and (3.,.6)."""
    c=Clay(9,7);c.slab([(-3.6,-2.1),(-1.2,-2.45),(1.2,-2.05),(3.6,-2.4),(3.5,2.1),(1.2,2.45),(-1.2,2.05),(-3.5,2.4)],paper,.4,.25).grain((190,150,96),.5,.9,6,.05);c.score([(-1.2,-2.4),(-1.2,2.05)],.10,.7,.2).score([(1.2,-2.05),(1.2,2.4)],.10,.7,.2)
    c.score([(-2.9,-1.1),(-2.1,-1.6),(-1.5,-.7),(-2.2,-.1),(-2.9,-.4),(-2.9,-1.1)],.10,0,colour=(96,132,96)).score([(.2,.4),(1.,-.2),(2.2,.1),(2.6,1.2),(1.2,1.5),(.2,.4)],.10,0,colour=(96,132,96))
    for k in range(6):x=-1.9+.62*k;y=.7-.9*math.sin(k*.9);c.score([(x,y),(x+.32,y-.05)],.10,0,colour=(170,60,44))
    c.score([(1.9,-1.3),(2.6,-.7)],.13,0,colour=(190,36,30)).score([(2.6,-1.3),(1.9,-.7)],.13,0,colour=(190,36,30));return c.done((0,.6))
def coin(colour=(240,190,56)):
    c=Clay(4,4);c.ball(0,0,1.3,1.3,colour,up=.25,gloss=.9).ball(0,0,1.,1.,colour,base=.1,up=.1,gloss=.7).slab([(-.16,-.6),(.16,-.6),(.16,.6),(-.16,.6)],(250,214,110),.6,.1,gloss=.8);return c.done()
def weight(colour=(70,76,88)):
    """A dumbbell, held in the middle."""
    c=Clay(11,6);c.rod([(-3.4,0),(3.4,0)],.3,(186,190,198),gloss=.9)
    for x in (-3.2,3.2):c.slab([(x-.75,-1.9),(x+.75,-1.9),(x+.75,1.9),(x-.75,1.9)],colour,1.,.45,gloss=.5).slab([(x-1.25*(1 if x<0 else -1)-.4,-1.3),(x-1.25*(1 if x<0 else -1)+.4,-1.3),(x-1.25*(1 if x<0 else -1)+.4,1.3),(x-1.25*(1 if x<0 else -1)-.4,1.3)],colour,.9,.35,gloss=.5)
    return c.done()
def flask(liquid=(110,214,150)):
    """Round flask with a neck; steam or bubbles come out at (0,-2.7)."""
    c=Clay(6,7);c.ball(0,.85,1.75,1.75,(206,228,236),gloss=.9).slab([(-.42,-2.4),(.42,-2.4),(.5,-.4),(-.5,-.4)],(214,232,240),.8,.3,gloss=.8).slab([(-1.62,.75),(1.62,.75),(1.2,1.95),(.5,2.4),(-.5,2.4),(-1.2,1.95)],liquid,1.4,.8,gloss=.7).rod([(-.55,-2.5),(.55,-2.5)],.2,(228,240,246),gloss=.9).ball(-.7,.1,.28,.5,(255,255,255),30,base=1.6);return c.done((0,-1.2))
def wrench(colour=(176,184,196)):
    c=Clay(4,9);c.rod([(0,-1.9),(0,3.2)],[.4,.5],colour,gloss=.9).ball(0,-2.6,1.15,1.05,colour,gloss=.9);c.cut(0,-3.45,.48,.85);c.ball(0,3.2,.62,.62,colour,gloss=.9);c.cut(0,3.2,.24);return c.done((0,2.))
def letter():
    c=Clay(7,5);c.slab([(-2.7,-1.7),(2.7,-1.7),(2.7,1.7),(-2.7,1.7)],(252,248,238),.5,.25).score([(-2.6,-1.6),(0,.35),(2.6,-1.6)],.12,.8,.35).ball(0,.3,.55,.52,(200,40,46),base=.5,gloss=.6);return c.done((0,1.2))
THINGS={'bun':bun,'apple':apple,'cookie':cookie,'cup':cup,'bowl':bowl,'book':book,'book-shut':book_shut,'pad':pad,'pencil':pencil,'brush':brush,'pan':pan,'pan-empty':pan_empty,'map':chart,'coin':coin,'weight':weight,'flask':flask,'wrench':wrench,'letter':letter}
for _n in ('bun','apple','cookie'):
    for _i in (1,2):THINGS[f'{_n}-{_i}']=lambda f=THINGS[_n],i=_i:f(i)
