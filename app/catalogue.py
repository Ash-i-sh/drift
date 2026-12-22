"""The Characters page: collection chips over a grid of picture cards, one card per character."""
from art import *
from motion import *
from controls import PAGE,CARD,RAISED,TEXT,MUTED,LINE,Look,Moving,Card,Press
import math,time,report,character_library,updates
from PySide6.QtCore import QObject,QPoint,QRect,QRectF,QSize,QTimer,Signal
from PySide6.QtGui import QImage,QPainterPath,QRadialGradient
from PySide6.QtWidgets import QFileDialog,QFrame,QLabel,QLayout,QMenu,QWidget


class Flow(QLayout):
    """Lays items out left to right and wraps them. With justify, full rows spread to the edges."""
    def __init__(self,parent=None,gap=8,lines=8,justify=False):
        super().__init__(parent);self.items=[];self.gap=gap;self.lines=lines;self.justify=justify
        self.setContentsMargins(0,0,0,0)
    def addItem(self,item):self.items.append(item)
    def count(self):return len(self.items)
    def itemAt(self,i):return self.items[i] if 0<=i<len(self.items) else None
    def takeAt(self,i):return self.items.pop(i) if 0<=i<len(self.items) else None
    def expandingDirections(self):return Qt.Orientation(0)
    def hasHeightForWidth(self):return True
    def heightForWidth(self,width):return self.arrange(QRect(0,0,width,0),True)
    def setGeometry(self,area):super().setGeometry(area);self.arrange(area,False)
    def sizeHint(self):return self.minimumSize()
    def minimumSize(self):
        size=QSize()
        for item in self.items:
            if not item.isEmpty():size=size.expandedTo(item.minimumSize())
        return size
    def arrange(self,area,measure):
        shown=[item for item in self.items if not item.isEmpty()]
        gap=self.gap
        if self.justify and shown:
            w=shown[0].sizeHint().width()
            columns=max(1,(area.width()+self.gap)//(w+self.gap))
            if columns>1:gap=max(self.gap,(area.width()-columns*w)//(columns-1))
        x,y,line=area.x(),area.y(),0
        for item in shown:
            size=item.sizeHint()
            if line and x+size.width()>area.x()+area.width():
                x=area.x();y+=line+self.lines;line=0
            if not measure:item.setGeometry(QRect(QPoint(x,y),size))
            x+=size.width()+gap;line=max(line,size.height())
        return y+line-area.y()


class Chip(Moving):
    """One collection filter."""
    clicked=Signal()
    kinds='pop',
    def __init__(self,name,count=0):
        super().__init__(Spring(0,.004));self.name=name;self.on=False;self.setAccessibleName(name);self.recount(count)
    def recount(self,count):
        self.number=count;m=QFontMetricsF(font(12,True))
        self.setFixedSize(math.ceil(m.horizontalAdvance(self.name)+QFontMetricsF(font(11)).horizontalAdvance(str(count))+38),30);self.update()
    def pick(self,on):
        self.on=on;self.springs[0].to=1. if on else 0.;self.go()
    def mouseReleaseEvent(self,e):
        if self.rect().contains(e.position().toPoint()):self.clicked.emit()
    def keyPressEvent(self,e):
        if e.key() in (Qt.Key_Space,Qt.Key_Return):self.clicked.emit()
        else:super().keyPressEvent(e)
    def paintEvent(self,e):
        p=QPainter(self)
        try:
            p.setRenderHint(QPainter.Antialiasing);a=clamp(self.springs[0].v);w=self.width()
            rect(p,0,0,w,30,9,col(mix(mix(RAISED,'#2d2d32',self.over),Look.accent,.22*a)))
            words=QFontMetricsF(font(12,True)).horizontalAdvance(self.name)
            label(p,13,0,words+4,30,self.name,12,col(mix(TEXT,Look.accent,a)),True)
            label(p,13+words+7,0,w-words-20,30,str(self.number),11,col(MUTED))
            self.ring(p,9)
        except Exception:
            rect(p,0,0,self.width(),30,9,col(RAISED))
        finally:p.end()


def silhouette(p,x,y,w,h,color):
    """A plain figure for a character with no picture."""
    s=min(w,h)/100;p.save();p.translate(x+w/2,y+h/2);p.scale(s,s);p.setPen(Qt.NoPen);p.setBrush(color)
    p.drawEllipse(QPointF(0,-24),15,15)
    body=QPainterPath();body.moveTo(-24,32);body.cubicTo(-24,-2,-14,-6,0,-6);body.cubicTo(14,-6,24,-2,24,32);body.closeSubpath()
    p.drawPath(body);p.restore()


class CharacterCard(QFrame):
    """A character with its picture, collection and what clicking it will do."""
    chosen=Signal(str,str)
    removed=Signal(str)
    W,H=150,214
    def __init__(self):
        super().__init__();self.setFixedSize(self.W,self.H);self.entry=None;self.picture=None;self.actor=None
        self.over=False;self.spot=None;self.turn=0.;self.failed=False
        self.setCursor(Qt.PointingHandCursor);self.setFocusPolicy(Qt.StrongFocus);self.setMouseTracking(True)
        self.spin=QTimer(self,timerType=Qt.PreciseTimer);self.spin.timeout.connect(self.step)
    def setEntry(self,entry,picture=None,actor=None):
        self.entry=entry;self.picture=picture if isinstance(picture,QImage) and not picture.isNull() else None;self.actor=actor
        self.setAccessibleName(entry['name'])
        self.setToolTip(f"{entry['name']}, {entry['collection']}")
        if entry['state']=='working':
            if not self.spin.isActive():self.spin.start(16)
        else:self.spin.stop()
        self.update()
    def step(self):
        self.turn=(self.turn+6)%360;self.update()
    def caption(self):
        e=self.entry;mb=f"{e['size']/1_000_000:.1f} MB" if e['size'] else ''
        if e['state']=='working':return 'Downloading'
        if e['in_use']:return 'In use'
        if e['state']=='download':return mb or 'Download'
        if e['state']=='update':return ('Update '+mb).strip()
        if 'real' in e['looks'] and 'real' not in e['have'] and mb:return 'Realistic '+mb
        return 'Ready'
    def actions(self):
        return ['Remove download'] if self.entry and self.entry.get('downloaded') and self.entry['state']!='working' else []
    def remove(self):self.removed.emit(self.entry['id'])
    def segment(self,look):
        return QRectF(10,116,50,26) if look=='pixel' else QRectF(60,116,80,26)
    def more(self):return QRectF(120,6,24,24)
    def name_font(self):
        """The largest of 13, 12 or 11 px that fits the name on one line."""
        name=self.entry['name'] if self.entry else ''
        size=next((s for s in (13,12) if QFontMetricsF(font(s,True)).horizontalAdvance(name)<=self.W-24),11)
        return font(size,True)
    # input
    def enterEvent(self,e):self.over=True;self.update()
    def leaveEvent(self,e):self.over=False;self.spot=None;self.update()
    def mouseMoveEvent(self,e):self.spot=e.position();self.update()
    def mouseReleaseEvent(self,e):
        if e.button()!=Qt.LeftButton or not self.entry or not self.rect().contains(e.position().toPoint()):return
        at=e.position()
        if self.actions() and self.more().contains(at):return self.menu()
        if len(self.entry['looks'])>1:
            for look in self.entry['looks']:
                if self.segment(look).contains(at):return self.chosen.emit(self.entry['id'],look)
        self.chosen.emit(self.entry['id'],self.entry['look'])
    def keyPressEvent(self,e):
        if e.key() in (Qt.Key_Space,Qt.Key_Return,Qt.Key_Enter) and self.entry:self.chosen.emit(self.entry['id'],self.entry['look'])
        elif e.key()==Qt.Key_Menu and self.actions():self.menu()
        else:super().keyPressEvent(e)
    def menu(self):
        box=QMenu(self)
        box.setStyleSheet(f'QMenu{{background:#26262a;color:{TEXT};border:1px solid #3a3a40;border-radius:10px;padding:5px}}'
                          f'QMenu::item{{padding:6px 18px;border-radius:6px}} QMenu::item:selected{{background:#34343a}}')
        for name in self.actions():box.addAction(name,self.remove)
        box.exec(self.mapToGlobal(self.more().bottomLeft().toPoint()))
    # drawing
    def paintEvent(self,e):
        p=QPainter(self)
        try:
            p.setRenderHints(QPainter.Antialiasing|QPainter.SmoothPixmapTransform)
            self.paint(p)
        except Exception as ex:
            self.failed=True;report.caught(ex,'catalogue card')
            p.resetTransform();p.setClipping(False);p.setOpacity(1)
            rect(p,0,0,self.W,self.H,14,col(CARD));silhouette(p,20,14,110,120,col('#3a3a40'))
        finally:p.end()
    def paint(self,p):
        e=self.entry;W,H=self.W,self.H
        shape=QPainterPath();shape.addRoundedRect(QRectF(.5,.5,W-1,H-1),14,14)
        p.setClipPath(shape);p.fillRect(QRectF(0,0,W,H),col(CARD))
        glow=QRadialGradient(W/2,62,96);glow.setColorAt(0,col('#2c2c31'));glow.setColorAt(1,col(RAISED))
        p.fillRect(QRectF(0,0,W,150),glow)
        if e is None:
            silhouette(p,20,14,110,120,col('#3a3a40'));p.setClipping(False);return
        working=e['state']=='working'
        if working:p.setOpacity(.45)
        self.figure(p,QRectF(10,8,W-20,138))
        p.setOpacity(1)
        if working:
            p.setPen(QPen(col('#ffffff',.14),3.2));p.setBrush(Qt.NoBrush);p.drawEllipse(QPointF(W/2,68),17,17)
            p.setPen(QPen(col(Look.accent),3.2,Qt.SolidLine,Qt.RoundCap));p.drawArc(QRectF(W/2-17,51,34,34),int(-self.turn*16),100*16)
        if len(e['looks'])>1:self.switch(p,e)
        if self.actions():
            r=self.more();hot=self.spot is not None and r.contains(self.spot)
            if self.over or self.hasFocus():
                rect(p,r.x(),r.y(),r.width(),r.height(),8,col('#0d0d0f',.72 if hot else .5))
                icon(p,r.center().x(),r.center().y(),'More',col(TEXT if hot else MUTED),15)
        p.setClipping(False)
        label(p,12,155,W-24,18,e['name'],self.name_font().pixelSize(),col(TEXT),True)
        label(p,12,173,W-24,15,e['collection'],11,col(MUTED))
        self.status(p,e)
        edge=Look.accent if e['in_use'] else '#4a4a52' if self.over or self.hasFocus() else LINE
        p.setBrush(Qt.NoBrush);p.setPen(QPen(col(edge,.9 if e['in_use'] else 1),1.4 if e['in_use'] else 1))
        p.drawRoundedRect(QRectF(.7,.7,W-1.4,H-1.4),14,14)
    def figure(self,p,area):
        """The preview picture, else the character drawn live, else a silhouette."""
        if self.picture is not None:
            size=self.picture.size().scaled(area.size().toSize(),Qt.KeepAspectRatio)
            spot=QRectF(area.x()+(area.width()-size.width())/2,area.y()+(area.height()-size.height())/2,size.width(),size.height())
            p.drawImage(spot,self.picture);return
        if self.actor is not None:
            from cast import portrait
            look=self.actor;saved=look.parts
            if self.entry['look']=='pixel':look.parts=None
            p.save()
            try:portrait(p,look,area.center().x(),area.center().y()+38,5.6)
            except Exception:
                p.restore();p.save();silhouette(p,area.x()+10,area.y()+6,area.width()-20,area.height()-20,col('#3a3a40'))
            finally:
                look.parts=saved;p.restore()
            return
        silhouette(p,area.x()+10,area.y()+6,area.width()-20,area.height()-20,col('#3a3a40'))
    def switch(self,p,e):
        a,b=self.segment('pixel'),self.segment('real');whole=a.united(b)
        rect(p,whole.x(),whole.y(),whole.width(),whole.height(),13,col('#0d0d0f',.78))
        for look,r,name in (('pixel',a,'Pixel'),('real',b,'Realistic')):
            on=e['look']==look;hot=self.spot is not None and r.contains(self.spot)
            if on:rect(p,r.x()+2,r.y()+2,r.width()-4,r.height()-4,11,col(Look.accent))
            elif hot:rect(p,r.x()+2,r.y()+2,r.width()-4,r.height()-4,11,col('#ffffff',.08))
            ink=col(Look.ink()) if on else col(TEXT if hot else MUTED)
            if look in e['have']:label(p,r.x(),r.y(),r.width(),r.height(),name,11,ink,True,True)
            else:
                icon(p,r.x()+13,r.center().y(),'Download',ink,12)
                label(p,r.x()+19,r.y(),r.width()-21,r.height(),name,11,ink,True,True)
    def status(self,p,e):
        text=self.caption()
        if not text:return
        y=193;c=col(Look.accent) if e['in_use'] or e['state'] in ('download','update') else col(MUTED)
        if e['state']=='working':
            p.setPen(QPen(col(Look.accent),2,Qt.SolidLine,Qt.RoundCap));p.setBrush(Qt.NoBrush)
            p.drawArc(QRectF(13,y+2,12,12),int(-self.turn*16),110*16)
        else:icon(p,19,y+8,'Check' if e['in_use'] else 'Update' if e['state']=='update' else 'Download',c,14)
        label(p,31,y,self.W-43,16,text,11,c if e['state']!='working' else col(MUTED),True)


class Sink(QObject):
    """Carries pictures fetched in the background back to the window."""
    got=Signal(str,object)


class CataloguePage:
    """Settings page with every character the PC has or can download."""
    def page_characters(self,title):
        packs=self.h.packs
        self.catalogue_index=self.stack.count();self.catalogue_cards={};self.catalogue_chips={};self.catalogue_group='All'
        self.catalogue_images={};self.catalogue_waiting=set();self.catalogue_order=[]
        self.catalogue_sink=Sink(self);self.catalogue_sink.got.connect(self.catalogue_got,Qt.QueuedConnection)
        self.page(title,'Choose a card to use a character. A file size means the artwork will download first.')
        chips=QWidget();self.catalogue_chip_flow=Flow(chips,8,8);self.put(chips)
        # Messages sit above the grid, so a failed download is seen without scrolling.
        self.catalogue_note=self.say('')
        self.crew_card=self.card()
        self.crew_download=self.button('One Piece','Download crew',self.download_crew,' ',prime=True)
        grid=QWidget();self.catalogue_flow=Flow(grid,12,14,True);self.put(grid)
        self.card('Import sprite packs')
        def import_zip():
            source,_=QFileDialog.getOpenFileName(self,'Import Shimeji sprites','','Sprite packs (*.zip)')
            if source:packs.import_sprites(source)
        def import_folder():
            source=QFileDialog.getExistingDirectory(self,'Choose a Shimeji sprite folder')
            if source:packs.import_sprites(source)
        self.catalogue_archive=self.button('Shimeji sprite pack','Import ZIP',import_zip,
                                           'Choose a ZIP containing numbered files such as shime1.png.')
        self.catalogue_folder=self.button('Extracted sprites','Import folder',import_folder,
                                          'Imported characters appear under Imported sprites.')
        self.nav.picked.connect(self.catalogue_opened)
        packs.changed.connect(self.refresh_catalogue)
        self.refresh_catalogue()
    def catalogue_opened(self,index):
        packs=self.h.packs
        if index!=self.catalogue_index or getattr(packs,'catalogue_checked',False):return
        packs.catalogue_checked=True
        packs.refresh_library()
    def catalogue_cache(self):return self.h.path.parent/'catalogue'
    def catalogue_picture(self,entry):
        """The decoded preview for the look a card shows. None while it is missing or being fetched."""
        row,look=entry['row'],entry['look']
        shot=(row or {}).get('previews',{}).get(look)
        if not shot:return None
        if shot['digest'] in self.catalogue_images:return self.catalogue_images[shot['digest']]
        from packs import CAST
        try:data=character_library.preview('',row,look,CAST,self.catalogue_cache(),online=False)
        except Exception:data=None
        if data is None:
            self.catalogue_fetch(row,look,shot['digest']);return None
        image=QImage.fromData(data)
        self.catalogue_images[shot['digest']]=image
        return image
    def catalogue_fetch(self,row,look,digest):
        if digest in self.catalogue_waiting:return
        self.catalogue_waiting.add(digest)
        from packs import CAST
        repo=updates.channel()[1];cache=self.catalogue_cache();sink=self.catalogue_sink
        def task():
            try:data=character_library.preview(repo,row,look,CAST,cache)
            except Exception:data=None
            try:sink.got.emit(digest,data)
            except RuntimeError:pass
        self.h.pool.submit(task)
    def catalogue_got(self,digest,data):
        if not data:return
        self.catalogue_images[digest]=QImage.fromData(data)
        self.refresh_catalogue()
    def catalogue_groups(self,entries):
        counts={}
        for entry in entries:counts[entry['collection']]=counts.get(entry['collection'],0)+1
        tail=[name for name in ('Imported sprites','Seasonal visitors') if name in counts]
        middle=sorted(name for name in counts if name not in ('Drift originals',*tail))
        names=['All',*(['Drift originals'] if 'Drift originals' in counts else []),*middle,*tail]
        return [(name,len(entries) if name=='All' else counts[name]) for name in names]
    def download_crew(self):
        self.h.packs.install_characters([entry['id'] for entry in self.crew_pending()])
    def crew_pending(self):
        return [c.entry for c in self.catalogue_cards.values()
                if c.entry['collection']=='One Piece' and c.entry['state'] in ('download','update')]
    def catalogue_filter(self,group):
        self.catalogue_group=group
        for name,chip in self.catalogue_chips.items():chip.pick(name==group)
        for card in self.catalogue_cards.values():
            card.setVisible(group=='All' or card.entry['collection']==group)
        self.catalogue_flow.invalidate()
        self.crew_card.setVisible(group=='One Piece')
        if group=='One Piece':
            pending=self.crew_pending()
            crew=[c.entry for c in self.catalogue_cards.values() if c.entry['collection']==group]
            count=sum(e['state']=='ready' for e in crew)
            self.crew_download.row.title.setText(f'Straw Hats  ·  {count} of {len(crew)} ready')
            self.crew_download.setVisible(bool(pending))
            self.crew_download.row.note.setText(
                f"Pick a card or download the remaining {sum(e['size'] for e in pending)/1e6:.1f} MB together."
                if pending else 'Choose a character, then play a routine in Companion.' if count==len(crew)
                else 'Downloading the crew. You can keep using Drift.')
    def refresh_catalogue(self):
        packs=self.h.packs
        try:entries=packs.entries()
        except Exception as ex:
            report.caught(ex,'catalogue');return
        downloaded={entry['id']:(packs.actors/entry['id']/'character.json').is_file() for entry in entries}
        # Chips: rebuilt only when the collections change.
        groups=self.catalogue_groups(entries)
        if [name for name,_ in groups]!=list(self.catalogue_chips):
            while self.catalogue_chip_flow.count():
                item=self.catalogue_chip_flow.takeAt(0)
                if item.widget():item.widget().deleteLater()
            self.catalogue_chips={}
            for name,count in groups:
                chip=Chip(name,count);chip.clicked.connect(lambda name=name:self.catalogue_filter(name))
                self.catalogue_chip_flow.addWidget(chip);self.catalogue_chips[name]=chip
            if self.catalogue_group not in self.catalogue_chips:self.catalogue_group='All'
        else:
            for name,count in groups:
                if self.catalogue_chips[name].number!=count:self.catalogue_chips[name].recount(count)
        # Cards: one per entry, kept in name order.
        ids=[entry['id'] for entry in entries]
        for key in [key for key in self.catalogue_cards if key not in ids]:
            card=self.catalogue_cards.pop(key);self.catalogue_flow.removeWidget(card);card.deleteLater()
        for entry in entries:
            entry['downloaded']=downloaded[entry['id']]
            card=self.catalogue_cards.get(entry['id'])
            if card is None:
                card=CharacterCard();card.chosen.connect(packs.use);card.removed.connect(packs.remove_download)
                self.catalogue_cards[entry['id']]=card
            card.setEntry(entry,self.catalogue_picture(entry),packs.cast.get(entry['id']))
        if ids!=self.catalogue_order:
            for card in self.catalogue_cards.values():self.catalogue_flow.removeWidget(card)
            for key in ids:self.catalogue_flow.addWidget(self.catalogue_cards[key])
            self.catalogue_order=ids
        self.catalogue_filter(self.catalogue_group)
        here=sum(1 for entry in entries if entry['have'])
        self.catalogue_note.setText(packs.library_status or f'{len(entries)} characters, {here} on this PC.')
        busy=bool(packs.library_job)
        self.catalogue_archive.setEnabled(not busy);self.catalogue_folder.setEnabled(not busy)
        if packs.sprite_status:self.catalogue_archive.row.note.setText(packs.sprite_status)
