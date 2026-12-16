"""Small scene props placed relative to the actors and their display."""
import math

from PySide6.QtCore import QRectF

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
        self.office(painter,pulse if action=='drill' else 0)
        painter.restore()

    @staticmethod
    def office(painter, pulse):
        rect(painter,-89,-35,178,60,10,col('#1c2534'),col('#62718a'))
        rect(painter,-74,-20,20,20,4,col('#ffb669',.45+.5*pulse))
        label(painter,-42,-26,120,33,'DRILL',18,col('#f7e8d7'),True)
        rect(painter,-70,14,140,5,2,col('#53637e'))
