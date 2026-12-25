"""The speech balloon of a character routine."""
from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QFontMetricsF, QPainterPath
from art import col, font, label, rect
from kinds import sprite_frame
from motion import clamp, smooth


class SpeechBubble:
    def __init__(self, actor, text, accent, width, height):
        self.actor = actor
        self.name = actor.c.name.split()[0]
        self.text = text
        self.accent = accent
        self.width = min(220, max(140, width-28))
        self.screen_width = width
        self.screen_height = height
        self.age = 0.
        self.life = max(2.6, len(text)*.061+1)
        self.body_font = font(14)
        bounds = QFontMetricsF(self.body_font).boundingRect(QRectF(0,0,self.width-26,200),
                          Qt.AlignLeft|Qt.TextWordWrap, self.text)
        self.height = max(60, bounds.height()+43)

    def box(self):
        x = clamp(self.actor.x-self.width/2,10,max(10,self.screen_width-self.width-10))
        below = self.actor.y+40
        if self.actor.stance=='invert' and (key:=sprite_frame(self.actor)):
            # Head down, his face is the lowest part. The words go under it.
            below = self.actor.picture_transform().mapRect(self.actor.c.parts.box[key]).bottom()+12
        y = min(max(below,0.),max(16,self.screen_height-self.height-16))
        return QRectF(x,y,self.width,self.height)

    def dirty(self):
        return self.box().adjusted(-6,-14,6,8).toAlignedRect()

    def paint(self, painter):
        opacity = smooth(self.age/.16)*smooth((self.life-self.age)/.24)
        if opacity<=0:
            return
        b = self.box()
        center = clamp(self.actor.x,b.left()+18,b.right()-18)
        painter.save()
        painter.setOpacity(opacity)
        painter.translate(0,4*(1-opacity))
        painter.setPen(Qt.NoPen)
        painter.setBrush(col('#101419'))
        tail = QPainterPath(QPointF(center-7,b.top()+2))
        tail.lineTo(center,b.top()-7)
        tail.lineTo(center+7,b.top()+2)
        tail.closeSubpath()
        painter.drawPath(tail)
        rect(painter,b.x(),b.y(),b.width(),b.height(),13,col('#101419'),col(self.accent,.54))
        label(painter,b.x()+13,b.y()+7,b.width()-26,18,self.name,11,col(self.accent),True)
        painter.setFont(self.body_font)
        painter.setPen(col('#f6f7fa'))
        painter.drawText(b.adjusted(13,28,-13,-8),Qt.AlignLeft|Qt.TextWordWrap,self.text)
        painter.restore()
