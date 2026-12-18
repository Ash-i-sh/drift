"""Companion reactions sampled from Cast.sync without new polling timers."""
from time import localtime


class _ReactionQueue:
    def __init__(self, stage):
        self.stage = stage
        self.previous = {}
        self.pending = {}
        self.cooldown = {}

    def sync(self, playing):
        # Only remember state changes. Never record a song title or a file path.
        s = self.stage
        h = s.h
        o = h.o
        sample = self.sample(h, playing)
        before, self.previous = self.previous, sample
        if (not s.isVisible() or not o.get('motion') or not o.get('react') or
                not h.pet_on() or h.quiet or h.idle >= 180 or o.get('chill') == 'Always'):
            self.pending.clear()
            return
        now = s.clock
        calm = h.calm()
        # Focus itself enables Automatic chill. Only allow its own quiet
        # reaction through, and never while a fullscreen app is active.
        focus = o.get('chill') == 'Automatic' and not getattr(h, 'full', False)
        # A short backlog lets an action finish, but never displaces a manual request.
        for effect, setting in self.sources:
            key = 'clip-'+effect
            if (not sample[effect] or (setting and not o.get(setting))
                    or (calm and not (focus and effect in ('serenade','stillwater')))
                    or s.c.clips.get(key, {}).get('effect') != effect):
                self.pending.pop(key, None)
            elif before and sample[effect] != before[effect] and now >= self.cooldown.get(key, 0):
                self.pending[key] = now+16
            elif now >= self.pending.get(key, 0):
                self.pending.pop(key, None)
        if self.pending and not (s.grab or s.performing or s.pending_trick):
            key = next(iter(self.pending))
            if s.perform(key):
                self.pending.pop(key)
                self.cooldown[key] = now+35


class CyborgCues(_ReactionQueue):
    sources = (('colacell','power'), ('delivery','downloads'), ('speakers','media'))

    def sample(self, h, playing):
        battery = getattr(h, 'battery', None)
        return {
            'colacell': bool(battery and not battery.power_plugged and battery.percent <= 15),
            'delivery': getattr(h, 'suit_delivery', 0),
            'speakers': playing,
        }


class BrookCues(_ReactionQueue):
    sources = (('scatterbones','power'), ('rebuild','power'), ('serenade',None),
               ('midnightshow',None), ('soulking','media'))

    def sample(self, h, playing):
        battery = getattr(h, 'battery', None)
        timer = getattr(h, 'timer', None)
        now = localtime()
        return {
            'scatterbones': bool(battery and not battery.power_plugged and battery.percent <= 15),
            'rebuild': bool(battery and battery.power_plugged),
            'serenade': bool(timer and timer.until and timer.label != 'Break'),
            'midnightshow': now.tm_hour == now.tm_min == 0,
            'soulking': playing,
        }


class JinbeCues(_ReactionQueue):
    """Use the island poll to detect a sustained move to another enabled display."""
    sources = (('stillwater',None), ('hightide','power'), ('deepdive',None))

    def __init__(self, stage):
        super().__init__(stage)
        self.screen = self.dive_target = None
        self.since = None

    def sample(self, h, playing):
        battery = getattr(h, 'battery', None)
        timer = getattr(h, 'timer', None)
        return {
            'stillwater': bool(timer and timer.until and timer.label != 'Break'),
            'hightide': bool(battery and battery.power_plugged),
            'deepdive': self._destination(h)
        }

    def _destination(self, h):
        from PySide6.QtGui import QCursor
        s = self.stage
        app = getattr(h, 'app', None)
        if not s.crossing or not app or len(h.windows)<2:
            self.screen = self.since = self.dive_target = None
            return None
        current = app.screenAt(QCursor.pos())
        # Match QScreen identity, even if both displays have identical names.
        if current != self.screen:
            self.since = s.clock if self.screen is not None else None
            self.screen = current
        if s.performing and s.lasttrick == 'clip-deepdive':
            return self.dive_target
        target = None
        if current and current!=s.i.scr and self.since is not None and s.clock-self.since>=1.25:
            if (current.geometry().topLeft()!=s.i.scr.geometry().topLeft() and
                    any(i.scr==current and i.isVisible() for i in h.windows.values())):
                target = current
        self.dive_target = target
        return target
