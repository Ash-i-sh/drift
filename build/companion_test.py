"""Exercise Companion settings through the real Qt controls."""
import sys
from types import SimpleNamespace

sys.path[:0] = ['app', 'build']
from PySide6.QtCore import Qt
from PySide6.QtTest import QTest
from controls import Choice, Press
from film import Film, finish


film = Film(character='wisp', season='Off', updates='Off', themeSync=False, claude=False)
hub = film.h
hub.o.update(chill='Never', sceneFrequency='Manual only')
hub.quiet = False
hub.settings('Companion')
panel = hub.pref
page = panel.stack.currentWidget()
stage = hub.cast.stage
stage.timer.stop()


def picker(name):
    return next(control for control in panel.findChildren(Choice) if control.accessibleName() == name)


def select(control, value):
    control.setCurrentIndex(next(i for i, (key, _) in enumerate(control.choices) if key == value))


def click(name):
    button = next(control for control in panel.findChildren(Press) if control.text == name)
    assert button.isEnabled(), name
    page.ensureWidgetVisible(button)
    QTest.mouseClick(button, Qt.LeftButton)
    return button.row.note


def advance_until(condition, limit=2400):
    for _ in range(limit):
        stage.advance(1/60)
        if condition():
            return
    raise AssertionError((stage.c.id, stage.lasttrick, stage.pending_trick, stage.hero.mode))


characters = picker('Character')
collections = picker('Collection')
assert {key for key, _ in characters.choices} - {'', 'None'} == set(hub.packs.cast)
for group, key in (
    ('Breaking Bad', 'walter-white'), ('Friends', 'monica-geller'),
    ('The Office', 'dwight-schrute'), ('Star Wars', 'darth-vader'),
    ('Superheroes', 'spider-man'), ('Back to the Future', 'doc-brown'),
):
    select(collections, group)
    assert key in {value for value, _ in characters.choices}
    assert hub.o['character'] == 'wisp'
select(collections, 'All characters')
assert characters.currentText() == 'Wisp the Shy Ghost'

click('Play routine')
assert stage.performing and stage.lasttrick == 'haunt'
assert 'Up next' in click('Surprise me').text()
surprise = stage.pending_trick
assert surprise and surprise != 'haunt'
advance_until(lambda: stage.performing and stage.lasttrick == surprise)
advance_until(lambda: not stage.performing)

click('Play moment')
assert stage.lasttrick == 'catch'
advance_until(lambda: not stage.performing)
click('Invite')
advance_until(lambda: len(stage.visitors) == 1)
assert stage.visitors[0][0].c.id == stage.c.partner
advance_until(lambda: not stage.performing)
click('Gather the cast')
advance_until(lambda: len(stage.visitors) == 5)
advance_until(lambda: not stage.performing)

play_note = click('Play scene')
assert hub.cast.scenes.window and not stage.isVisible(), play_note.text()
assert 'Up next' in click('Invite').text()
assert stage.pending_trick == 'cast_visit'
click('Stop')
stage.timer.stop()
advance_until(lambda: len(stage.visitors) == 1)
advance_until(lambda: not stage.performing)

select(characters, 'dwight-schrute')
stage = hub.cast.stage
stage.timer.stop()
click('Play moment')
advance_until(lambda: stage.speech is not None)
advance_until(lambda: not stage.performing)
click('Invite')
advance_until(lambda: len(stage.visitors) == 1)
assert stage.visitors[0][0].c.id == stage.c.partner
advance_until(lambda: not stage.performing)

select(characters, 'None')
assert hub.cast.stage is None
assert all(not control.isEnabled() for control in panel.findChildren(Press)
           if control.text in {'Play routine', 'Play moment', 'Invite', 'Gather the cast', 'Surprise me'})
select(characters, 'wisp')
hub.change('motion', False)
assert 'Turn on Animate' in click('Surprise me').text()
hub.change('motion', True)

primary = hub.app.primaryScreen()
main = SimpleNamespace(scr=primary, isVisible=lambda: False, placement=lambda: ('Top',))
other = SimpleNamespace(scr=object(), isVisible=lambda: True, placement=lambda: ('Top',))
windows = hub.windows
try:
    hub.windows = {'main': main, 'other': other}
    assert hub.cast.place() is other
    main.isVisible = lambda: True
    assert hub.cast.place() is main
    main.placement = lambda: ('Left',)
    assert hub.cast.place() is other
finally:
    hub.windows = windows

print('All character filters, Companion buttons, queued adventures and display fallback passed.')
film.close()
finish()
