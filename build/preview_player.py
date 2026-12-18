"""Local player for one active companion and up to nine visiting sprite packs."""
import os
import sys
import tempfile
from copy import copy
from pathlib import Path
from types import SimpleNamespace

HERE = Path(__file__).resolve().parent
if HERE.name == 'build':
    sys.path[:0] = [str(HERE.parent / 'app'), str(HERE)]

from PySide6.QtCore import QPointF, QRectF, QTimer, Qt
from PySide6.QtGui import QColor, QCursor, QFontMetricsF, QIcon, QImage, QPainter, QPainterPath
from PySide6.QtWidgets import QApplication, QMenu, QMessageBox, QWidget

import community_sprites
from art import font, icon, label, rect
from cast import CREW_CLIPS, Character, Stage, portrait
from preview_crossing import Crossing

FORECASTS = {'sun':'Sunny', 'cloud':'Cloudy', 'rain':'Rain', 'snow':'Snow',
             'wind':'Windy', 'storm':'Storm'}


def load_actor(source, visitors, root):
    """Load the same set of characters from loose inputs or the bundled Artwork folder."""
    if len(visitors) > 9:
        raise ValueError('Choose at most nine guest sprite ZIPs.')
    actors = {}
    for pack in (source, *visitors):
        key, = community_sprites.install(pack, root)
        if key in actors:
            raise ValueError('The preview needs a different character in each pack.')
        actor = Character(root / key)
        if not actor.parts:
            raise ValueError(f'{pack.name} has no usable sprite frames.')
        actors[key] = actor
    main, *guests = actors.values()
    return with_visitors(main, guests)


def with_visitors(main, guests):
    main.guest_actors = tuple(guests)
    # Existing solo-visitor routines expect the captain even if another guest
    # was supplied first, or the filesystem enumerates the ZIPs in reverse.
    main.guest_actor = next((g for g in guests if {'clip-pistol','clip-lunch'} <= g.clips.keys()),
                            guests[0] if guests else None)
    return main


class Preview(QWidget):
    """Small docked controls. No Drift hub, preferences, hotkeys or tray."""
    buttons = ((208, 'Media', 'Play action'), (242, 'Next', 'Play next action'),
               (276, 'Close', 'Close preview (Esc)'))

    def __init__(self, actor, check=False):
        super().__init__(None, Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.NoDropShadowWindowHint)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setAttribute(Qt.WA_DontShowOnScreen, check)
        self.setMouseTracking(True)
        self.setFixedSize(322, 48)
        self.scr = QApplication.screenAt(QCursor.pos()) or QApplication.primaryScreen()
        self.setScreen(self.scr)
        self.position()
        self.scr.availableGeometryChanged.connect(self.position)
        self.check = check
        self.auto = True
        self.zoom_factor = 1
        self.poll = QTimer(self)
        self.poll.timeout.connect(self.sync)
        self.crew = (actor, *getattr(actor, 'guest_actors', ()))
        self.lead = None
        self.select_actor(0)

    def select_actor(self, index):
        if self.lead == index:
            return
        actor = self.crew[index]
        if self.lead is not None:
            self.poll.stop()
            self.crossing.close()
            self.stage.close()
            self.stage.script.close()
            self.stage.deleteLater()
            # Share the loaded artwork, but keep visitor lists local to the new stage.
            actor = with_visitors(copy(actor), self.crew[:index] + self.crew[index + 1:])
        self.lead = index
        self.setWindowTitle('Drift Preview · ' + actor.name)
        self.actor = actor
        self.titles = {k: c['title'] for k, c in actor.clips.items()}
        climb = 'Rope climb'
        if not CREW_CLIPS.isdisjoint(actor.clips):
            climb = 'Crew rope race'
        elif 'clip-relay' in actor.clips and getattr(actor,'guest_actor',None):
            climb = 'Rope race'
        self.titles.update(climb=climb, swing='Swing', wave='Wave')
        self.actions = list(self.titles)
        metrics = [(n,QFontMetricsF(font(n,True))) for n in (13,12)]
        self.compact = []
        for title in self.titles.values():
            name = title.partition(' · ')[0]
            size = next((n for n,m in metrics if m.horizontalAdvance(name)<=129),11)
            self.compact.append((name,size))
        self.index = 0
        self.hover = None
        self.hub = SimpleNamespace(
            o=dict(adventure='Lively', sceneDialogue=False),
            packs=SimpleNamespace(now=None, outfit=None), expression=lambda: '',
            calm=lambda: not self.auto, settings=lambda _: self.menu(QCursor.pos()))
        if 'clip-forecast' in actor.clips:
            self.hub.forecast_preview = 'rain'
        self.stage = Stage(self.hub, self, actor)
        self.crossing = Crossing(self)
        self.stage.setAttribute(Qt.WA_DontShowOnScreen, self.check)
        self.stage.setWindowTitle(self.windowTitle() + ' · Companion')
        self.animated = bool(actor.parts.extra['head'].get('dedicated'))
        self.status = None
        self.show()
        self.stage.show()
        self.sync()
        if self.check:
            self.stage.timer.stop()
        else:
            self.poll.start(50 if self.animated else 120)

    def position(self):
        area = self.scr.availableGeometry()
        self.move(area.x() + (area.width() - self.width()) // 2, area.y())
        if hasattr(self, 'stage'):
            self.stage.setGeometry(area)
            self.stage.right, self.stage.floor = area.width(), area.height() - 2

    def island(self):
        return self.geometry().adjusted(12, 0, -12, 0)

    def sync(self):
        self.crossing.sync()
        s = self.stage
        # Change scale while attached so the grip stays pinned. A floor scene's
        # step distance and impact coordinates are fixed until the return.
        unit = self.actor.unit * self.zoom_factor
        if s.hero.u != unit and s.hero.mode == 'rope' and not s.grab:
            s.hero.u = unit
            s.hang()
            s.redraw()
        current = s.pending_trick or (s.lasttrick if s.performing else None)
        if current in self.actions:
            self.index = self.actions.index(current)
        status = (self.index, bool(s.pending_trick), s.performing, s.hero.u != unit)
        if status != self.status:
            self.status = status
            self.update()
        elif self.animated:
            self.update(16, 0, 50, 48)

    def zoom(self, factor):
        self.zoom_factor = factor
        self.sync()

    def play(self, step=0):
        self.index = (self.index + step) % len(self.actions)
        self.stage.request_trick(self.actions[self.index])
        self.sync()

    def drop(self):
        s = self.stage
        if s.hero.mode == 'rope' and not s.grab:
            s.pending_trick = None
            s.clear()
            s.release((160, -40))
            s.begin(s.life())
            s.len.to = s.want
            self.sync()

    def menu(self, point):
        menu = QMenu(self)
        menu.setStyleSheet("""
            QMenu {background:#15161b; color:#f4f6fa; border:1px solid #36383e;
                   padding:6px; font:13px 'Segoe UI'}
            QMenu::item {padding:6px 22px; border-radius:6px}
            QMenu::item:selected {background:#264742; color:#a6f5d9}
            QMenu::item:disabled {color:#83848c}
            QMenu::separator {height:1px; margin:5px; background:#34363c}
        """)
        leads = {}
        if len(self.crew) > 1:
            crew = menu.addMenu('Switch character')
            for index, actor in enumerate(self.crew):
                option = crew.addAction(actor.name.replace('&', '&&'))
                option.setCheckable(True)
                option.setChecked(index == self.lead)
                leads[option] = index
            menu.addSeparator()
        picks = [menu.addAction(self.titles[a].replace('&', '&&')) for a in self.actions]
        picks[self.index].setCheckable(True)
        picks[self.index].setChecked(True)
        menu.addSeparator()
        conditions = {}
        if 'clip-forecast' in self.actions:
            weather = menu.addMenu('Preview weather')
            for code, title in FORECASTS.items():
                option = weather.addAction(title)
                option.setCheckable(True)
                option.setChecked(code == self.hub.forecast_preview)
                conditions[option] = code
        drop = menu.addAction('Drop and return')
        drop.setEnabled(self.stage.hero.mode == 'rope')
        auto = menu.addAction('Automatic adventures')
        auto.setCheckable(True)
        auto.setChecked(self.auto)
        large = menu.addAction('Double size (2×)')
        large.setCheckable(True)
        large.setChecked(self.zoom_factor == 2)
        menu.addSeparator()
        close = menu.addAction('Close preview\tEsc')
        choice = menu.exec(point)
        if choice in leads:
            self.select_actor(leads[choice])
        elif choice in picks:
            self.index = picks.index(choice)
            self.play()
        elif choice in conditions:
            self.hub.forecast_preview = conditions[choice]
            self.index = self.actions.index('clip-forecast')
            self.play()
        elif choice == drop:
            self.drop()
        elif choice == auto:
            self.auto = auto.isChecked()
        elif choice == large:
            self.zoom(2 if large.isChecked() else 1)
        elif choice == close:
            self.close()
        menu.deleteLater()

    def paintEvent(self, event):
        with QPainter(self) as p:
            p.setRenderHint(QPainter.Antialiasing)
            p.setRenderHint(QPainter.SmoothPixmapTransform)
            p.translate(12, 0)
            # Same docked shoulders and lower corners as Drift's compact notch.
            path = QPainterPath(QPointF(-12, 0))
            path.cubicTo(-5, 0, 0, 5, 0, 12)
            path.lineTo(0, 27)
            path.cubicTo(0, 42, 6, 48, 21, 48)
            path.lineTo(277, 48)
            path.cubicTo(292, 48, 298, 42, 298, 27)
            path.lineTo(298, 12)
            path.cubicTo(298, 5, 303, 0, 310, 0)
            path.closeSubpath()
            p.fillPath(path, QColor('#08090b'))
            pale, mint = QColor('#f7f8fb'), QColor('#8ee9ca')
            if self.hover == 'menu':
                rect(p, 8, 4, 180, 39, 13, QColor('#1e2127'))
            now = self.stage.clock + 1
            cursor = self.mapFromGlobal(QCursor.pos())
            styles = ('pull',) if self.stage.grab else ('peek',) if self.stage.performing else ()
            portrait(p, self.actor, 30, 40, 2.5, now * 4, (cursor.x()-42)/240,
                     styles, now, options={'suit_pitch': (cursor.y()-24)/360})
            # Save the full action description for the menu. The compact
            # notch has room for the scene name and a separate status line.
            title, size = self.compact[self.index]
            status = 'Queued' if self.stage.pending_trick else 'Playing' if self.stage.performing else self.actor.name
            if self.actions[self.index] == 'clip-forecast' and not self.stage.pending_trick:
                status = FORECASTS[self.hub.forecast_preview]
            if self.stage.hero.u != self.actor.unit * self.zoom_factor:
                status = f'{self.zoom_factor}× next'
            label(p, 54, 5, 129, 19, title, size, pale, True)
            label(p, 54, 24, 129, 17, f'{self.index+1:02} / {len(self.actions):02}   ·   {status}', 11, mint)
            for x, key, _ in self.buttons:
                hover = key == self.hover
                if key == 'Media' or hover:
                    color = ('#c0ffea' if hover else '#8ee9ca') if key == 'Media' else '#30333a'
                    rect(p, x - 14, 10, 28, 28, 14, QColor(color))
                icon(p, x, 24, key, QColor('#132b24') if key == 'Media' else pale, 15)

    def hit(self, x):
        return next(((key, tip) for cx, key, tip in self.buttons if abs(x - 12 - cx) < 17),
                    ('menu', 'Switch character or choose an action' if len(self.crew) > 1 else 'Choose an action or drop your companion'))

    def mouseMoveEvent(self, event):
        key, tip = self.hit(event.position().x())
        if self.hover != key:
            self.hover = key
            self.setCursor(Qt.PointingHandCursor)
            self.setToolTip(tip)
            self.update()

    def leaveEvent(self, event):
        self.hover = None
        self.update()

    def mousePressEvent(self, event):
        key, _ = self.hit(event.position().x())
        if event.button() == Qt.RightButton or key == 'menu':
            self.menu(event.globalPosition().toPoint())
        elif event.button() == Qt.LeftButton:
            {'Media': self.play, 'Next': lambda: self.play(1), 'Close': self.close}[key]()

    def keyPressEvent(self, event):
        if event.key() == Qt.Key_Escape:
            self.close()
        elif event.key() == Qt.Key_Space:
            self.play()
        elif event.key() == Qt.Key_Right:
            self.play(1)
        elif event.key() in (Qt.Key_1, Qt.Key_2):
            self.zoom(1 if event.key() == Qt.Key_1 else 2)
        else:
            super().keyPressEvent(event)

    def closeEvent(self, event):
        self.poll.stop()
        self.crossing.close()
        self.stage.close()
        super().closeEvent(event)
        QApplication.quit()


def verify_switches(window):
    """Interrupt queued actions, exercise the new lead and finally restore the captain."""
    if len(window.crew) == 1:
        return
    from rope_race import crew
    window.auto = False
    window.zoom(2)
    for i in range(1, len(window.crew) + 1):
        index = i % len(window.crew)
        previous, crossing = window.stage, window.crossing
        window.play()
        window.play(1)
        assert previous.performing and previous.pending_trick
        window.select_actor(index)
        assert not previous.isVisible() and not previous.timer.isActive() and crossing.guest is None
        s = window.stage
        assert s.c.parts is window.crew[index].parts and s.hero.u == s.c.unit * 2
        assert s.c.guest_actors == window.crew[:index] + window.crew[index+1:]
        assert window.index == 0 and not window.auto and not s.performing and not s.pending_trick
        assert s.hero.mode == 'rope' and not s.clip_effect and not window.grab().isNull()
        assert hasattr(window.hub, 'forecast_preview') == ('clip-forecast' in s.c.clips)
        actions = ['climb']
        if 'clip-forecast' in s.c.clips:
            assert window.hub.forecast_preview == 'rain'
            window.hub.forecast_preview = 'storm'
            actions.append('clip-forecast')
        for action in actions:
            window.index = window.actions.index(action)
            window.play()
            assert s.performing and s.lasttrick == action
            effects = set()
            for _ in range(1800):
                s.advance(1/60)
                window.sync()
                if s.clip_effect:
                    effects.add((s.clip_effect.kind, getattr(s.clip_effect, 'condition', None)))
                if not s.performing:
                    break
            if action == 'climb' and not CREW_CLIPS.isdisjoint(s.c.clips) and crew(s):
                assert ('race', None) in effects, s.c.name
            if action == 'clip-forecast' and s.c.clips[action].get('effect') == 'forecast':
                assert ('forecast', 'storm') in effects, s.c.name
            assert not s.performing and not s.pending_trick and not s.clip_effect
            assert s.hero.mode == 'rope' and not s.hero.hidden and window.crossing.guest is None
    window.auto = True
    window.index = 0
    window.zoom(1)
    print(f'Switched through {len(window.crew)} characters and returned to {window.actor.name}.')


def verify(window):
    """Exercise actual sprite clips, landing, recovery and mouse handlers without displaying an overlay."""
    from PySide6.QtCore import QEvent
    from PySide6.QtGui import QKeyEvent
    verify_switches(window)
    s = window.stage
    assert s.isVisible() and window.isVisible() and not window.grab().isNull()
    assert not s.director and s.c.body == 'sprite'
    window.zoom(2)
    assert s.hero.u == s.c.unit * 2
    for _ in range(85):
        s.advance(1/60)
    for index, key in enumerate(window.actions):
        window.play(int(index > 0))
        assert s.performing and s.lasttrick == key, key
        seen = set()
        requested = False
        for _ in range(1800):
            s.advance(1/60)
            if not requested and s.clip_effect and s.hero.mode in ('floor','show'):
                window.zoom(1)
                assert s.hero.u == s.c.unit * 2
                requested = True
            window.sync()
            if s.hero.clip_frame and s.hero.clip_frame not in seen:
                seen.add(s.hero.clip_frame)
                if s.hero.hidden:
                    # The visitor now owns the drawing. The home stage is empty by design.
                    guest = window.crossing.guest
                    assert guest is not None and guest.isVisible() and guest.effect is s.clip_effect, key
                    image = guest.grab().toImage().convertToFormat(QImage.Format_ARGB32_Premultiplied)
                else:
                    image = QImage(256, 256, QImage.Format_ARGB32_Premultiplied)
                    image.fill(Qt.transparent)
                    with QPainter(image) as p:
                        p.translate(128 - s.hero.x, 128 - s.hero.y)
                        s.paint(p)
                assert not image.isNull() and any(bytes(image.constBits())[3::4]), key
            if not s.performing:
                break
        assert not s.performing and s.hero.mode == 'rope' and not s.hero.hidden, key
        assert window.crossing.guest is None, key
        if key in s.c.clips:
            assert seen, key
        if requested:
            assert s.hero.u == s.c.unit
            window.zoom(2)
    window.zoom(1)
    window.drop()
    assert s.hero.mode == 'air'
    for _ in range(600):
        s.advance(1/60)
    assert s.hero.mode == 'rope'
    mouse = SimpleNamespace(button=lambda: Qt.LeftButton, position=lambda: QPointF(s.hero.x, s.hero.y))
    s.mousePressEvent(mouse)
    assert s.grab is s.hero
    mouse.position = lambda: QPointF(s.right/2, s.anchor()[1] + s.want + 400)
    s.mouseMoveEvent(mouse)
    s.mouseReleaseEvent(mouse)
    assert s.grab is None and s.hero.mode == 'air'
    window.keyPressEvent(QKeyEvent(QEvent.KeyPress, Qt.Key_Escape, Qt.NoModifier))
    assert not s.isVisible() and not window.isVisible()
    print(f'{s.c.name}: {len(s.c.clips)} clips, rope actions, drop, drag and Escape passed.')


def main():
    check = '--check' in sys.argv
    app = QApplication([])
    app.setApplicationName('Drift Preview')
    app.setWindowIcon(QIcon(str(HERE / 'Drift.ico')))
    args = [a for a in sys.argv[1:] if a != '--check']
    try:
        source, = [Path(args[0]).resolve()] if args else (HERE.parent / 'Artwork').glob('*.zip')
        visitors = ([Path(arg).resolve() for arg in args[1:]] if args else
                    sorted((HERE.parent / 'Artwork' / 'Guest').glob('*.zip')))
        with tempfile.TemporaryDirectory(prefix='DriftPreview-') as tmp:
            root = Path(tmp)
            os.chdir(root)
            try:
                actor = load_actor(source, visitors, root)
                player = Preview(actor, check)
                if check:
                    verify(player)
                    return 0
                return app.exec()
            finally:
                os.chdir(HERE)
    except Exception as exc:
        if check:
            raise
        QMessageBox.critical(None, 'Drift Preview', 'Extract the entire folder. Keep one main ZIP in Artwork and up to nine visitors in Artwork/Guest.\n\n' + str(exc))
        return 1


if __name__ == '__main__':
    sys.exit(main())
