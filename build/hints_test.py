"""Hover hints: every button of every page explains itself, also while another app is active."""
import os,sys
os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
sys.path[:0]=['app','build']
from film import *
from PySide6.QtCore import QEvent
from PySide6.QtGui import QHelpEvent
import island
LABELLED=('ai:','alert:','player:','signal:')  # rows and tiles that show their own text
bad=[]
def check(text,ok,more=''):print('ok  ' if ok else 'FAIL',text,'' if ok else more,flush=True);bad.append(text) if not ok else None
f=Film(size=(900,600));h,i=f.h,f.i
h.track=dict(title='Afterglow',artist='North',playing=True,duration=200,position=50);h.files=['README.md'];h.clips=[['Some text',time.time(),False]]
h.o.update(tasks=[['Call Sam',time.time()+99,False]],notes=[['A note',time.time(),True]],clipboard=True,ai=True,alerts=True)
shown=[]
island.QToolTip=type('Tip',(),{'showText':staticmethod(lambda at,text,window:shown.append(text))})
def hint(place):
    shown.clear();at=((place+i.off)*i.zoom).toPoint();i.event(QHelpEvent(QEvent.ToolTip,at,i.mapToGlobal(at)));return shown[0] if shown else None
check('hints show while another app is active',i.testAttribute(Qt.WA_AlwaysShowToolTips))
said={}
for view in ('Home','Lyrics','Timer','Tasks','Notes','Shelf','Clipboard',*island.details):
    f.open(view);f.run(1.2,keep=False);i.render(QImage(i.size(),QImage.Format_ARGB32_Premultiplied));silent=[];raw=[]
    for r,_ in list(i.items):
        e=((r.center()+i.off)*i.zoom).toPoint();key=i.hit(QHelpEvent(QEvent.ToolTip,e,e))
        if key in ('base','Scrub'):continue
        text=said[key]=hint(r.center())
        if key.startswith(LABELLED) and key!='ai:back':raw+=[(key,text)] if text else []
        elif not text:silent.append(key)
        elif text[0].islower() or ':' in text:raw.append((key,text))
    check(f'{view}: every button has a hint',not silent and bool(i.items),silent);check(f'{view}: no internal names',not raw,raw)
for key,text in {'previous':'Previous','play':'Play or pause','next':'Next','Home':'Music','remove:README.md':'Remove from the shelf','file:README.md':'Right-click to convert or open'}.items():
    check(f'{key} says {text}',said.get(key)==text,said.get(key))
for key in ('alert:0','signal:12:open','player:abc','ai:row:some-model','ai:7'):
    i.items=[(QRectF(0,0,40,40),key)];check(f'{key} stays quiet',not hint(QPointF(20,20)))
i.items=[(QRectF(0,0,40,40),'ai:back')];check('ai:back says Back',hint(QPointF(20,20))=='Back')
f.open('Home');f.run(1.,keep=False);check('no hint beside the buttons',hint(QPointF(-5,-5)) is None)
f.close();print('FAILED: %d'%len(bad) if bad else 'Hover hints work');finish(bool(bad))
