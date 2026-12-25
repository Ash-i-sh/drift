"""Who stands in for a character that cannot be drawn: its own pixel drawing, and Moko's face when that fails too.

Moko's face is written down here and painted square by square, so it needs no file and shares no code with what just failed."""
import copy,math,time,report
from PySide6.QtCore import QRectF
from PySide6.QtGui import QColor,QImage,QPainter
MOKO=['..YYY...YYY..','.YYKYY.YYKYY.','.GYKYGGGYKYG.','GGGGGGGGGGGGG','GGGGGGGGGGGGG','GDGGGGGGGGGDG','CCCCCCCCCCCCC','.CCCKKKKKCCC.','...CCCCCCC...']
TONES={'G':'#5fd3a6','D':'#3ba883','C':'#f4f1d8','Y':'#ffd35c','K':'#20302c'}
SIZE,BASE=26.,21.   # The picture and its ground line, in units. There is room around the face.
kept={}   # Pictures, and until when each may be used.
def moko(p,x,base,unit):
    k=15*unit/len(MOKO[0]);p.setRenderHint(QPainter.Antialiasing,False)
    for j,row in enumerate(MOKO):
        for n,c in enumerate(row):
            if c in TONES:l,t=round(x+(n-len(row)/2)*k),round(base+(j-len(MOKO))*k);p.fillRect(l,t,round(x+(n+1-len(row)/2)*k)-l,round(base+(j+1-len(MOKO))*k)-t,QColor(TONES[c]))
def picture(look,unit,real=False):
    """The face on a picture of its own, where a drawing that breaks off leaves nothing behind. Real: the way it looks when all is well comes first."""
    def plain(p,*a):pixel=copy.copy(look);pixel.parts=None;portrait(p,pixel,*a)
    ways=[]
    if look:
        from cast import portrait
        ways=[*([lambda p,*a:portrait(p,look,*a)] if real else ()),plain]
    for way in (*ways,moko):
        im=QImage(math.ceil(SIZE*unit),math.ceil(SIZE*unit),QImage.Format_ARGB32_Premultiplied);im.fill(0);p=QPainter(im)
        try:way(p,SIZE/2*unit,BASE*unit,unit);return im,way is not moko
        except Exception as ex:report.caught(ex,'stand-in')
        finally:p.end()
def draw(p,look,x,base,unit):
    """The one that stands in, above the ground line at x. What failed is tried again after a minute, not on every frame."""
    z=max(.1,abs(p.combinedTransform().m11()));key=(look and (look.id,look.version,str(look.folder)),round(unit*z,2));now=time.time();old=kept.get(key)
    if not old or now>=old[1]:
        if len(kept)>12:kept.clear()
        im,fine=picture(look,unit*z);old=kept[key]=(im,now+(3600 if fine or not look else 60))
    p.save();p.setRenderHint(QPainter.SmoothPixmapTransform);p.drawImage(QRectF(x-SIZE/2*unit,base-BASE*unit,old[0].width()/z,old[0].height()/z),old[0]);p.restore()
