"""Reproducible cursor gestures on the studio stage and the free-play drop control."""
import sys,math
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from record_engineer import (theatre,DEST,movie,FPS,footer,QImage,QPainter,QColor,Qt)
from PySide6.QtCore import QEvent,QPointF
from PySide6.QtGui import QMouseEvent,QPolygonF,QPen
from PySide6.QtWidgets import QApplication
from unittest.mock import patch


def pointer(p,x,y,down):
    p.save()
    p.translate(x,y)
    p.setRenderHint(QPainter.Antialiasing)
    if down:
        p.setBrush(QColor(101,245,230,40))
        p.setPen(QPen(QColor('#6ef5e8'),.85))
        p.drawEllipse(QPointF(0,0),10,10)
    p.setBrush(QColor('#b7fff2' if down else '#ffffff'))
    p.setPen(QPen(QColor('#091521'),1))
    p.drawPolygon(QPolygonF([QPointF(x,y) for x,y in
                           [(0,0),(2,15),(6,11),(10,16),(13,14),(9,9),(14,8)]]))
    p.restore()


def gestures():
    im=QImage(960,620,QImage.Format_RGB32)
    theatre.reset()
    s=theatre.stage
    x,y=s.hero.x,s.hero.y
    for j in range(FPS*9):
        t=j/FPS
        heading='Pull and release'
        down=False
        if j<4*FPS:
            u=min(1,max(0,(t-.5)/1.5))
            k=.5-.5*math.cos(math.pi*u)
            a=max(0,min(1,(t-2)/.55))
            pos=QPointF(x+115*k-157*a+max(t-2.55,0)*30,
                        y+26*math.sin(k*math.pi)+19*k-7*a+(max(t-2.55,0)*68))
            theatre.gaze.to=(pos.x()-240)/165
            theatre.pitch.to=.9
            down=30<=j<144
            if 30<=j<=144:
                event=QEvent.MouseButtonPress if j==30 else QEvent.MouseButtonRelease if j==144 else QEvent.MouseMove
                button=Qt.NoButton if event==QEvent.MouseMove else Qt.LeftButton
                held=Qt.LeftButton if down else Qt.NoButton
                with patch('cast.time.perf_counter',return_value=1.+t):
                    QApplication.sendEvent(s,QMouseEvent(event,pos,pos,button,held,Qt.NoModifier))
                assert (s.grab is s.hero)==down
        else:
            if j==4*FPS:
                theatre.drop()
                s=theatre.stage
            heading='Drop and recover'
            theatre.gaze.to=(s.hero.x-240)/155
        theatre.tick(1/FPS)
        with QPainter(im) as p:
            p.scale(2,2)
            theatre.paint(p)
            if t<3.43:pointer(p,pos.x(),pos.y(),down)
            footer(p,heading,'Free play','01 / 02' if t<4 else '02 / 02',t/9)
        yield im
    assert s.hero.armour.recovery>0 and s.hero.mode=='rope'


print('Free play',movie(DEST/'Free-play.mp4',gestures()))
