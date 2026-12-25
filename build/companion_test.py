"""Exercise Companion settings through the real Qt controls."""
import re
import sys
from types import SimpleNamespace

sys.path[:0] = ['app', 'build']
from PySide6.QtCore import Qt
from PySide6.QtTest import QTest
from controls import Choice, Press, Segments, Switch
from PySide6.QtWidgets import QWidget
from film import Film, finish


film = Film(character='wisp', season='Off', updates='Off', themeSync=False, claude=False)
hub = film.h
hub.o['chill'] = 'Never'
hub.quiet = False
hub.settings('Companion')
panel = hub.pref
panel.resize(868, 736)
page = panel.stack.currentWidget()
stage = hub.cast.stage
stage.timer.stop()


def click(name):
    button = next(control for control in page.findChildren(Press) if control.text == name)
    assert button.isEnabled(), name
    page.ensureWidgetVisible(button)
    QTest.mouseClick(button, Qt.LeftButton)
    return getattr(button, 'row', None) and button.row.note


def advance_until(condition, limit=2400):
    for _ in range(limit):
        stage.advance(1/60)
        if condition():
            return
    raise AssertionError((stage.c.id, stage.lasttrick, stage.pending_trick, stage.hero.mode))


def row(name):
    return next(card_row for card_row in page.widget().findChildren(QWidget) if getattr(card_row, 'title', None) and card_row.title.text() == name)


def tricks():
    """Every entry of the All tricks menu, also in its smaller menus: title and action."""
    found = {}
    def walk(menu):
        for action in menu.actions():
            if action.menu():
                walk(action.menu())
            elif action.isEnabled() and action.text():
                found[action.text()] = action
    keep = panel.trick_menu()
    walk(keep)
    tricks.keep = keep
    return found


def play(name):
    tricks()[name].trigger()
    return row('See what it can do').note


def switch(name):
    return next(w for w in row(name).findChildren(Switch))


def flip(name):
    page.ensureWidgetVisible(switch(name))
    QTest.mouseClick(switch(name), Qt.LeftButton)
    QTest.qWait(20)


# One screen, nine things. Every switch is in its place from the start and does not slide there.
for control in page.widget().findChildren(Switch):
    assert control.springs[0].v == float(control.on), control.row.title.text()
assert switch('Show companion').isChecked() and switch('Speech bubbles').isChecked()
visible = lambda: [w.title.text() for w in page.widget().findChildren(QWidget) if getattr(w, 'title', None) and w.isVisible()]
assert visible() == ['Wisp the Shy Ghost', 'Show companion', 'See what it can do', 'Does tricks by itself', 'Reacts to what I do',
                     'Visitors', 'Speech bubbles', 'Outfit', 'More options'], visible()
QTest.qWait(50)
assert page.verticalScrollBar().maximum() == 0, ('all of it fits without scrolling', page.verticalScrollBar().maximum(), panel.size())
assert re.fullmatch(r'Level 1\. 1 day together\. Pick from \d+ characters\.', row('Wisp the Shy Ghost').note.text()), row('Wisp the Shy Ghost').note.text()
click('Change')
assert panel.at == 'Characters' and panel.nav.pages[panel.nav.at][0] == 'Companion'
panel.sheets['Characters'].back.clicked.emit()
assert panel.at == 'Companion'
QTest.qWait(300)

# Tricks: all of them in one menu, each played with one click.
names = tricks()
assert {'Haunt the pointer', 'Play catch', 'Wave'} <= set(names) and 'Haunt' not in names, list(names)
assert play('Haunt the pointer').text() == 'Playing: Haunt the pointer.'
assert stage.performing and stage.lasttrick == 'haunt'
assert 'Up next' in click('Surprise me').text()
surprise = stage.pending_trick
assert surprise and surprise != 'haunt'
advance_until(lambda: stage.performing and stage.lasttrick == surprise)
advance_until(lambda: not stage.performing)
partner = hub.packs.cast[stage.c.partner].name
play('Invite ' + partner)
advance_until(lambda: len(stage.visitors) == 1)
assert stage.visitors[0][0].c.id == stage.c.partner
advance_until(lambda: not stage.performing)
play('Gather the cast')
advance_until(lambda: len(stage.visitors) == 5)
advance_until(lambda: not stage.performing)

# A visit that is asked for during another one waits for it.
assert play('Gather the cast').text() == 'Playing: The whole cast.'
advance_until(lambda: len(stage.visitors) == 5)
assert 'Up next' in play('Invite ' + partner).text()
assert stage.pending_trick == 'cast_visit' and len(stage.visitors) == 5
advance_until(lambda: len(stage.visitors) == 1)
advance_until(lambda: not stage.performing)

# Another character: its name, its tricks.
hub.packs.use('batman')
assert 'Batman' in visible() and 'Wisp the Shy Ghost' not in visible(), visible()
stage = hub.cast.stage
stage.timer.stop()
from cast_routines import CAST_BITS
play(CAST_BITS['batman'][2])
advance_until(lambda: stage.speech is not None)
advance_until(lambda: not stage.performing)
play('Invite ' + hub.packs.cast[stage.c.partner].name)
advance_until(lambda: len(stage.visitors) == 1)
advance_until(lambda: not stage.performing)

# Off hides it everywhere, and on brings the same one back.
o = hub.o
flip('Show companion')
assert (o['character'], o['pet'], hub.cast.stage) == ('None', False, None)
assert row('See what it can do').note.text() == 'Show the companion first.'
assert 'Batman' in visible() and not any(b.isEnabled() for b in panel.findChildren(Press) if b.text in ('All tricks', 'Surprise me'))
flip('Show companion')
assert (o['character'], o['pet']) == ('batman', True) and hub.cast.stage
flip('Show companion')
hub.packs.use('wisp')
assert o['pet'] and o['companionWas'] == [], 'picking somebody ends the hiding, and the face is back too'
hub.packs.use('batman')
o['companionWas'] = []; o['lastCharacter'] = 'gone-forever'; o['character'] = 'None'; o['pet'] = False
panel.refresh_companion()
flip('Show companion')
assert o['character'] in hub.packs.cast and o['pet'], 'somebody comes, also when the old one was removed'
hub.packs.use('batman')
# Hidden is hidden, also for a guest of the season who comes by itself.
season = next(a for a in hub.packs.all.values() if a.guest in hub.packs.cast)
hub.change('season', season.id); hub.packs.refresh(True)
assert hub.packs.now is season and season.guests
flip('Show companion')
hub.cast.visit = 0; hub.cast.sync()
assert hub.cast.guest is None and hub.cast.stage is None
flip('Show companion')
hub.cast.visit = 0; hub.cast.sync()
assert hub.cast.guest and hub.cast.guest.c.id == season.guest
hub.cast.drop(); hub.change('season', 'Off'); hub.packs.refresh(True)
o['pet'] = False
flip('Show companion'); flip('Show companion')
assert (o['character'], o['pet']) == ('batman', False), 'a face that was off stays off'
flip('Show companion')
hub.packs.use('wisp')
assert o['character'] == 'wisp' and switch('Show companion').isChecked(), 'picking a character shows it'
o['pet'] = True
stage = hub.cast.stage
stage.timer.stop()

# How often.
bar = next(w for w in row('Does tricks by itself').findChildren(Segments))
assert [t for _, t in bar.choices] == ['Never', 'Rarely', 'Sometimes', 'Often'] and bar.at == 2
notes = []
for j, value in enumerate(('Never', 'Calm', 'Normal', 'Lively')):
    bar.select(j)
    assert o['adventure'] == value, (j, o['adventure'])
    notes.append(row('Does tricks by itself').note.text())
assert len(set(notes)) == 4, notes
bar.select(0)
hub.packs.use('wisp')
stage = hub.cast.stage
stage.timer.stop()
stage.next = 0
for _ in range(60*60*3):
    stage.advance(1/60)
    assert not stage.performing, ('never means never', stage.lasttrick)
    if _ > 60*40: break
assert play('Haunt the pointer') and stage.pending_trick or stage.performing, 'but it still plays when asked'
advance_until(lambda: not stage.performing and not stage.pending_trick)
bar.select(2)

# Visitors: one switch for the two kinds, and it remembers which.
assert (o['guests'], o['castVisits']) == (True, False) and switch('Visitors').isChecked()
flip('Visitors'); flip('Visitors')
assert (o['guests'], o['castVisits']) == (True, False)
o['castVisits'] = True
flip('Visitors')
assert (o['guests'], o['castVisits']) == (False, False)
flip('Visitors')
assert (o['guests'], o['castVisits']) == (True, True)
# Drift 1.6.2 remembered how often short scenes came as well. Those are gone, and the switch still does something.
for was, now in (([True, False, 'Every hour'], (True, False)), ([False, True, 'Manual only'], (False, True)), ([False, False, 'Every hour'], (True, True))):
    o.update(guests=False, castVisits=False, visitorsWas=was); panel.refresh_companion()
    flip('Visitors')
    assert (o['guests'], o['castVisits'], o['visitorsWas']) == (*now, []) and switch('Visitors').isChecked(), was
o['guests'] = True; o['castVisits'] = False; panel.refresh_companion()
flip('Speech bubbles'); assert not o['sceneDialogue']; flip('Speech bubbles')
flip('Reacts to what I do'); assert not o['react']; flip('Reacts to what I do')

# More options: closed at first, everything from the old page is in there.
click('Show')
QTest.qWait(120)
more = visible()[9:]
assert more[0] == 'Wisp the Shy Ghost personality' and more[1].startswith('Friendship ') and more[2:] == ['Hat', 'Dressed for', 'Face in the notch', 'Visitors of the season',
    'Friends from the same collection', 'Games that fill the display', 'Keep calm', 'Gentle tricks only', 'Notice the app in front'], more
assert not [name for name in more if re.search(r'\bpet\b|walk|colour', name, re.I)], 'there is no second creature to look after'
assert not any('scene' in name.lower() for name in more), 'nothing is offered that cannot play'
for name, key, on in (('Notice the app in front', 'notice', True), ('Gentle tricks only', 'calm', True),
                      ('Visitors of the season', 'guests', False), ('Friends from the same collection', 'castVisits', True), ('Face in the notch', 'pet', False)):
    before = o[key]
    flip(name)
    assert o[key] is not before, (name, key)
    flip(name)
    assert o[key] is before, (name, key)
flip('Visitors of the season')
assert not switch('Visitors').isChecked(), 'the switch above follows'
flip('Visitors of the season')
assert switch('Visitors').isChecked()
o['xp'] = 40; panel.refresh_companion()
assert row('Wisp the Shy Ghost').note.text().startswith('Level 5. '), row('Wisp the Shy Ghost').note.text()
assert [a for a, _ in next(w for w in row('Hat').findChildren(Choice)).choices] == ['None', 'Crown', 'Beanie'], 'a level brings a hat, also while the page is open, and only hats that fit are offered'
for name, key in (('Hat', 'hat'), ('Dressed for', 'scene')):
    control = next(w for w in row(name).findChildren(Choice))
    before = o[key]
    other_ = next(j for j, (value, _) in enumerate(control.choices) if value != before) if len(control.choices) > 1 else None
    if other_ is not None:
        control.setCurrentIndex(other_); control.picked.emit(control.choices[other_][0])
        assert o[key] == control.choices[other_][0], (name, key, o[key])
        hub.change(key, before)
for name, key in (('Keep calm', 'chill'),):
    control = next(w for w in row(name).findChildren(Segments))
    before = o[key]; control.select((control.at + 1) % len(control.choices)); assert o[key] != before, name; hub.change(key, before)
# A small pet from an older Drift that was hidden: showing brings a character.
o['companionWas'] = ['None', True]; o['lastCharacter'] = 'wisp'; hub.change('pet', False); hub.change('character', 'None'); o['companionWas'] = ['None', True]
panel.refresh_companion()
assert 'Wisp the Shy Ghost' in visible()[0] and not switch('Show companion').isChecked(), visible()[:2]
buttons = {b.text: b for b in panel.findChildren(Press) if b.text in ('All tricks', 'Surprise me')}
assert len(buttons) == 2 and not any(b.isEnabled() for b in buttons.values()) and not tricks()
flip('Show companion')
assert (o['character'], o['pet'], o['companionWas']) == ('wisp', True, [])
# Hidden, then only the face on: that ends the hiding, with the character that was there.
flip('Show companion'); flip('Face in the notch')
assert (o['character'], o['pet'], o['companionWas']) == ('wisp', True, []), (o['character'], o['pet'], o['companionWas'])
# Brought back from the notch while this page is open: the page follows.
flip('Show companion'); hub.bring_back()
assert o['character'] == 'wisp' and switch('Show companion').isChecked() and switch('Face in the notch').isChecked()
stage = hub.cast.stage
stage.timer.stop()
click('Hide')
assert len(visible()) == 9, visible()
# Hiding ends a visit that plays, and a download that is still on its way does not bring anybody back.
play('Invite ' + partner)
advance_until(lambda: len(stage.visitors) == 1)
hub.packs.wanted = ('luffy', 'real')
flip('Show companion')
assert hub.cast.stage is None and hub.packs.wanted is None
flip('Show companion')
stage = hub.cast.stage
stage.timer.stop()
# What it says is true at every moment.
assert row('See what it can do').note.text() == 'Under your notch, at the top of the screen.'
place = hub.cast.place
hub.cast.place = lambda: None
hub.cast.sync(); panel.refresh_companion()
assert row('See what it can do').note.text() == 'Tricks need a notch at the top of a display.'
hub.cast.place = place
hub.cast.sync(); panel.refresh_companion()
stage = hub.cast.stage
stage.timer.stop()
o['guests'], o['castVisits'] = True, False
panel.refresh_companion()
assert 'season' in row('Visitors').note.text(), row('Visitors').note.text()
o['castVisits'] = True
panel.refresh_companion()
assert row('Visitors').note.text() == 'Friends drop by between tricks.'
o['castVisits'] = False; o['visitorsWas'] = []; o['guests'] = False
panel.refresh_companion()
flip('Visitors')
assert o['guests'] and o['castVisits'], 'on with nothing remembered: somebody really comes'
o['castVisits'] = False
panel.refresh_companion()
# A new pace counts at once, not after the old wait.
bar.select(1)
stage.next = stage.clock + 470
bar.select(3)
assert stage.next - stage.clock <= 28, stage.next - stage.clock
bar.select(2)
# Reactions off: not even to music. Never: not even on the full hour.
hub.packs.use('echo')
stage = hub.cast.stage
stage.timer.stop()
for _ in range(60*9):
    stage.advance(1/60)
o['react'] = False
stage.cue('sound')
assert not stage.performing, 'reactions are off'
o['react'] = True
stage.cue('sound')
assert stage.performing and stage.lasttrick == 'moth'
hub.packs.use('wisp')
stage = hub.cast.stage
stage.timer.stop()
# Gentle: a character without a personality of its own keeps to its small moves.
o['calm'] = True; o['adventure'] = 'Lively'
keep, stage.director = stage.director, None
stage.next = 0
for _ in range(60*60*2):
    stage.advance(1/60)
    assert not stage.performing, ('gentle', stage.lasttrick)
stage.director = keep
o['calm'] = False; o['adventure'] = 'Normal'
stage.next = stage.clock + 600
panel.refresh_companion()
hub.change('motion', False)
assert 'Turn on Animations' in click('Surprise me').text()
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

print('The one-screen Companion page, its menu, queued adventures and display fallback passed.')
film.close()
finish()
