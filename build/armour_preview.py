"""Standalone, local preview of the two Drift render paths. No tray or settings writes."""
from pathlib import Path
import os, sys, time
from types import SimpleNamespace
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'app'))
if '--check' in sys.argv:
    os.environ['QT_QPA_PLATFORM'] = 'offscreen'
from PySide6.QtCore import Qt, QTimer, QPointF
from PySide6.QtGui import QColor, QFontDatabase, QMouseEvent, QPainter, QRadialGradient, QCursor
from PySide6.QtWidgets import (QApplication, QWidget, QPushButton, QVBoxLayout,
                               QHBoxLayout, QLabel, QButtonGroup)
from cast import Character, Stage, portrait
from motion import Spring, clamp
from core import defaults

ACTIONS = [('patrol','Walk and turn'),('meteor','Meteor'),('wave','Wave'),('character_bit','Diagnostics'),('repulsor','Flight'),
           ('swing','Swing'),('climb','Climb')]
HEADS = [('','Follow'),('music','Music'),('crown','Crown'),('calls','Call'),
         ('code','Code'),('focus','Read'),('nap','Nap')]
WIDTH,HEIGHT = 816,454
ZOOM = 2


class TestStage(Stage):
    def anchor(self):
        return 208.,31.

    def notice(self,dt):
        pass

    def life(self):
        # Only explicitly requested actions run in the review window.
        self.idle()
        yield float('inf')


class Canvas(QWidget):
    def __init__(self,owner):
        super().__init__(owner)
        self.setFixedSize(WIDTH,HEIGHT)
        self.setCursor(Qt.OpenHandCursor)
        self.anchor = SimpleNamespace(scr=owner.screen())
        self.hub = SimpleNamespace(o={**defaults,'sceneDialogue':False},
                                   packs=SimpleNamespace(now=None,outfit=None))
        self.actor = Character(ROOT/'characters'/'iron-man')
        self.gaze = Spring(0,.012)
        self.activity = ''
        self.stage = None
        self.use(True)

    def use(self,prototype):
        if self.stage:
            self.stage.deleteLater()
        s = self.stage = TestStage(self.hub,self.anchor,self.actor)
        if not prototype:
            s.hero.armour = None
        s.right = WIDTH/ZOOM
        s.floor = HEIGHT/ZOOM-4
        s.want = 72
        s.gx,s.gy = 208.,103.
        s.len.snap(s.want)
        s.join()
        s.hang()
        s.begin(s.life())
        self.update()

    def paintEvent(self,event):
        with QPainter(self) as p:
            p.setRenderHint(QPainter.Antialiasing)
            field = QRadialGradient(425,243,480)
            field.setColorAt(0,QColor('#344255'))
            field.setColorAt(.58,QColor('#202937'))
            field.setColorAt(1,QColor('#121924'))
            p.setBrush(field)
            p.setPen(Qt.NoPen)
            p.drawRoundedRect(self.rect(),16,16)
            p.scale(ZOOM,ZOOM)
            self.stage.paint(p)
            p.setPen(Qt.NoPen)
            p.setBrush(QColor('#030507'))
            p.drawRoundedRect(145,-10,118,43,11,11)
            if self.stage.hero.armour:
                now = self.stage.clock
                crown = self.activity=='crown'
                portrait(p,self.actor,204,29,1.88,now*4,self.gaze.v,
                         [] if crown else self.activity.split(),now,1,None,
                         {'hat':'Crown' if crown else 'None'})
            else:
                p.translate(204,17)
                p.scale(2,2)
                self.actor.parts.draw(p,'head')

    def forward(self,event):
        if event.button() == Qt.RightButton:
            return
        mapped = QMouseEvent(event.type(),event.position()/ZOOM,event.globalPosition(),
                             event.button(),event.buttons(),event.modifiers())
        QApplication.sendEvent(self.stage,mapped)
        self.setCursor(Qt.ClosedHandCursor if self.stage.grab else Qt.OpenHandCursor)

    mousePressEvent = mouseMoveEvent = mouseReleaseEvent = forward


class Preview(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle('Drift   /   Iron Man motion study')
        self.setStyleSheet("""
          QWidget { font-family: 'Segoe UI'; color: #e8edf4; font-size: 14px; background: #0d1118 }
          QPushButton { background: #202837; border: 1px solid #303a49; border-radius: 9px;
                        padding: 8px 12px; font-weight: 600 }
          QPushButton:hover { background: #344355 }
          QPushButton:pressed, QPushButton:checked { background: #9ddfff; color: #071b2a }
          QLabel#title { font-size: 22px; font-weight: 600 }
          QLabel#help { color: #a6b4c4; font-size: 13px }
          QLabel#state { color: #9ddfff; font-weight: 600 }
        """)
        box = QVBoxLayout(self)
        box.setContentsMargins(22,18,22,17)
        box.setSpacing(14)
        top = QHBoxLayout()
        header = QLabel('Iron Man')
        header.setObjectName('title')
        top.addWidget(header)
        top.addStretch()
        self.versions = QButtonGroup(self)
        for number,name in enumerate(['Drift 1.4.1','Prototype']):
            button = QPushButton(name)
            button.setCheckable(True)
            self.versions.addButton(button,number)
            top.addWidget(button)
        self.versions.button(1).setChecked(True)
        self.versions.idClicked.connect(self.switch)
        box.addLayout(top)
        self.canvas = Canvas(self)
        box.addWidget(self.canvas,0,Qt.AlignHCenter)
        buttons = QHBoxLayout()
        self.buttons = {}
        for key,name in ACTIONS:
            b = self.buttons[key] = QPushButton(name)
            buttons.addWidget(b)
            b.clicked.connect(lambda checked=False,k=key:self.play(k))
        box.addLayout(buttons)
        buttons = QHBoxLayout()
        buttons.addWidget(QLabel('Notch'))
        self.heads = QButtonGroup(self)
        for index,(key,name) in enumerate(HEADS):
            b = QPushButton(name)
            b.setCheckable(True)
            self.heads.addButton(b,index)
            buttons.addWidget(b)
        self.heads.button(0).setChecked(True)
        self.heads.idClicked.connect(lambda i:setattr(self.canvas,'activity',HEADS[i][0]))
        buttons.addStretch()
        self.auto = QPushButton('Auto play')
        self.auto.setCheckable(True)
        self.auto.setChecked(True)
        buttons.addWidget(self.auto)
        self.slow = QPushButton('Slow motion')
        self.slow.setCheckable(True)
        buttons.addWidget(self.slow)
        box.addLayout(buttons)
        bottom = QHBoxLayout()
        help_text = QLabel('Drag to swing or tap to wave. Switch versions to reset the scene.')
        help_text.setObjectName('help')
        self.state = QLabel()
        self.state.setObjectName('state')
        self.state.setMinimumWidth(275)
        self.state.setAlignment(Qt.AlignRight|Qt.AlignVCenter)
        bottom.addWidget(help_text)
        bottom.addStretch()
        bottom.addWidget(self.state)
        box.addLayout(bottom)
        self.pending = None
        self.rest = 0.
        self.last = time.perf_counter()
        self.timer = QTimer(self,timerType=Qt.PreciseTimer)
        self.timer.timeout.connect(self.frame)
        self.timer.start(16)
        self.play('patrol')

    def switch(self,index):
        self.pending = None
        self.canvas.use(bool(index))
        for k in ('patrol','meteor'):
            self.buttons[k].setEnabled(bool(index))
        for b in self.heads.buttons():
            b.setEnabled(bool(index))
        self.play('patrol' if index else 'wave')

    def play(self,key):
        self.rest = 0.
        self.pending = None if self.canvas.stage.perform(key) else key

    def frame(self):
        now = time.perf_counter()
        dt = min(.034,now-self.last)
        self.last = now
        if not self.isMinimized():
            self.step(dt*(.33 if self.slow.isChecked() else 1.))

    def step(self,dt):
        stage = self.canvas.stage
        self.canvas.gaze.to = clamp((self.canvas.mapFromGlobal(QCursor.pos()).x()-WIDTH/2)/175,-1.,1.)
        self.canvas.gaze.step(dt,'trail')
        stage.advance(dt)
        if self.pending and stage.perform(self.pending):
            self.pending = None
        if self.auto.isChecked() and not (self.pending or stage.grab or stage.performing):
            self.rest += dt
            if self.rest > 1.25:
                keys = [key for key,_ in ACTIONS if self.buttons[key].isEnabled()]
                index = keys.index(stage.lasttrick) if stage.lasttrick in keys else -1
                self.play(keys[(index+1)%len(keys)])
        else:
            self.rest = 0.
        action = dict(ACTIONS).get(stage.lasttrick,'') if stage.performing else 'Idle'
        if self.pending:
            action += '   /   Next   '+dict(ACTIONS)[self.pending]
        self.state.setText('Holding' if stage.grab else action)
        self.canvas.update()


def smoke(app,window):
    from PySide6.QtTest import QTest
    window.timer.stop()
    for version in (0,1):
        window.versions.button(version).click()
        s = window.canvas.stage
        assert bool(s.hero.armour) == bool(version)
        for _ in range(685 if version else 210):
            window.step(1/60)
        assert s.lasttrick == ('meteor' if version else 'character_bit') and s.performing
        window.auto.click()
        window.slow.click()
        assert window.slow.isChecked()
        window.slow.click()
        for key,_ in ACTIONS:
            if not window.buttons[key].isEnabled():
                assert not version and key in ('patrol','meteor')
                continue
            window.buttons[key].click()
            for i in range(1200):
                window.step(1/60)
                if version and i%60==0:
                    window.heads.button((i//60)%len(HEADS)).click()
                if i%20==0:
                    window.grab()
                if i==120 and version and key=='repulsor':
                    window.grab().save('dist/motion-lab/preview.png')
                if i==110 and version and key=='character_bit':
                    window.grab().save('dist/motion-lab/preview-holo.png')
                if not s.performing and not window.pending:
                    break
            assert i<1199 and s.lasttrick==key and s.hero.mode=='rope',key
        pt = QPointF(s.hero.x*ZOOM,s.hero.y*ZOOM).toPoint()
        QTest.mousePress(window.canvas,Qt.LeftButton,pos=pt)
        assert s.grab is s.hero
        QTest.mouseMove(window.canvas,pt+QPointF(38,18).toPoint())
        window.step(1/60)
        QTest.mouseRelease(window.canvas,Qt.LeftButton,pos=pt+QPointF(38,18).toPoint())
        assert s.grab is None
        window.auto.click()
    print('Both render paths, 12 actions, seven notch modes, auto play, queue, slow motion and mouse input passed.')


if __name__ == '__main__':
    app = QApplication([])
    if sys.platform == 'win32' and app.platformName() == 'offscreen':
        for name in ('segoeui.ttf','seguisb.ttf','segoeuib.ttf'):
            QFontDatabase.addApplicationFont(str(Path(os.environ['WINDIR'])/'Fonts'/name))
    window = Preview()
    window.adjustSize()
    window.setFixedSize(window.size())
    window.show()
    if '--check' in sys.argv:
        app.processEvents()
        smoke(app,window)
        window.close()
    else:
        sys.exit(app.exec())
