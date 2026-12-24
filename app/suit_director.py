"""Iron Man's local action memory, desktop cues and in-session display routing.

The hub already observes the active app, playback, power and downloaded files.
Only transition flags and action names cross this boundary. The preview always
uses the options supplied by its own hub and never opens a second live overlay.
"""
import random
import time
from suit_idle import GESTURES
import spider, doom, scarlet, strange, superman, thor

COMPANION_EVENTS = {spider.ID:spider.EVENTS, doom.ID:doom.EVENTS, scarlet.ID:scarlet.EVENTS, strange.ID:strange.EVENTS, superman.ID:superman.EVENTS, thor.ID:thor.EVENTS}

BEHAVIOURS = ('Calm', 'Playful', 'Mischievous', 'Cinematic')
CAST_UNLOCKS = {'encounter':4, 'playtime':10, 'festival':18, 'portal':28}
DEFAULT_BEHAVIOUR = 'Playful'
# Scenes that use the whole display, and the event that calls for each. Without a reason they play only on Often.
DISPLAY = {'suit_up','battle','hud'}
# The portal fight has its own setting: how many other adventures come between two fights. The rest only fight on events.
FIGHTS = {'Sometimes':2, 'Often':1}
REASONS = {'timer_done':'battle', 'needs_you':'hud', 'meeting':'hud', 'hour':'hud', 'returned':'suit_up'}
# Between events he does his work. Slapstick is for a mischievous or cinematic personality.
WORK = {'workshop','tools','repair','service','guard','patrol','character_bit','orrery'}
TRAITS = {'energy':78, 'curiosity':45, 'confidence':40, 'friendship':0}
UNLOCKS = {'loop':4, 'orrery':10, 'fireworks':18, 'portal':28}
EVENTS = {'charging','low_power','cooling','delivery','dance_music','terminal',
          'focus_mode','wake_up','transfer','cursor'}
RARE = {'shower','invasion','blackout','portal','orrery','fireworks','festival'}
BUDDY = {'tools','heist','foam','repair','catch_ball','guard','encounter'}
QUIET = {'guard','service','repair','tools','workshop','perch_edge','character_bit','orrery','craft'}
FLIGHT = {'repulsor','landing','misfire','escape','loop','transfer','portal','meteor','shower','web_patrol','web_sling','wall_run'}
DISCOVERY = {'workshop','tools','ledge','patrol','perch_edge','assembly','cursor','craft','playtime'}
PERSONAL = {'Calm':QUIET, 'Playful':BUDDY | {'patrol','wave','swing'},
            'Mischievous':{'misfire','heist','foam','cursor','boundary','invert_suit','playtime'},
            'Cinematic':FLIGHT | RARE | {'assembly'}}
# Priority and minimum time before reacting to the same event again, in seconds.
CUES = {'low_power':(9,240), 'charging':(8,40), 'focus_mode':(7,30), 'wake_up':(6,60),
        'delivery':(5,20), 'transfer':(4,35), 'cooling':(3,240),
        'dance_music':(2,100), 'terminal':(1,150), 'cursor':(1,65), 'orrery':(2,3600),
        'needs_you':(12,45), 'timer_done':(11,20), 'meeting':(10,60), 'returned':(6,1800), 'hour':(4,3000)}


def _number(value,default):
    return max(0,min(100,value)) if type(value) is int else default


def memory(options):
    """Validate the small saved profile and recover resting energy lazily."""
    old = options.get('suitMemory')
    if not isinstance(old,dict):
        old = {}
    state = {k:_number(old.get(k),v) for k,v in TRAITS.items()}
    recent = old.get('recent')
    state['recent'] = [key for key in recent[-8:] if isinstance(key,str) and
                       key.isascii() and key.replace('_','').isalpha() and len(key)<40] if isinstance(recent,list) else []
    now = int(time.time())
    at = old.get('at')
    if type(at) is int and 0<at<=now:
        state['energy'] = min(100,state['energy']+(now-at)//90)
    return state


def character_options(options, actor):
    if actor=='iron-man':
        return options
    rows=options.get('castMemories')
    return rows[actor] if isinstance(rows,dict) and isinstance(rows.get(actor),dict) else {}


def remember(options,actor,key,value):
    if actor=='iron-man':
        options[key]=value
        return
    rows=options.get('castMemories')
    if not isinstance(rows,dict):rows={}
    # Never modify an embedded default or another actor's state in place.
    options['castMemories']={**rows,actor:{**character_options(options,actor),key:value}}


def profile(options,actor='iron-man'):
    options=character_options(options,actor)
    state = memory(options)
    style = options.get('suitBehaviour')
    state['behaviour'] = style if style in BEHAVIOURS else DEFAULT_BEHAVIOUR
    unlocks=UNLOCKS if actor=='iron-man' else CAST_UNLOCKS
    state['unlocked'] = [key for key,goal in unlocks.items() if state['friendship']>=goal]
    return state


def available(options,choices,actor='iron-man'):
    """Unlocks affect spontaneous adventures. Explicit demonstrations stay available."""
    state = profile(options,actor)
    unlocks=UNLOCKS if actor=='iron-man' else CAST_UNLOCKS
    return [key for key in choices if key not in EVENTS and
            (key not in unlocks or key in state['unlocked'])]


def preferred(hub,visible):
    """Pinned to a visible top notch for this session only. Never enable a hidden display."""
    name = getattr(hub,'suit_home',None)
    if name is None:
        return None
    if hub.o.get('character')==getattr(hub,'suit_actor','iron-man'):
        for island in visible:
            if island.name==name:
                return island
    hub.suit_home = None
    return None


class Director:
    def __init__(self,stage):
        self.stage = stage
        self.hub = stage.h
        self.o = getattr(stage.h,'o',{})
        self.actor = getattr(stage.c,'id','iron-man')
        self._poll = 0.
        self._previous = {}
        self._cooldown = {}
        self._pending = {}
        self._next = .6
        self._near_since = None
        self._peer = None
        self._commit = False
        self._arrival = None
        self._destination = None
        self._pointer = None
        self._pointer_since = 0.

    @property
    def enabled(self):
        s = self.stage
        return (not getattr(s,'suit_preview',False) and not getattr(s,'guest',False) and
                getattr(getattr(self.hub,'cast',None),'stage',None) is s and
                self.o.get('character')==self.actor and self.o.get('motion',True) and
                self.o.get('react',True) and getattr(self.hub,'pet_on',lambda:False)())

    def snapshot(self):
        return profile(self.o,self.actor)

    def _save(self):
        s = self.stage
        if not getattr(s,'suit_preview',False) and getattr(getattr(self.hub,'cast',None),'stage',None) is s:
            if hasattr(self.hub,'save'):self.hub.save()
            panel = getattr(self.hub,'pref',None)
            if panel and hasattr(panel,'refresh_suit'):
                panel.refresh_suit()

    def set_behaviour(self,name):
        if name not in BEHAVIOURS:
            raise ValueError(name)
        remember(self.o,self.actor,'suitBehaviour',name)
        self._save()

    def complete(self,key):
        # An idle gesture is no adventure. Counting them would keep him too tired to fly.
        if not isinstance(key,str) or key in GESTURES or getattr(self.stage,'guest',False):
            return
        if self._commit and key in ('transfer','portal'):
            # The destination can still disappear before the queued Qt swap.
            self._arrival = key
            return
        if key=='battle':
            self.hub.since_fight = 0
        state = memory(character_options(self.o,self.actor))
        recent = state['recent']
        novel = key not in recent
        # An uninterrupted scene grows friendship. Replaying a favourite still
        # counts, but a varied set of activities opens the next tier sooner.
        delta = {'energy': (9 if key in QUIET or key=='charging' else
                            -10 if key in FLIGHT or key in RARE else -3),
                 'curiosity': (5 if key in DISCOVERY else 2) if novel else -2,
                 'confidence': -2 if key in ('foam','misfire','blackout') else (4 if key in FLIGHT else 1),
                 'friendship': 2 if novel else 1}
        for trait,n in delta.items():
            state[trait] = _number(state[trait]+n,TRAITS[trait])
        state['recent'] = (recent+[key])[-8:]
        state['at'] = int(time.time())
        remember(self.o,self.actor,'suitMemory',state)
        self._save()

    def choose(self,choices,small=False):
        state = self.snapshot()
        style = state['behaviour']
        candidates = list(choices) if small else available(self.o,choices,self.actor)
        if not candidates:
            return 'wave'
        if not small:
            if 'battle' in candidates and self._fight_due():
                return 'battle'
            display = set(COMPANION_EVENTS[self.actor].values()) if self.actor in COMPANION_EVENTS else DISPLAY
            fresh = [k for k in candidates if k in display-{'battle'} and k not in state['recent'][-2:]]
            candidates = [k for k in candidates if k not in display] or ['wave']
            if fresh and self.o.get('displayActions')=='Often' and self._shows() and random.random()<.5:
                return random.choice(fresh)
            if self.actor=='iron-man' and style in ('Calm','Playful'):
                candidates = [k for k in candidates if k in WORK] or candidates
            if style=='Calm' or self.o.get('calm'):
                candidates = [k for k in candidates if k in QUIET or k in ('assembly','patrol')] or candidates
            rare = [k for k in candidates if k in RARE]
            chance = .22 if style=='Cinematic' else .07 if style!='Calm' else .02
            use_rare = rare and not RARE.intersection(state['recent'][-3:]) and random.random()<chance
            candidates = rare if use_rare else [k for k in candidates if k not in RARE] or candidates
        # Respect small pools too. Relax the history window one action at a time.
        recent = state['recent'][-5:]
        while recent and not any(k not in recent for k in candidates):
            recent.pop(0)
        pool = [k for k in candidates if k not in recent]
        def weight(k):
            rate = 4 if k in PERSONAL[style] else 1
            if k in QUIET and state['energy']<35:rate *= 4
            if k in FLIGHT:rate *= (.5+state['confidence']/100)*(.3+state['energy']/90)
            if k in DISCOVERY:rate *= .65+state['curiosity']/80
            if k in BUDDY:rate *= .8+state['friendship']/100
            return rate
        return random.choices(pool,weights=[weight(k) for k in pool])[0]


    def _shows(self,key=None):
        """Whether an action for the whole display is welcome. Fights have their own setting and need an opponent."""
        if (self.actor not in ('iron-man',*COMPANION_EVENTS) or self.o.get('calm') or getattr(self.stage,'guest',False) or
                self.snapshot()['behaviour']=='Calm'):
            return False
        if key=='battle':
            from suit_foes import rivals
            return self.actor=='iron-man' and self.o.get('portalFights','Sometimes')!='Off' and any(rivals(self.hub,self.actor))
        return self.o.get('displayActions')!='Off'

    def _fight_due(self):
        """Fights take turns with everything else he does. The hub counts, because a stage lasts only as long as its display."""
        gap = FIGHTS.get(self.o.get('portalFights','Sometimes'))
        if gap is None or not self._shows('battle'):
            return False
        # The first one comes after a single adventure.
        others = getattr(self.hub,'since_fight',gap-1)
        self.hub.since_fight = 0 if others>=gap else others+1
        return others>=gap

    def _scene(self,key):
        """The scene for an event, or None when there is none to play."""
        reasons = COMPANION_EVENTS.get(self.actor,REASONS)
        if key in reasons:
            return reasons[key] if self._shows(reasons[key]) and reasons[key] in self.stage.c.tricks else None
        return key if key in self.stage.c.tricks or key in getattr(self.stage,'stories',()) else None

    def _offer(self,key):
        now = self.stage.clock
        if now>=self._cooldown.get(key,0):
            self._pending[key] = now+18

    def _sample(self):
        """Compare level changes, avoiding a dispatch every time a status is polled."""
        hub,s,o = self.hub,self.stage,self.o
        battery = hub.battery if o.get('power') else None
        old = self._previous
        cpu = hub.load[0] if o.get('system') else 0.
        local = time.localtime()
        sample = {
            'midnight':local.tm_hour==0 and local.tm_min==0,
            'charging':bool(battery and battery.power_plugged),
            'low_power':bool(battery and not battery.power_plugged and battery.percent<=15),
            'cooling':cpu >= (70 if old.get('cooling') else 85),
            'dance_music':o.get('media') and bool(hub.studio.song().get('playing')),
            'terminal':o.get('notice') and hub.context=='code',
            'focus_mode':bool(hub.timer.until and hub.timer.label!='Break'),
            'delivery':getattr(hub,'suit_delivery',0),
            'asleep':hub.idle>=180,
            'away':hub.idle>=900,
            'hour':local.tm_hour,
            'until':hub.timer.until or 0,
            'asks':sum(getattr(s,'kind','')=='ask' for s in getattr(getattr(hub,'relay',None),'items',())),
            'meetings':len(getattr(getattr(getattr(hub,'handy',None),'meet',None),'told',())),
        }
        self._previous = sample
        for key,value in sample.items():
            if key in ('asleep','delivery','midnight','away','hour','until','asks','meetings'):
                continue
            if value and not old.get(key) and (key!='charging' or old):
                self._offer(key)
            elif not value:
                self._pending.pop(key,None)
        if old.get('asleep') and not sample['asleep']:
            # A long absence deserves the whole suit. A short one gets a greeting.
            self._offer('returned' if old.get('away') and self._scene('returned') else 'wake_up')
        if old:
            # A timer that was stopped early changes before its time is up.
            if old['until'] and sample['until']!=old['until'] and time.time()>=old['until']-.5:
                self._offer('timer_done')
            if sample['asks']>old['asks']:
                self._offer('needs_you')
            elif not sample['asks']:
                self._pending.pop('needs_you',None)
            if sample['meetings']>old['meetings']:
                self._offer('meeting')
            if sample['hour']!=old['hour'] and not sample['asleep']:
                self._offer('hour')
        if sample['midnight'] and old.get('midnight') is False:
            state=self.snapshot()
            if 'orrery' in state['unlocked'] and 'orrery' not in state['recent'][-3:]:
                self._offer('orrery')
        if o.get('downloads') and old and sample['delivery']!=old.get('delivery'):
            self._offer('delivery')

        # No cursor manipulation or event interception. The pointer must linger
        # in the vicinity of the suit without actually picking up the rope.
        hero = s.hero
        mx,my = s.mouse
        if (not s.grab and not s.performing and hero.mode=='rope' and
                (hero.x-mx)**2+(hero.y-24-my)**2 < 72**2):
            if self._near_since is None:self._near_since = s.clock
            elif s.clock-self._near_since>.6:self._offer('cursor')
        else:
            self._near_since = None
            self._pending.pop('cursor',None)

        # Match actual Qt screens, not model names (two monitors can share one).
        other = self._screens()
        if other:
            from PySide6.QtGui import QCursor
            current = hub.app.screenAt(QCursor.pos())
            dest = next((i.name for i in other if i.scr==current),None)
            if dest!=self._pointer:
                self._pointer,self._pointer_since = dest,s.clock
            if dest is not None and s.clock-self._pointer_since>=1.25:
                self._destination = dest
                self._offer('transfer')
                return
        self._destination = None
        self._pending.pop('transfer',None)

    def step(self,dt):
        s = self.stage
        if self._commit or s.clock < self._poll:
            return
        self._poll = s.clock+.25
        if self._peer is not None and (not self._peer.isVisible() or self._peer.i not in self._screens()):
            # The screen was unplugged, hidden, or started hosting a cast scene.
            # The source generator observes the cancellation and restores its rope.
            self.close()
        if not self.enabled or not s.isVisible():
            self._pending.clear()
            self._previous.clear()
            return
        self._sample()
        if self.hub.quiet or self.o.get('chill')=='Always' or self.hub.idle>=180:
            self._pending.clear()
            return
        if self.hub.calm():
            # Focus only changes the visor while holding the rope.
            self._pending = {k:v for k,v in self._pending.items() if k=='focus_mode'}
        if s.clock < self._next or s.pending_trick or s.performing or s.grab or self._peer is not None:
            return
        self._pending = {k:v for k,v in self._pending.items() if v>s.clock and self._scene(k)}
        if not self._pending:
            return
        key = max(self._pending,key=lambda k:CUES[k][0])
        if s.perform(self._scene(key)):
            self._pending.pop(key)
            self._cooldown[key] = s.clock+CUES[key][1]
            self._next = s.clock+(14 if self.snapshot()['behaviour']=='Calm' else 7)

    def _screens(self):
        s = self.stage
        if (getattr(s,'suit_preview',False) or
                getattr(getattr(self.hub,'cast',None),'stage',None) is not s):
            return []
        scene = getattr(getattr(self.hub.cast,'scenes',None),'window',None)
        busy = getattr(scene,'i',None)
        return [i for i in getattr(self.hub,'windows',{}).values()
                if i is not s.i and i is not busy and i.isVisible() and i.placement()[0]=='Top']

    def destination(self):
        other = self._screens()
        for island in other:
            if island.name == self._destination:
                return island
        return other[0] if other else None

    def handoff(self,target,key,source_body):
        """Show a temporary actor in destination-local logical coordinates."""
        if target is None or target not in self._screens() or self._peer is not None:
            return None
        from PySide6.QtCore import Qt
        from cast import Stage
        peer = Stage(self.hub,target,self.stage.c)
        self._peer = peer
        peer.setAttribute(Qt.WA_TransparentForMouseEvents,True)
        peer.rope = None
        peer.hero.hidden = True
        peer.hero.face = source_body.face
        peer.hero.mode = 'fly'
        peer.show()
        peer.timer.stop()
        return peer

    def finish_handoff(self,peer):
        """Promote after the outgoing generator unwinds. No second idle actor."""
        if peer is None or peer is not self._peer:
            return False
        if peer.i not in self._screens():
            self.close()
            return False
        from PySide6.QtCore import QTimer
        self._commit = True
        # The travel generator has restored its source rope for single-screen
        # playback. Keep it out of the final frame until Qt swaps the windows.
        self.stage.hero.hidden = True
        self.stage.rope = None
        QTimer.singleShot(0,self._promote)
        return True

    def _promote(self):
        peer = self._peer
        if peer is None or not self._commit:
            return
        s = self.stage
        if (not peer.isVisible() or peer.i not in self._screens() or self.hub.cast.look is not s.c or
                self.o.get('character')!=self.actor):
            self.close()
            return
        from PySide6.QtCore import Qt
        self._commit = False
        arrival,self._arrival = self._arrival,None
        self._peer = None
        self.hub.suit_home = peer.i.name
        self.hub.suit_actor = self.actor
        self.hub.cast.stage = peer
        peer.clear()
        b = peer.hero
        b.hidden = False
        b.turn.snap(180 if peer.top else 0)
        b.vx = b.vy = 0.
        b.scale.snap(1)
        peer.idle()
        peer.gx,peer.gy = peer.anchor()
        peer.gy += peer.want
        peer.len.snap(peer.want)
        peer.join()
        peer.hang()
        peer.lasttrick = s.lasttrick
        peer.pending_trick = s.pending_trick
        peer.begin(peer.life())
        peer.next = peer.clock+22
        # The travel stage shares the source clock. A song or high CPU load
        # already in progress should not look like a second event on arrival.
        incoming = peer.director
        incoming._next = max(self._next,peer.clock+12)
        incoming._previous = self._previous.copy()
        incoming._pending = {k:v for k,v in self._pending.items() if k not in ('transfer','cursor')}
        incoming._cooldown = self._cooldown.copy()
        incoming._cooldown['transfer'] = peer.clock+35
        peer.setAttribute(Qt.WA_TransparentForMouseEvents,False)
        peer.last = time.perf_counter()
        peer.redraw()
        peer.timer.start(peer.pace)
        s.hide()
        s.deleteLater()
        if arrival is not None:
            incoming.complete(arrival)

    def close(self):
        peer,self._peer = self._peer,None
        self._arrival = None
        if self._commit:
            s = self.stage
            s.hero.hidden = False
            s.join()
            s.hang()
            s.redraw()
        self._commit = False
        if peer is not None:
            peer.timer.stop()
            peer.hide()
            peer.deleteLater()
