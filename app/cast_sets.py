"""Small scene props placed relative to the actors and their display."""
import math

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QPainterPath, QPen

from art import col, label, rect
from motion import clamp, smooth


class SceneSet:
    def __init__(self, kind):
        self.kind=kind

    def action(self, scene):
        if scene.end_at is not None or scene.beat_index<0:
            return '',0
        beat=scene.script.beats[scene.beat_index]
        progress=clamp((scene.clock-scene.beat_started)/max(.1,scene.beat_length))
        return beat.effect,math.sin(math.pi*progress)

    def actor_offset(self, scene, seat):
        action, pulse = self.action(scene)
        if action=='stabilize' and seat==0:
            return 23*pulse, -37*pulse
        if action=='web' and seat==1:
            return -32*pulse, -21*pulse
        return 0,0

    def location(self, scene):
        x=sum(body.x for body in scene.actors.values())/len(scene.actors)
        y=min(scene.floor-22,max(body.y for body in scene.actors.values())+95)
        scale=clamp(scene.right/630,.48,1)
        return x,y,scale

    def bounds(self, scene):
        _, y, _ = self.location(scene)
        return QRectF(scene.left,max(0,y-175),scene.right-scene.left,218)

    def paint(self, painter, scene):
        x,y,scale = self.location(scene)
        action,pulse = self.action(scene)
        entering=smooth((scene.clock-.36)/.96)
        leaving=1 if scene.end_at is None else 1-smooth((scene.clock-scene.end_at)/.85)
        if entering*leaving<.01:
            return
        painter.save()
        painter.setOpacity(entering*leaving)
        painter.translate(x,y-16*scale)
        painter.scale(scale,scale)
        if self.kind=='office':
            self.office(painter,pulse if action=='drill' else 0)
        else:
            self.rooftop(painter,pulse)
        painter.restore()
        if self.kind=='rooftop' and action=='web':
            actor=scene.actors['spider-man']
            start=actor.hand()
            tether=QPainterPath(QPointF(*start))
            tether.quadTo(x+36,y-46,x+40,y-9)
            painter.save()
            painter.setOpacity(pulse)
            painter.setPen(QPen(col('#d8f1ff'),1.7))
            painter.drawPath(tether)
            painter.restore()
        if self.kind=='rooftop' and action=='stabilize' and pulse>.07:
            from cast_routines import paint_exhaust

            hero=scene.actors['iron-man']
            transform=hero.picture_transform()
            for x, y in ((-2.1,9.4),(2.1,9.4)):
                point=transform.map(QPointF(x,y))
                paint_exhaust(painter,(point.x(),point.y()),(0,1),26*pulse,3.5*pulse)

    @staticmethod
    def office(painter, pulse):
        rect(painter,-89,-35,178,60,10,col('#1c2534'),col('#62718a'))
        rect(painter,-74,-20,20,20,4,col('#ffb669',.45+.5*pulse))
        label(painter,-42,-26,120,33,'DRILL',18,col('#f7e8d7'),True)
        rect(painter,-70,14,140,5,2,col('#53637e'))

    @staticmethod
    def rooftop(painter, pulse):
        painter.translate(-15*pulse,-4*pulse)
        rect(painter,-52,-25,104,51,6,col('#322d3a'),col('#7b6e7b'))
        rect(painter,-56,-31,113,13,5,col('#635164'),col('#ad8395'))
        for x in (-35,35):
            painter.setPen(Qt.NoPen)
            painter.setBrush(col('#1b2030'))
            painter.drawEllipse(QPointF(x,26),9,9)
        rect(painter,-20,-45,22,20,3,col('#c58b4b'),col('#f4dba5'))
        rect(painter,6,-45,19,14,3,col('#ede1b8'),col('#fff0c2'))
