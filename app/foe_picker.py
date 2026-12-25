"""The control in the Companion settings that decides who can come out of the portal.

Closed it is one row, however many characters there are: a few faces, how many are chosen, and a button. Open it shows a
tile for every possible opponent, a few rows at a time, with a search for long lists (`FoePicker` around a `Tiles`). The choice is saved as {character: on or off} for the changed ones
only (`suit_foes.allowed`), so a character that is downloaded later joins by itself."""
import math
from controls import *
from PySide6.QtWidgets import QLineEdit,QScrollArea
from suit_foes import ORIGINALS, allowed, roster


class Tiles(Moving):
    """Any number of opponents, a tile each."""
    changed = Signal(dict)
    kinds = 'pop',
    W,H,GAP = 84,96,8
    looked = Signal(int)  # the keyboard went to this tile

    def __init__(self, hub, width=560):
        super().__init__()
        self.hub,self.wide = hub,width
        self.keys,self.names,self.on,self.faces,self.every,self.text = [],{},set(),{},[],''
        self.hover,self.at = -1,0
        self.setMouseTracking(True)
        self.setAccessibleName('Portal opponents')
        self.refresh()

    @property
    def columns(self):
        return max(1,(self.wide+self.GAP)//(self.W+self.GAP))

    def refresh(self):
        """Take over who is installed now."""
        rows = roster(self.hub,'iron-man')
        looks = {k:id(self.hub.packs.cast[k].parts) for k,_ in rows if k not in ORIGINALS}
        on = {k for k,_ in rows if allowed(self.hub,k)}
        if (rows,looks,on) == getattr(self,'known',None):
            return
        self.known = rows,looks,on
        self.names,self.every,self.on,self.faces = dict(rows),[k for k,_ in rows],on,{}
        self.filter(self.text)

    def filter(self, text):
        """Show only those whose name contains the text."""
        self.text = text
        self.keys = [k for k in self.every if text.strip().casefold() in self.names[k].casefold()]
        self.hover = -1
        self.springs = [Spring(float(k in self.on),.004) for k in self.keys]
        self.at = max(0,min(self.at,len(self.keys)-1))
        self.arrange()

    def arrange(self):
        self.setFixedSize(self.columns*(self.W+self.GAP)-self.GAP,max(1,-(-len(self.keys)//self.columns))*(self.H+self.GAP)-self.GAP)
        self.update()

    def fit(self, width):
        """As many tiles in a row as the window has room for."""
        before,self.wide = self.columns,width
        if self.columns != before:
            self.arrange()

    def spot(self, j):
        return QRectF(j%self.columns*(self.W+self.GAP),j//self.columns*(self.H+self.GAP),self.W,self.H)

    def find(self, e):
        return next((j for j in range(len(self.keys)) if self.spot(j).contains(e.position())),-1)

    def flip(self, j):
        self.put({self.keys[j]:self.keys[j] not in self.on})

    def all(self, on):
        """Everyone who is shown, on or off."""
        self.put({k:on for k in self.keys})

    def put(self, rows):
        self.on = self.on-{k for k,v in rows.items() if not v}|{k for k,v in rows.items() if v}
        for key,spring in zip(self.keys,self.springs):
            spring.to = float(key in self.on)
        saved = self.hub.o.get('battleFoes')
        self.known = self.known[0],self.known[1],set(self.on)
        self.go()
        self.changed.emit({**(saved if isinstance(saved,dict) else {}),**rows})

    def face(self, key):
        """The picture of a tile. It is drawn once: some characters consist of many parts."""
        ratio = self.devicePixelRatioF()
        old = self.faces.get(key)
        if old is not None and old.devicePixelRatio() == ratio:
            return old
        w,h = self.W,62
        out = QPixmap(math.ceil(w*ratio),math.ceil(h*ratio))
        out.setDevicePixelRatio(ratio)
        out.fill(Qt.transparent)
        p = QPainter(out)
        p.setRenderHint(QPainter.Antialiasing)
        p.setRenderHint(QPainter.SmoothPixmapTransform)
        try:
            if key in ORIGINALS:
                p.translate(w/2,h/2+5)
                p.scale(.27,.27)
                ORIGINALS[key](p,0.,.3,0.)
            else:
                from cast import portrait
                portrait(p,self.hub.packs.cast[key],w/2,h-4,3.6)
        except Exception as error:
            import report
            report.caught(error,'portal opponents')
        finally:
            p.end()
        self.faces[key] = out
        return out

    def mouseMoveEvent(self, e):
        self.hover = self.find(e)
        self.setToolTip(self.names[self.keys[self.hover]] if self.hover >= 0 else '')
        self.update()

    def leaveEvent(self, e):
        self.hover = -1
        super().leaveEvent(e)

    def mousePressEvent(self, e):
        j = self.find(e)
        if j >= 0:
            self.at = j
            self.flip(j)

    def keyPressEvent(self, e):
        step = {Qt.Key_Right:1,Qt.Key_Left:-1,Qt.Key_Down:self.columns,Qt.Key_Up:-self.columns}.get(e.key())
        if step:
            self.at = max(0,min(len(self.keys)-1,self.at+step))
            self.looked.emit(self.at)
            self.update()
        elif e.key() in (Qt.Key_Space,Qt.Key_Return):
            if self.keys:
                self.flip(self.at)
        else:
            super().keyPressEvent(e)

    def paintEvent(self, e):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.setRenderHint(QPainter.SmoothPixmapTransform)
        if not self.keys:
            label(p,0,0,self.width(),self.height(),'Nobody by that name.',12,col(MUTED),False,True)
        for j,(key,spring) in enumerate(zip(self.keys,self.springs)):
            r = self.spot(j)
            if not r.intersects(QRectF(e.rect())):
                continue
            k = clamp(spring.v)
            rect(p,r.x(),r.y(),r.width(),r.height(),14,col(mix(mix(RAISED,'#2d2d32',float(self.hover == j)),Look.accent,.16*k)))
            p.setOpacity(.38+.62*k)
            p.drawPixmap(QPointF(r.x(),r.y()+6),self.face(key))
            p.setOpacity(1.)
            text = QFontMetricsF(font(11,True)).elidedText(self.names[key],Qt.ElideRight,r.width()-10)
            label(p,r.x()+5,r.y()+72,r.width()-10,18,text,11,col(TEXT if k > .5 else MUTED),True,True)
            keyed = self.hasFocus() and self.property('keys') and self.at == j
            if k > .02 or keyed:
                p.setBrush(Qt.NoBrush)
                p.setPen(QPen(col(TEXT if keyed else Look.accent,1. if keyed else .9*k),1.5))
                p.drawRoundedRect(r.adjusted(.8,.8,-.8,-.8),13.4,13.4)
            if k > .05:
                x,y = r.right()-14,r.y()+14
                rect(p,x-8*k,y-8*k,16*k,16*k,8*k,col(Look.accent))
                icon(p,x,y,'Check',col(Look.ink()),10*k)
        p.end()


class Summary(Moving):
    """The closed picker: some of the chosen faces, their number, and a button that opens the list."""
    clicked = Signal()
    H,FACE,STEP = 48,40,27
    kinds = 'settle',

    def __init__(self, tiles):
        super().__init__(Spring(0,.004))
        self.tiles,self.open = tiles,False
        self.setFixedHeight(self.H)
        self.setAccessibleName('Choose the portal opponents')

    def turn(self, on):
        self.open = on
        self.springs[0].to = float(on)
        self.go()

    def words(self):
        on,every = len(self.tiles.on),len(self.tiles.every)
        return 'Nobody' if not on else f'All {every}' if on == every else f'{on} of {every}'

    def mousePressEvent(self, e):
        self.clicked.emit()

    def keyPressEvent(self, e):
        if e.key() in (Qt.Key_Space,Qt.Key_Return):
            self.clicked.emit()
        else:
            super().keyPressEvent(e)

    def paintEvent(self, e):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.setRenderHint(QPainter.SmoothPixmapTransform)
        w,h = self.width(),self.height()
        rect(p,0,0,w,h,14,col(mix(RAISED,'#2d2d32',float(self.over))))
        tiles,size = self.tiles,self.FACE
        chosen = [k for k in tiles.every if k in tiles.on]
        room = max(1,int((w-250-size)//self.STEP)+1)
        shown = chosen[:min(room,9)]
        x = 8.
        for n in reversed(range(len(shown))):
            # The first face lies on top.
            box = QRectF(x+n*self.STEP,(h-size)/2,size,size)
            p.setPen(QPen(col(RAISED),2.5))
            p.setBrush(col(mix(RAISED,Look.accent,.2)))
            p.drawEllipse(box)
            p.save()
            clip = QPainterPath()
            clip.addEllipse(box.adjusted(1,1,-1,-1))
            p.setClipPath(clip)
            z = size*1.34/tiles.W
            p.translate(box.center().x()-tiles.W*z/2,box.y()-1)
            p.scale(z,z)
            p.drawPixmap(QPointF(0,0),tiles.face(shown[n]))
            p.restore()
        x += (len(shown)-1)*self.STEP+size+10 if shown else 6
        label(p,x,0,110,h,self.words(),13,col(TEXT if chosen else MUTED),True)
        k = clamp(self.springs[0].v)
        text = 'Done' if self.open else 'Choose'
        label(p,w-116,0,78,h,text,12,col(Look.accent),True,True)
        p.translate(w-26,h/2)
        p.rotate(180*k)
        p.setBrush(Qt.NoBrush)
        p.setPen(QPen(col(Look.accent),1.8,Qt.SolidLine,Qt.RoundCap,Qt.RoundJoin))
        p.drawPolyline([QPointF(-4.5,-2),QPointF(0,2.5),QPointF(4.5,-2)])
        p.resetTransform()
        self.ring(p,14)
        p.end()


class FoePicker(QWidget):
    """One row until it is opened."""
    changed = Signal(dict)
    ROWS = 3        # so many rows of tiles are visible, the others scroll
    MANY = 12       # from here on there is a search

    def __init__(self, hub, width=560):
        super().__init__()
        self.tiles = Tiles(hub,width-10)
        self.row = Summary(self.tiles)
        self.row.clicked.connect(lambda:self.unfold(not self.row.open))
        self.tiles.changed.connect(self.pass_on)
        self.find = QLineEdit()
        self.find.setPlaceholderText('Search')
        self.find.setAccessibleName('Search opponents')
        self.find.setClearButtonEnabled(True)
        self.find.setFixedHeight(32)
        self.find.setStyleSheet(f'QLineEdit{{background:{RAISED};color:{TEXT};border:1px solid {LINE};border-radius:10px;padding:0 10px;font-size:12px}}')
        self.find.textChanged.connect(self.search)
        self.every,self.nobody = Press('Select all'),Press('Select none')
        self.every.clicked.connect(lambda:self.tiles.all(True))
        self.nobody.clicked.connect(lambda:self.tiles.all(False))
        self.scroll = QScrollArea()
        self.scroll.setFrameShape(QFrame.NoFrame)
        self.scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.scroll.setStyleSheet('QScrollArea,QScrollArea>QWidget{background:transparent;border:none}')
        self.scroll.setWidget(self.tiles)
        self.tiles.setAutoFillBackground(False)
        self.tiles.looked.connect(lambda j:self.scroll.ensureVisible(int(self.tiles.spot(j).center().x()),int(self.tiles.spot(j).center().y()),0,self.tiles.H//2+4))
        self.list = QWidget()
        tools = QHBoxLayout()
        tools.setSpacing(8)
        tools.addWidget(self.find,1)
        tools.addWidget(self.every)
        tools.addWidget(self.nobody)
        inner = QVBoxLayout(self.list)
        inner.setContentsMargins(0,0,0,0)
        inner.setSpacing(10)
        inner.addLayout(tools)
        inner.addWidget(self.scroll)
        out = QVBoxLayout(self)
        out.setContentsMargins(0,0,0,0)
        out.setSpacing(10)
        out.addWidget(self.row)
        out.addWidget(self.list)
        self.list.hide()
        self.fit(width)

    @property
    def on(self):
        return self.tiles.on

    def pass_on(self, rows):
        self.row.update()
        self.changed.emit(rows)

    def search(self, text):
        self.tiles.filter(text)
        self.scroll.verticalScrollBar().setValue(0)

    def unfold(self, on):
        self.row.turn(on)
        self.list.setVisible(on)
        if not on:
            self.find.clear()

    def refresh(self):
        self.tiles.refresh()
        self.measure()
        self.row.update()

    def measure(self):
        """The list is as high as its tiles, up to a few rows. The height stays while a search shortens it."""
        t = self.tiles
        rows = -(-len(t.every)//t.columns)
        self.find.setVisible(len(t.every) >= self.MANY)
        # Half a row more shows that the list goes on.
        shown = rows if rows <= self.ROWS else self.ROWS+.45
        self.scroll.setFixedHeight(int(shown*(t.H+t.GAP))-t.GAP)

    def fit(self, width):
        self.setFixedWidth(max(240,width))
        self.tiles.fit(self.width()-10)
        self.measure()
