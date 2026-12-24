"""Isolated Iron Man review window. All signals and window edges are local fixtures."""
import sys, os, json, time, random, weakref
from pathlib import Path
from types import SimpleNamespace
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'app'),str(ROOT/'build')]
if '--check' in sys.argv:os.environ['QT_QPA_PLATFORM']='offscreen'
from PySide6.QtCore import Qt,QPointF,QRectF,QTimer,QSize
from PySide6.QtGui import (QImage,QPainter,QColor,QLinearGradient,QRadialGradient,QFont,
                            QFontDatabase,QPen,QMouseEvent,QCursor)
from PySide6.QtWidgets import (QApplication,QWidget,QLabel,QPushButton,QVBoxLayout,QHBoxLayout,
                               QComboBox,QListWidget,QListWidgetItem)
from core import defaults
from cast import Character, Stage, portrait
from motion import Spring,clamp
from suit_show import SCENES,SIGNATURE,BOT,DESKTOP,PHYSICS,RARE
from suit_director import BEHAVIOURS,UNLOCKS,CAST_UNLOCKS,profile
import stories
from suit_fx import flare,tile,line
from armour_preview import ACTIONS

ORDER=('monica-geller joey-tribbiani phoebe-buffay ross-geller chandler-bing rachel-green '
       'pam-beesly dwight-schrute jim-halpert michael-scott '
       'batman iron-man spider-man-stark thanos doctor-doom thor superman doctor-strange scarlet-witch princess-leia r2-d2 marty-mcfly '
       'walter-white jesse-pinkman saul-goodman '
       'moko wisp fern thimble pinch gloop echo snowman sundae lupe').split()
assert set(ORDER)==set(stories.PACKS)|{'iron-man'}
GROUPS={'Signature moves':SIGNATURE,'Robot assistant':BOT,'Desktop reactions':DESKTOP,
        'Physics':PHYSICS,'Rare encounters':RARE,'Original routines':dict(ACTIONS)}
ENTRIES={**SCENES,**dict(ACTIONS)}
FACES={'Auto':'auto','Follow':'','Faceplate':'faceplate','Scan':'scan','Welding':'weld','Shades':'shades',
       'Knitwear':'holiday','Peek down':'peek','Pull':'pull','Throw':'throw','Nap':'nap','Music':'music',
       'Call':'calls','Coding':'code','Focus visor':'focus','Crown':'crown'}
REACT={**{k:k for k in stories.SLOTS},'assembly':'faceplate','landing':'peek','workshop':'weld','misfire':'worried','service':'weld',
       'escape':'alert','loop':'shades','tools':'weld','heist':'alert','guard':'nap','foam':'worried',
       'repair':'weld','catch_ball':'happy','charging':'charge','low_power':'battery','delivery':'files',
       'dance_music':'music','terminal':'code','focus_mode':'focus','wake_up':'yawn','transfer':'shades',
       'shower':'scan','invasion':'scan','blackout':'nap','portal':'faceplate','orrery':'night',
       'fireworks':'cheer','patrol':'music','meteor':'scan','repulsor':'shades','cooling':'worried'}
W,H=480,272
STATE=ROOT/'dist'/'motion-lab'/'preview-profile.json'


def label(p,x,y,w,h,text,size,colour,bold=False,align=Qt.AlignCenter):
    p.save()
    font=QFont('Segoe UI')
    font.setPixelSize(size)
    font.setWeight(QFont.DemiBold if bold else QFont.Normal)
    p.setFont(font)
    p.setPen(QColor(colour))
    p.drawText(QRectF(x,y,w,h),align,text)
    p.restore()


def fonts(app):
    if app.platformName()=='offscreen' and sys.platform=='win32':
        for name in ('segoeui.ttf','seguisb.ttf','segoeuib.ttf'):
            QFontDatabase.addApplicationFont(str(Path(os.environ['WINDIR'])/'Fonts'/name))


class Set(Stage):
    suit_preview=True
    suit_peer=None
    def anchor(self):return (W*.49,30.)
    def notice(self,dt):pass
    def life(self):
        if self.hero.mode!='rope':yield from self.comeback()
        self.idle()
        yield float('inf')
    def preview_peer(self):return prepare(self.h,self.i,self.c)


def prepare(hub,island,actor):
    s=Set(hub,island,actor)
    s.right,s.floor=W,H-5
    s.want=93
    s.len.snap(s.want)
    x,y=s.anchor()
    s.gx,s.gy=x,y+s.want
    s.join()
    s.hang()
    s.begin(s.life())
    return s


def panel_image():
    im=QImage(W*2,H*2,QImage.Format_RGB32)
    with QPainter(im) as p:
        p.scale(2,2)
        bg=QRadialGradient(252,136,310)
        for k,c in ((0,'#303f58'),(.58,'#1d2b40'),(1,'#101929')):
            bg.setColorAt(k,QColor(c))
        p.fillRect(QRectF(0,0,W,H),bg)
        rnd=random.Random(37)
        for i in range(106):
            x,y=rnd.randint(0,W),rnd.randint(1,H-7)
            if abs(x-W/2)>111:
                p.fillRect(QRectF(x,y,.6,.6),QColor(138,188,231,rnd.randint(50,144)))
        p.fillRect(QRectF(0,H-5,W,5),QColor('#111825'))
        line(p,0,H-5,W,H-5,'#607997',.7)
    return im


class Theatre:
    def __init__(self,screen,save=False,ensemble=False):
        self.save=save
        self.state=STATE.with_name('cast-profile.json') if ensemble else STATE
        options={**defaults,'sceneDialogue':False,'character':'iron-man','suitMemory':{}}
        if save and self.state.exists():
            try:
                data=json.loads(self.state.read_text('utf8'))
                for k in ('suitMemory','suitBehaviour','castMemories'):
                    if k in data:options[k]=data[k]
            except (OSError,ValueError,TypeError):pass
        self.hub=SimpleNamespace(o=options,packs=SimpleNamespace(now=None,outfit=None),
                                 tops=lambda stage:[(40,192,W-80)])
        self.island=SimpleNamespace(scr=screen)
        self.actor=Character(ROOT/'characters'/'iron-man')
        self.bg=panel_image()
        self.stage=None
        self.pitch=Spring(0,.01)
        self.gaze=Spring(0,.01)
        self.head='auto'
        self.detail=False
        self.start('assembly')

    def reset(self):
        if self.stage:
            self.stage.script.close()
            self.stage.deleteLater()
        self.stage=prepare(self.hub,self.island,self.actor)
        self.done=True
        self.wait=0.
        self.free=True

    def start(self,key):
        self.reset()
        self.key=key
        if not self.stage.perform(key):raise ValueError(key)
        # Keep an interruptible story disposable on a grab, just like Drift.
        self.story=weakref.ref(self.stage.script)
        self.done=self.free=False

    def drop(self):
        self.reset()
        self.stage.release((248,-160))
        self.stage.hero.stand('flail')

    def store(self):
        if not self.save:return
        try:
            STATE.parent.mkdir(exist_ok=True,parents=True)
            tmp=self.state.with_suffix('.tmp')
            tmp.write_text(json.dumps({k:self.hub.o.get(k) for k in ('suitMemory','suitBehaviour','castMemories')}),'utf8')
            tmp.replace(self.state)
        except OSError:pass

    def tick(self,dt):
        s=self.stage
        self.gaze.step(dt,'trail')
        self.pitch.step(dt,'trail')
        s.advance(dt)
        if not self.done and s.script is not self.story():
            self.done=True
            self.store()
        if self.done:self.wait+=dt

    def face(self,p,x,y,u):
        s=self.stage
        kind=self.head if self.head!='auto' else '' if self.free else REACT.get(self.key,'peek')
        if s.grab:kind='pull'
        elif s.hero.mode=='air' and s.hero.stance=='flail':kind='throw'
        t=s.clock+.21
        portrait(p,self.actor,x,y,u,t*4,self.gaze.v,[] if kind=='crown' else [kind],t,1,None,
                 dict(hat='Crown' if kind=='crown' else None,suit_pitch=self.pitch.v))

    def draw(self,p,stage):
        p.save()
        p.setClipRect(QRectF(0,0,W,H),Qt.IntersectClip)
        p.drawImage(QRectF(0,0,W,H),self.bg)
        if not self.free and self.key in ('ledge','perch_edge'):
            tile(p,40,192,W-80,103,7,'#142033','#536888')
            for i,c in enumerate(('#fd7970','#ffd175','#72dbb3')):
                p.setBrush(QColor(c));p.setPen(Qt.NoPen)
                p.drawEllipse(QPointF(53+i*9,201),2.35,2.35)
            line(p,40,211,W-40,211,'#2b405f',.7)
            for j,w in enumerate((74,130,116)):
                tile(p,56,224+j*11,w,3,1.5,'#30405b')
        stage.paint(p)
        tile(p,W/2-84,-12,168,45,11,'#04070c')
        clock='00:00' if not self.free and self.key=='orrery' else '10:09'
        label(p,W/2-78,2,48,27,clock,10,'#fafbff',True)
        label(p,W/2+25,2,54,27,'Mon 14',10,'#ccd6e6')
        self.face(p,W/2,28.5,1.8)
        p.restore()

    def paint(self,p):
        p.save()
        p.setRenderHint(QPainter.Antialiasing)
        p.setRenderHint(QPainter.SmoothPixmapTransform)
        s=self.stage
        if self.detail:
            p.drawImage(QRectF(0,0,W,H),self.bg)
            tile(p,110,-30,260,242,36,'#03060c')
            self.face(p,W*.5,178,10.)
            label(p,0,219,W,31,'Move the pointer to look around',12,'#c3dafa')
        elif s.suit_peer:
            for i,stage in enumerate((s,s.suit_peer)):
                p.save()
                p.translate(i*240+3,63)
                p.scale(.4875,.4875)
                self.draw(p,stage)
                p.restore()
                label(p,i*240,198,240,26,'Display '+str(i+1),11,'#9cc5e9',True)
            label(p,0,23,W,22,'Two-display simulation',12,'#f1f7ff',True)
        else:
            self.draw(p,s)
        p.restore()


class Canvas(QWidget):
    def __init__(self,show,zoom):
        super().__init__()
        self.showcase=show
        self.zoom=zoom
        self.setFixedSize(round(W*zoom),round(H*zoom))
        self.setMouseTracking(True)

    def paintEvent(self,event):
        from PySide6.QtGui import QPainterPath
        with QPainter(self) as p:
            p.scale(self.zoom,self.zoom)
            path=QPainterPath()
            path.addRoundedRect(QRectF(0,0,W,H),9,9)
            p.setClipPath(path)
            p.fillRect(QRectF(0,0,W,H),QColor('#101929'))
            self.showcase.paint(p)

    def forward(self,event):
        t=self.showcase
        q=event.position()/self.zoom
        t.pitch.to=clamp((q.y()-H*.5)/105,-1,1)
        t.gaze.to=clamp((q.x()-W*.5)/160,-1,1)
        if event.button()==Qt.RightButton or t.detail or t.stage.suit_peer:return
        if t.key=='cursor':t.stage.mouse=q.x(),q.y()
        mapped=QMouseEvent(event.type(),q,event.globalPosition(),
                           event.button(),event.buttons(),event.modifiers())
        QApplication.sendEvent(t.stage,mapped)
        self.setCursor(Qt.ClosedHandCursor if t.stage.grab else Qt.OpenHandCursor)

    mousePressEvent=mouseMoveEvent=mouseReleaseEvent=forward

    def leaveEvent(self,event):
        self.showcase.pitch.to=.4
        self.showcase.gaze.to=0.


class Studio(QWidget):
    def __init__(self,app,check=False,ensemble=False):
        super().__init__()
        self.ensemble=ensemble
        self.setWindowTitle('Drift   /   Cast Studio' if ensemble else 'Drift   /   Iron Man Studio')
        self.t=t=Theatre(app.primaryScreen(),not check,ensemble)
        self.setStyleSheet("""
            QWidget{background:#0d121d;color:#f1f6ff;font:14px "Segoe UI";}
            QLabel#name{font:600 23px "Segoe UI";}
            QLabel#muted{color:#a5b6d2;font:13px "Segoe UI";}
            QLabel#accent{color:#82e5d8;font:600 13px "Segoe UI";}
            QPushButton,QComboBox{padding:7px 11px;background:#1d293e;border:1px solid #33435d;border-radius:7px;}
            QComboBox{padding-right:20px;}
            QComboBox QAbstractItemView{background:#182437;selection-background-color:#29516a;padding:4px;}
            QPushButton:hover,QComboBox:hover{background:#293b55;}
            QPushButton:checked,QPushButton#play{background:#82e5d8;color:#0c2732;font-weight:600;}
            QListWidget{outline:0;border:none;background:#121c2d;border-radius:10px;padding:6px;}
            QListWidget::item{padding:6px 9px;border-radius:6px;}
            QListWidget::item:hover{background:#22324c;}
            QListWidget::item:selected{background:#234859;color:#adfff1;}
            QScrollBar:vertical{background:#121c2d;border:none;width:7px;}
            QScrollBar::handle:vertical{background:#425673;border-radius:3px;min-height:32px;}
            QScrollBar::add-line:vertical,QScrollBar::sub-line:vertical{height:0;}
        """)
        def row(layout):
            box=QHBoxLayout()
            box.setSpacing(8)
            layout.addLayout(box)
            return box
        def text(box,title,kind='muted'):
            w=QLabel(title)
            w.setObjectName(kind)
            box.addWidget(w)
            return w
        def button(box,title,slot=None,toggle=False):
            b=QPushButton(title)
            b.setCheckable(toggle)
            if slot:b.clicked.connect(slot)
            box.addWidget(b)
            return b
        def choice(box,options,current,slot):
            combo=QComboBox()
            combo.addItems(list(options))
            combo.setCurrentText(current)
            combo.currentTextChanged.connect(slot)
            box.addWidget(combo)
            return combo
        root=QVBoxLayout(self)
        root.setContentsMargins(20,14,20,16)
        root.setSpacing(14)
        top=row(root)
        text(top,'DRIFT   /','accent')
        text(top,'Cast Studio' if ensemble else 'Iron Man Studio','name')
        top.addStretch()
        if ensemble:
            self.order=ORDER
            self.cast=QComboBox()
            self.cast.setMaxVisibleItems(17)
            for key in ORDER:
                pack=json.loads((ROOT/'characters'/key/'character.json').read_text('utf-8-sig'))
                self.cast.addItem(pack['name'],key)
            self.cast.setFixedWidth(206)
            top.addWidget(self.cast)
            self.pixel=button(top,'Pixel',self.look_changed,True)
            top.addStretch()
        text(top,'Personality')
        self.behaviour=choice(top,BEHAVIOURS,t.stage.director.snapshot()['behaviour'],self.style_changed)
        main=row(root)
        main.setSpacing(16)
        left=QVBoxLayout()
        left.setSpacing(10)
        main.addLayout(left)
        area=app.primaryScreen().availableGeometry()
        zoom=1.5 if check or area.width()>=1060 and area.height()>=722 else 1.25 if area.width()>=920 else 1
        self.canvas=Canvas(t,zoom)
        left.addWidget(self.canvas)
        controls=row(left)
        button(controls,'Previous',lambda:self.skip(-1))
        self.replay=button(controls,'Replay',lambda:self.play(self.t.key))
        self.replay.setObjectName('play')
        button(controls,'Next',lambda:self.skip(1))
        controls.addStretch()
        self.rope=button(controls,'Try rope',lambda:self.interact(False))
        self.drop=button(controls,'Drop',lambda:self.interact(True))
        self.slow=button(controls,'Slow motion',toggle=True)
        self.tour=button(controls,'Auto tour',toggle=True)
        self.tour.setChecked(True)
        controls=row(left)
        text(controls,'Portrait' if ensemble else 'Helmet')
        self.faces=choice(controls,FACES,'Auto',self.change_head)
        self.zoom=button(controls,'Close-up',self.zoom_in,True)
        controls.addStretch()
        if ensemble:
            self.rotate=button(controls,'Cast tour',self.cast_tour,True)
            self.tour.clicked.connect(lambda:self.rotate.setChecked(False))
        button(controls,'Surprise me',self.surprise)
        self.traits=text(left,'','accent')
        self.unlock=text(left,'')
        right=QVBoxLayout()
        main.addLayout(right)
        self.count=text(right,'','accent')
        self.picker=listing=QListWidget()
        listing.setFixedWidth(246)
        listing.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        right.addWidget(listing)
        listing.currentItemChanged.connect(self.select)
        text(root,'Drag on the rope or move the pointer to guide the portrait. Desktop events and displays are simulated.')
        if ensemble:
            self.cast.currentIndexChanged.connect(self.change_actor)
            self.change_actor(0)
        else:
            self.load_sections(GROUPS)
            self.play(t.key)
        self.last=time.perf_counter()
        self.timer=QTimer(self)
        self.timer.setTimerType(Qt.PreciseTimer)
        self.timer.timeout.connect(self.frame)
        self.timer.start(16)

    def load_sections(self,sections):
        self.items={}
        listing=self.picker
        listing.blockSignals(True)
        listing.clear()
        for name,entries in sections.items():
            header=QListWidgetItem(name.upper())
            header.setFlags(Qt.NoItemFlags)
            header.setForeground(QColor('#879fbd'))
            header.setSizeHint(QSize(200,33))
            listing.addItem(header)
            for key,title in entries.items():
                item=QListWidgetItem(title)
                item.setData(Qt.UserRole,key)
                self.items[key]=item
                listing.addItem(item)
        listing.blockSignals(False)

    def change_actor(self,index):
        key=self.order[index]
        t=self.t
        actor=t.actor=Character(ROOT/'characters'/key)
        t.hub.o['character']=key
        iron=key=='iron-man'
        self.pixel.setEnabled(not iron)
        self.pixel.setChecked(False)
        self.behaviour.blockSignals(True)
        self.behaviour.setCurrentText(profile(t.hub.o,key)['behaviour'])
        self.behaviour.blockSignals(False)
        self.faces.blockSignals(True)
        self.faces.clear()
        self.faces.addItems(list(FACES) if iron else ['Auto','Follow','Signature','Peek down','Pull','Throw',
                             'Nap','Music','Call','Coding','Focus visor','Knitwear','Crown'])
        self.faces.blockSignals(False)
        t.head='auto'
        if iron:
            self.load_sections(GROUPS)
        else:
            job,_,titles=stories.profile(key)
            originals={k:k.replace('_',' ').capitalize() for k in actor.tricks}
            if key=='thor':
                from thor import MOVES
                originals.update(MOVES,character_bit='Inspect an Asgardian rune')
            if key=='superman':
                from superman import MOVES
                originals.update(MOVES,character_bit='Take a photo for the Daily Planet')
            if key=='doctor-strange':
                from strange import MOVES
                originals.update(MOVES,character_bit='Inspect the Eye of Agamotto')
            if key=='scarlet-witch':
                from scarlet import MOVES
                originals.update(MOVES,character_bit='Study a rune')
            if key=='doctor-doom':
                from doom import MOVES
                originals.update(MOVES,character_bit='Inspect the crown')
            if actor.routine:
                main=next((k for k in actor.tricks if k not in ('climb','wave','swing')),None)
                if main:originals[main]=actor.routine
            self.load_sections({job:dict(zip(stories.SLOTS,titles)),
                   'Desktop reactions':DESKTOP,
                   'Physics':{**PHYSICS,'patrol':'Walk and turn','portal':'Portal crossing'},
                   'Original routines':originals})
        self.play(next(iter(self.items)))
        self.picker.scrollToTop()

    def look_changed(self,on):
        c=self.t.actor
        c.parts=None if on else c.rendered
        self.play(self.t.key)

    def cast_tour(self,on):
        if on:
            self.tour.setChecked(True)
            self.play(next(iter(self.items)))


    def skip(self,n):
        keys=list(self.items)
        self.play(keys[(keys.index(self.t.key)+n)%len(keys)])

    def interact(self,drop):
        self.tour.setChecked(False)
        if self.ensemble:self.rotate.setChecked(False)
        if self.zoom.isChecked():self.zoom.click()
        if drop:self.t.drop()
        else:self.t.reset()
        self.count.setText('FREE PLAY     /     '+('Drop' if drop else 'Rope'))
        self.canvas.update()

    def select(self,item,*_):
        if item and item.data(Qt.UserRole):self.play(item.data(Qt.UserRole))

    def play(self,key):
        self.t.start(key)
        self.picker.blockSignals(True)
        self.picker.setCurrentItem(self.items[key])
        self.picker.scrollToItem(self.items[key])
        self.picker.blockSignals(False)
        self.count.setText(f'SCENES      {list(self.items).index(key)+1:02}   /   {len(self.items)}')
        self.stats()
        self.canvas.update()

    def surprise(self):
        self.play(self.t.stage.director.choose(list(self.items)))

    def style_changed(self,name):
        self.t.stage.director.set_behaviour(name)
        self.t.store()

    def change_head(self,title):
        self.t.head=FACES.get(title,'token')

    def zoom_in(self,on):
        self.t.detail=on

    def stats(self):
        s=self.t.stage.director.snapshot()
        self.traits.setText('        '.join(f'{k.capitalize()}   {s[k]}' for k in
                                         ('energy','curiosity','confidence','friendship')))
        rewards=UNLOCKS if self.t.actor.id=='iron-man' else CAST_UNLOCKS
        next_up=next((f'Next automatic trick    {self.items[key].text()} at {goal} friendship'
                      for key,goal in rewards.items() if key not in s['unlocked']),'All automatic tricks unlocked')
        self.unlock.setText(next_up)

    def frame(self):
        now=time.perf_counter()
        dt=min(.05,now-self.last)
        self.last=now
        if not self.isMinimized():self.step(dt)

    def step(self,dt):
        was=self.t.done
        self.t.tick(dt*(.33 if self.slow.isChecked() else 1))
        if was!=self.t.done:self.stats()
        s=self.t.stage
        if self.t.done and self.t.wait>.8 and self.tour.isChecked() and s.hero.mode=='rope' and not (s.grab or s.performing):
            if self.ensemble and self.rotate.isChecked():
                self.cast.setCurrentIndex((self.cast.currentIndex()+1)%len(self.order))
            else:self.skip(1)
        self.canvas.update()

    def closeEvent(self,event):
        self.timer.stop()
        self.t.store()
        self.t.stage.script.close()
        super().closeEvent(event)


def smoke(app,studio):
    from PySide6.QtTest import QTest
    studio.timer.stop()
    for mode in BEHAVIOURS:
        studio.behaviour.setCurrentText(mode)
        assert studio.t.stage.director.snapshot()['behaviour']==mode
        studio.surprise()
    studio.behaviour.setCurrentText('Playful')
    studio.zoom.click()
    for mode in FACES:
        studio.faces.setCurrentText(mode)
        studio.step(.03)
        assert studio.t.detail and studio.t.head==FACES[mode]
        studio.grab()
    studio.zoom.click()
    studio.faces.setCurrentText('Auto')
    studio.tour.click()
    studio.slow.click()
    studio.replay.click()
    studio.step(.03)
    assert studio.t.stage.clock<.02
    studio.slow.click()
    for key,item in studio.items.items():
        studio.picker.setCurrentItem(item)
        studio.replay.click()
        assert studio.t.key==key
        for j in range(540):
            studio.step(1/30)
            if j%30==0:studio.grab()
            if key=='foam' and j==82:studio.grab().save(str(STATE.parent/'studio.png'))
            if studio.t.done:break
        assert studio.t.done,key
        app.processEvents()
    studio.drop.click()
    s=studio.t.stage
    assert s.hero.mode=='air'
    for _ in range(480):studio.step(1/60)
    assert s.hero.mode=='rope' and s.hero.armour.recovery>0
    studio.rope.click()
    s=studio.t.stage
    pt=QPointF(s.hero.x*studio.canvas.zoom,s.hero.y*studio.canvas.zoom).toPoint()
    QTest.mousePress(studio.canvas,Qt.LeftButton,pos=pt)
    assert s.grab is s.hero
    target=pt+QPointF(42,23).toPoint()
    QTest.mouseMove(studio.canvas,target)
    studio.step(1/60)
    QTest.mouseRelease(studio.canvas,Qt.LeftButton,pos=target)
    assert s.grab is None
    studio.tour.click()
    for _ in range(60):studio.step(1/60)
    assert studio.t.key=='assembly'
    print('Studio passed all scene selections, four behaviours, auto tour, slow motion, helmet modes and drag.')


if __name__=='__main__':
    app=QApplication([])
    fonts(app)
    check='--check' in sys.argv
    if check:STATE.parent.mkdir(parents=True,exist_ok=True)
    ensemble='--cast' in sys.argv
    studio=Studio(app,check,ensemble)
    studio.adjustSize()
    studio.setFixedSize(studio.size())
    studio.show()
    if check:
        app.processEvents()
        if ensemble:
            from cast_studio_test import exercise
            exercise(app,studio)
        else:smoke(app,studio)
        studio.close()
    else:sys.exit(app.exec())
