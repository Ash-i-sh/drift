"""Plays every trick of every character to its end, checks that they get home, and draws a contact sheet."""
import sys;sys.path.insert(0,'app');sys.path.insert(0,'build')
from film import Film,finish,QImage,QPainter,QColor
from cast import Stage
import random
from pathlib import Path
from PySide6.QtCore import QRectF
f=Film(size=(620,300));h=f.h;bad=0;only=sys.argv[1:]
def frame(s,w=960,hgt=540):
    im=QImage(w,hgt,QImage.Format_RGB32);im.fill(QColor('#6d88a3'));p=QPainter(im);k=w/s.width();p.scale(k,k);g=s.geometry();n=s.i.island().translated(-g.x(),-g.y());p.setPen(QColor('#050506'));p.setBrush(QColor('#050506'));p.drawRoundedRect(QRectF(n),16,16);s.paint(p);p.end();return im
for look in h.packs.cast.values():
    for trick in look.tricks:
        for seed in range(6):
            random.seed(seed);s=Stage(h,f.i,look);shots=[];t=0
            for _ in range(150):s.advance(1/60)
            s.perform(trick);story=s.script;n=0
            while s.script is story and n<60*40:
                s.advance(1/60);n+=1
                if seed==1 and n%24==0:shots.append(frame(s))
            for _ in range(60):s.advance(1/60)
            home=s.hero.mode=='rope' and abs(s.len.v-s.want)<s.want*.6 and s.hero.nose and not s.foes
            if not home:bad+=1;print('FAIL',look.id,trick,'seed',seed,s.hero.mode,round(s.len.v),n/60)
            elif seed==1:print('ok  ',look.id,trick,f'{n/60:.1f} s')
            if seed==1 and (not only or trick in only):
                shots=shots[:24];sheet=QImage(4*960,(len(shots)+3)//4*540,QImage.Format_RGB32);sheet.fill(0);p=QPainter(sheet)
                for j,a in enumerate(shots):p.drawImage(j%4*960,j//4*540,a)
                p.end();Path('dist/preview').mkdir(parents=True,exist_ok=True);sheet.scaledToWidth(2400).save(f'dist/preview/cast-{look.id}-{trick}.png')
            s.deleteLater()
f.close();print('FAILED' if bad else 'All tricks end at home');finish(bool(bad))
