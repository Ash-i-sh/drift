"""Activities keep going for as long as they last: singing to a song, coding, a call. Nothing stops after a short bout."""
import sys;sys.path[:0]=['app','build']
from film import Film, finish, Clock
import acts,cast,time,random
random.seed(4)
bad=[]
def check(text,ok,more=''):print('ok  ' if ok else 'FAIL',text,'' if ok else more);bad.append(text) if not ok else None

film=Film(character='moko',season='Off',updates='Off',themeSync=False,claude=False,react=True,motion=True,pet=True)
h=film.h;i=film.i
stage=h.cast.stage;stage.timer.stop()

# The singing face holds through the song, with only short glances up.
shut=sum(acts.closed(('music',),j/10) for j in range(900))/900
check('the singing face holds through a song',shut>=.8,f'eyes shut {shut:.0%} of the time')

# The notch keeps acting an activity out for as long as it lasts.
for kind in ('music','code','calls'):
    h.expression=lambda view='',k=kind:k
    start=time.time();gaps=[n/2 for n in range(120) if not h.acting(start+n/2)]
    check(f'the notch keeps acting out {kind} for a minute',not gaps,f'still at {gaps[:6]} s')

# The hanging character keeps singing too, and keeps its full frame rate while it does.
h.expression=lambda view='':'music'
for _ in range(600):
    Clock.at+=1/60;stage.advance(1/60)
    if stage.hero.mode=='rope' and not stage.performing:break
check('the character hangs on its rope',stage.hero.mode=='rope',stage.hero.mode)
stage.next=float('inf');t0=stage.hero.now;slow=[]
for n in range(60*24):
    Clock.at+=1/60;stage.last=time.perf_counter()-1/60;stage.frame()
    if n%30==0 and stage.timer.interval()>=66:slow.append(round(n/60,1))
moved=stage.hero.now-t0
check('it sings for the whole 24 seconds',abs(moved-24)<.5 and stage.hero.kinds==('music',),f'its activity clock moved {moved:.1f} s, kinds {stage.hero.kinds}')
check('it keeps its frame rate while singing',not slow,f'slowed down at {slow[:6]} s')

# The face in the notch follows the same clock.
seen=[];real=cast.portrait
cast.portrait=lambda *a,**k:seen.append(a[8] if len(a)>8 else k.get('t'))
h.expression=lambda view='':'code'
i.view='Idle';i.grab()
cast.portrait=real
check('the notch face is drawn',bool(seen),i.view)
check('the notch face keeps acting',bool(seen) and abs(seen[-1]-time.time())<1,f'its clock is {seen[-1] if seen else None}, now is {time.time()}')
film.close()
print('Activities keep going for as long as they last.' if not bad else f'{len(bad)} failed')
finish(1 if bad else 0)
