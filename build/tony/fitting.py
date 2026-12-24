"""Standalone civilian Tony fitting. Run python build/tony/fitting.py from the project root."""
from dataclasses import dataclass
from pathlib import Path

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QImage, QLinearGradient, QPainter, QPainterPath, QPen, QRadialGradient

OUT = Path('dist/preview/tony')
SOURCE = Path(__file__).with_name('tony.png')
WIDTH, HEIGHT = 1086, 1448


@dataclass(frozen=True)
class Pose:
    # Relative rotations at the shoulder and elbow in degrees.
    shoulder: float = 0.
    elbow: float = 0.
    shades: bool = False


def contour(first, *segments):
    path = QPainterPath(QPointF(*first))
    for points in segments:
        if len(points)==2:
            path.lineTo(*points)
        elif len(points)==4:
            path.quadTo(*points)
        else:
            path.cubicTo(*points)
    return path


# The head, collar, lapels, jacket and trousers share one continuous surface.
# Overlapping shoulder and elbow seams leave the fabric underneath the pivots.
FIGURE = contour((0,0),(WIDTH,0),(WIDTH,250),(668,250),(690,288),
                 (702,292,709,295,712,304),
                 (691,359,694,414,688,459),(685,493,671,531,674,570),
                 (747,806),(WIDTH,806),(WIDTH,HEIGHT),(0,HEIGHT),(0,806),
                 (335,806),(411,577),(414,546,408,496,395,454),
                 (392,389,390,328,381,302),(341,307),(0,266))
CAP = contour((403,292),(371,300,355,302,351,317),(347,335,349,359,345,381),
              (344,393,347,398,345,406),(387,411),(409,375))
SLEEVE = contour((365,323),(394,333,409,406,395,451),(335,519),
                 (304,536,264,514,257,461),(305,331),(346,291))
FOREARM = contour((0,415),(216,440),(252,452,305,455,326,521),
                  (252,617),(0,648))


def joint(p, x, y, angle):
    p.translate(x,y)
    p.rotate(angle)
    p.translate(-x,-y)


def aviators(p):
    """Fit the bridge to the eyes in the original three-quarter portrait."""
    p.save()
    p.translate(516,144)
    p.rotate(-4)
    bronze = QColor('#b58d59')
    p.setBrush(Qt.NoBrush)
    p.setPen(QPen(bronze,2.6,Qt.SolidLine,Qt.RoundCap))
    for path in (contour((-6,-8),(0,-12,7,-8)),contour((-7,-2),(0,-7,7,-2)),
                 contour((-41,-8),(-58,-13)),contour((52,-9),(79,-16))):
        p.drawPath(path)
    for sign,width in ((-1,37),(1,46)):
        p.save()
        p.scale(sign*width/46,1.)
        lens = contour((5,-7),(9,-15,45,-17,51,-10),
                       (56,-4,50,18,39,20),(22,24,4,5,5,-7))
        tint = QLinearGradient(18,-16,28,21)
        tint.setColorAt(0,QColor(24,16,22,252))
        tint.setColorAt(.52,QColor(55,26,25,244))
        tint.setColorAt(1,QColor(103,51,31,228))
        p.setPen(QPen(QColor('#291815'),3.4))
        p.setBrush(tint)
        p.drawPath(lens)
        p.setBrush(Qt.NoBrush)
        p.setPen(QPen(bronze,1.5))
        p.drawPath(lens)
        p.setClipPath(lens,Qt.IntersectClip)
        p.fillPath(contour((9,-14),(27,-16),(39,2),(34,4)),QColor(255,231,208,35))
        p.restore()
    p.restore()


class Tony:
    def __init__(self):
        self.image = QImage(str(SOURCE)).convertToFormat(QImage.Format_ARGB32_Premultiplied)
        if (self.image.width(),self.image.height())!=(WIDTH,HEIGHT):
            raise ValueError('Expected the original civilian portrait')

    def layer(self, p, outline):
        p.save()
        p.setClipPath(outline,Qt.IntersectClip)
        p.drawImage(0,0,self.image)
        p.restore()

    def draw(self, p, pose):
        p.save()
        p.setRenderHints(QPainter.Antialiasing|QPainter.SmoothPixmapTransform)
        if pose.shoulder or pose.elbow:
            for mirror in (False,True):
                p.save()
                if mirror:
                    p.translate(WIDTH,0)
                    p.scale(-1,1)
                p.save()
                p.setClipPath(CAP,Qt.IntersectClip)
                p.drawImage(-35,-3,self.image)
                p.restore()
                joint(p,386,352,pose.shoulder)
                # The underside of the elbow is visible between the folds.
                p.setPen(Qt.NoPen)
                p.setBrush(QColor('#141928'))
                p.drawEllipse(QPointF(288,476),36,36)
                p.save()
                joint(p,288,476,pose.elbow)
                self.layer(p,FOREARM)
                p.restore()
                self.layer(p,SLEEVE)
                p.restore()
            self.layer(p,FIGURE)
        else:
            p.drawImage(0,0,self.image)
        if pose.shades:
            aviators(p)
        p.restore()


RELAXED = Pose(-24,-26)
OPEN = Pose(shades=True)


def preview(actor, name, *poses, height=1448):
    """Use the same scale and floor for every pose on the sheet."""
    widths = [950 if pose.shoulder else 1190 for pose in poses]
    width = sum(widths)
    scale = height/1570
    frame = QImage(round(width*scale),height,QImage.Format_RGB32)
    with QPainter(frame) as p:
        p.scale(scale,scale)
        sky = QRadialGradient(width*.49,617,max(1320,width*.69))
        for at,color in ((0,'#798792'),(.55,'#4e5c6b'),(1,'#1d2939')):
            sky.setColorAt(at,QColor(color))
        p.fillRect(QRectF(0,0,width+1,1571),sky)
        floor = QLinearGradient(0,1290,0,1570)
        floor.setColorAt(0,QColor(171,184,200,0))
        floor.setColorAt(.62,QColor(165,182,201,45))
        floor.setColorAt(1,QColor(81,97,119,41))
        p.fillRect(QRectF(0,1290,width+1,281),floor)
        left = 0
        for pose,w in zip(poses,widths):
            p.save()
            p.translate(left+(w-WIDTH)/2,65)
            for x,y,r,alpha in ((540,1428,429,85),(383,1426,136,174),(689,1420,141,174)):
                p.save()
                p.translate(x,y)
                p.scale(1,.115)
                shadow = QRadialGradient(0,0,r)
                shadow.setColorAt(0,QColor(7,9,16,alpha))
                shadow.setColorAt(1,QColor(7,9,16,0))
                p.fillRect(QRectF(-r,-r,2*r,2*r),shadow)
                p.restore()
            actor.draw(p,pose)
            p.restore()
            left += w
    if not frame.save(str(OUT/name)):
        raise OSError(name)


if __name__=='__main__':
    OUT.mkdir(parents=True,exist_ok=True)
    actor = Tony()
    preview(actor,'Tony.png',RELAXED)
    preview(actor,'Aviators.png',OPEN)
    preview(actor,'Tony-Stark.png',RELAXED,OPEN,height=840)
