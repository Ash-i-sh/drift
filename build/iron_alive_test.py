"""Iron Man between his great moves: he balances, looks, bends and catches up, and has small things of his own.

Everything he could do before must still be there: the list below only ever gets longer."""
import os, random, sys
sys.path[:0] = ['app','build']
os.environ['QT_QPA_PLATFORM'] = 'offscreen'
from math import hypot
from PySide6.QtGui import QColor, QImage, QPainter
from PySide6.QtWidgets import QApplication
from armour_preview import Preview
import screen_play
from companion_page import tricks

app = QApplication([])
window = Preview()
window.timer.stop()
canvas = window.canvas
fails = []


def check(what, good, more=''):
    print('ok  ' if good else 'FAIL',what,'' if good else more,flush=True)
    if not good:
        fails.append(what)


def stage(seconds=1.2):
    random.seed(5)
    canvas.use(True)
    s = canvas.stage
    s.anchor = lambda:(480.,33.)
    s.right,s.floor = 1200,690
    s.gx,s.gy = 480.,33.+s.want
    s.hero.face = 1
    s.join()
    s.hang()
    s.next = 1e9
    look(s,480,300)
    for _ in range(round(seconds*60)):
        s.advance(1/60)
    return s


def look(s, x, y):
    """Put the pointer somewhere, without touching the real one."""
    s.checked,s.mouse,s.mousestill = 1e9,(float(x),float(y)),0.


def joints(rig):
    q = rig.pose()
    out = [q.lean,q.head]
    for side in (-1,1):
        _,upper,_,lower,*_ = q.arms[side]
        _,thigh,_,shin,_,_ = q.legs[side]
        out += [upper,lower,thigh,shin]
    return out


def turn(a, b):
    return max(abs((u-v+180)%360-180) for u,v in zip(a,b))


def strength(s):
    from suit_director import character_options, memory
    return repr(memory(character_options(s.director.o,s.director.actor))) if s.director else ''


# Nothing Ashish gave him may go missing.
KEPT = {'wave','climb','swing','repulsor','character_bit','patrol','meteor','suit_up','battle','hud','assembly','landing',
    'workshop','misfire','service','escape','loop','tools','heist','foam','repair','catch_ball','guard','charging','low_power',
    'cooling','delivery','dance_music','terminal','focus_mode','wake_up','transfer','ledge','perch_edge','invert_suit','boundary',
    'cursor','shower','invasion','blackout','portal','orrery','fireworks','time_check','load_check','song_check'}
s = stage()
listed = dict(tricks(s.c))
from suit_show import SCENES
from suit_idle import GESTURES
have = {*listed,*SCENES,*GESTURES,*s.c.tricks,*(k[3:] for k in dir(s) if k.startswith('do_'))}
check('every move he had is still there',KEPT <= have,sorted(KEPT-have))
check('the games are still there',{'fetch','bubbles','stars','planes','ribbon'} <= set(screen_play.PLAY) or len(screen_play.PLAY)>=5,list(screen_play.PLAY))

# At rest he is never still, but never restless.
b,rig = s.hero,s.hero.armour
still,far,last = 0,0.,None
places = []
for n in range(60*8):
    s.advance(1/60)
    now = (b.x,b.y,*joints(rig))
    if last:
        still = still+1 if max(abs(u-v) for u,v in zip(now,last)) < .004 else 0
        far = max(far,turn(now[2:],last[2:]))
    places.append((b.x,b.y))
    last = now
check('hovering he never freezes',still < 4,still)
check('and nothing twitches',far < 6,far)
wide = max(x for x,_ in places)-min(x for x,_ in places)
check('he corrects his place a little to the side',2 < wide < 34,wide)

# The body leans first, and only then he moves. The boot on the other side pushes.
if hasattr(rig,'life'):
    life = rig.life
    s = stage(2)
    b,rig = s.hero,s.hero.armour
    life = rig.life
    life.goal,life.turn_at,life.vx,life.vy = (26.,0.),1e9,0.,0.
    start,leaned = life.x,None
    boots = 0.
    for n in range(90):
        s.advance(1/60)
        boots = max(boots,life.jet(-1)-life.jet(1))
        if leaned is None and abs(life.x-start) > 1.5:
            leaned = life.lean.at
    check('he leans before he moves',leaned is not None and leaned > 3,leaned)
    check('and the boot behind pushes harder',boots > .15,boots)

    # His head goes after the pointer, calmly.
    s = stage()
    b,rig = s.hero,s.hero.armour
    seen = []
    for x in (1100,40):
        look(s,x,400)
        steps = []
        for _ in range(100):
            look(s,x,400)
            s.advance(1/60)
            steps.append(rig.pose().visor)
        seen.append(steps)
    jump = max(abs(u-v) for steps in seen for u,v in zip(steps,steps[1:]))
    check('he looks where the pointer is',seen[0][-1] > .3 and seen[1][-1] < -.3,(seen[0][-1],seen[1][-1]))
    check('without a jerk of the head',jump < .06,jump)

    # The waist is soft: the chest leans, the hips stay over the legs.
    s = stage()
    b,rig = s.hero,s.hero.armour
    s.grab = None
    s.gvx = 900
    b.lag.v = 3.6
    rig.stamp = None
    q = rig.pose()
    check('the chest leans further than the hips',abs(q.lean) > 1 and abs(q.hips) < .5*abs(q.lean),(q.lean,q.hips))

    # And it is one piece: painted in one colour, no light comes through between its rows, at any size.
    from suit_life import bent
    plain = QImage(100,120,QImage.Format_ARGB32_Premultiplied)
    plain.fill(QColor(160,0,0))
    worst = 0
    for zoom in (.42,.46,.7,1.,1.4,2.3):
        for lean,rise in ((0.,.6),(9.,0.),(-22.,.8),(27.,1.)):
            ground = QImage(400,400,QImage.Format_ARGB32_Premultiplied)
            ground.fill(QColor(255,255,255))
            with QPainter(ground) as p:
                p.setRenderHints(QPainter.Antialiasing|QPainter.SmoothPixmapTransform)
                p.translate(200,200)
                p.scale(zoom,zoom)
                bent(p,plain,-50.,-70.,(0.,0.),lean,0.,rise)
            for y in range(int(200-30*zoom),int(200+10*zoom)):
                worst = max(worst,*(ground.pixelColor(round(200+x*zoom),y).green() for x in (-26,0,26)))
    check('no light shines through his waist',worst < 12,worst)

    # The fist is down when the sparks fly, not a moment later.
    s = stage()
    b,rig = s.hero,s.hero.armour
    assert s.perform('landing')
    while not (rig.scene and rig.scene.t >= 0):
        s.advance(1/60)
    q = rig.pose()
    check('the fist is in before he hits the ground',rig.scene.fold > .9 and abs(rig.life.shown['upper',-1]) < 40,
          (rig.scene.fold,rig.life.shown['upper',-1]))

    # A shoulder plate comes after the arm, by about a tenth of a second.
    s = stage()
    b,rig = s.hero,s.hero.armour
    assert s.perform('landing')
    from suit_life import cap
    behind = 0.
    for _ in range(70):
        s.advance(1/60)
        rig.pose()
        goal = cap(rig.life.shown['lean',0],rig.life.shown['upper',1],1)
        behind = max(behind,abs(goal-rig.life.bearing(1)))
    check('the shoulder plates arrive late',1.5 < behind < 33,behind)
else:
    for what in ('he leans before he moves','he looks where the pointer is','the chest leans further than the hips',
                 'the shoulder plates arrive late'):
        check(what,False,'there is no suit_life')

# No cut where one pose follows another.
for key in ('landing','dance_music','time_check','repulsor','wave'):
    s = stage()
    b,rig = s.hero,s.hero.armour
    was = joints(rig)
    assert s.perform(key)
    first = 0.
    for _ in range(4):
        s.advance(1/60)
        now = joints(rig)
        first = max(first,turn(now,was))
        was = now
    check(f'{key} begins without a cut',first < 13,first)

# Nobody hangs in the air on cold boots, and no flame begins or ends from one picture to the next.
if hasattr(rig,'life') and hasattr(rig.life,'flame'):
    for key in ('tools','cooling','charging'):
        s = stage()
        b,rig = s.hero,s.hero.armour
        assert s.perform(key)
        story,low,step,was = s.script,9.,0.,rig.life.flame(-1)[0]
        for _ in range(60*8):
            s.advance(1/60)
            now = rig.life.flame(-1)[0]
            low,step,was = min(low,now),max(step,abs(now-was)),now
            if s.script is not story:
                break
        check(f'his boots burn all through {key}',low > .1,low)
        check(f'and nothing cuts the flame in {key}',step < .3,step)

    # A hand rolls and closes on its way to the next shape.
    s = stage()
    b,rig = s.hero,s.hero.armour
    assert s.perform('dance_music')
    story,most,was = s.script,0.,None
    for _ in range(60*9):
        s.advance(1/60)
        rig.pose()
        now = rig.hands[1].curl
        most,was = max(most,abs(now-was) if was is not None else 0.),now
        if s.script is not story:
            break
    check('his hands close and open gradually',most < .34,most)

    # In a breath of air one palm helps the boots.
    s = stage()
    b,rig = s.hero,s.hero.armour
    rig.life.turn_at = 1e9
    rig.life.hold[1] = s.clock
    out = power = 0.
    for _ in range(50):
        s.advance(1/60)
        q = rig.pose()
        out,power = max(out,q.arms[1][1]),max(power,rig.life.blast(1))
    check('a palm steadies him in the wind',out > 20 and power > .2,(out,power))

    # Going down he is no still picture: the arms go up, the boots brake, the knees take the landing. It takes as long as ever.
    s = stage()
    b,rig = s.hero,s.hero.armour

    def down():
        yield from s.land()
        yield 2.
    s.begin(down())
    high,fire,dip,cut,took,was = 0.,0.,0.,0.,0.,joints(rig)
    alive = True
    for _ in range(150):
        s.advance(1/60)
        if b.mode=='air':
            took += 1/60
            alive = alive and rig.active()
            now = joints(rig)
            cut,was = max(cut,turn(now,was)),now
            high,fire = max(high,rig.pose().arms[1][1]),max(fire,rig.life.flame(1)[0])
        elif b.mode=='floor':
            dip = max(dip,rig.life.dip.at)
    check('he falls as a body, not as a picture',alive and high > 50,(alive,high))
    check('without a cut',cut < 26,cut)
    check('his boots brake above the ground',fire > .5,fire)
    check('his knees take the landing',dip > 5,dip)
    check('and the fall is as long as before',abs(took-.62) < .1,took)

    # On the ground he waits like a person: on one leg, then on the other, with his feet where they are.
    s = stage()
    b,rig = s.hero,s.hero.armour
    ways = []

    def wait():
        yield from s.land()
        yield 14.
        ways.append(1)
    s.begin(wait())
    hips,feet,arms = [],[],[]
    for _ in range(60*17):
        s.advance(1/60)
        if ways:
            break
        if b.mode=='floor' and rig.walk.active() and rig.life.still() and s.clock-rig.life.stood > .8:
            legs = rig.walk.legs(rig.walk.pose())[1]
            hips.append((legs[-1][0][0]+legs[1][0][0])/2)
            feet.append(rig.walk.pose()[2])
            arms.append(rig.walk.joints()['upper',1])
    check('he stands long enough to see it',len(hips) > 300,len(hips))
    if hips:
        check('his weight goes from one leg to the other',min(hips) < -4 and max(hips) > 4,(min(hips),max(hips)))
        check('his boots stay where they are',max(feet)-min(feet) < .5,max(feet)-min(feet))
        check('his arms go with it',max(arms)-min(arms) > 6,max(arms)-min(arms))
        check('and he does it calmly',max(abs(u-v) for u,v in zip(hips,hips[1:])) < .9,max(abs(u-v) for u,v in zip(hips,hips[1:])))

    # What lies on the ground is worth a look.
    def stay():
        yield from s.land()
        yield 9.
    s = stage()
    b,rig = s.hero,s.hero.armour
    s.begin(stay())
    for _ in range(150):
        s.advance(1/60)
    turned = []
    for way in (1,-1):
        for _ in range(80):
            b.look.to = .6*way
            s.advance(1/60)
        turned.append(rig.walk.joints()['yaw',0])
    check('standing he looks at the ball',turned[0]*b.face > .25 and turned[1]*b.face < -.25,turned)

    # In the game he looks at the ball that waits for a throw, and then at the pointer that should throw it.
    s = stage()
    b,rig = s.hero,s.hero.armour
    b.look.to = -.8   # left over from a glance before
    assert s.perform('fetch')
    ways = set()
    for _ in range(60*9):
        look(s,b.x-400,400)
        s.advance(1/60)
        ball = next((a for a in s.things if a.grab),None)
        if ball and rig.life.still() and abs(rig.life.gaze.at) > .3:
            ways.add('ball' if (rig.life.gaze.at > 0)==(ball.x > b.x) else 'pointer')
    check('he waits for the throw with his eyes on both',ways=={'ball','pointer'},ways)

    # He holds the glove he checks towards us, so that the fingers can be seen.
    s = stage()
    b,rig = s.hero,s.hero.armour
    assert s.perform('gauntlet_check')
    size = 0.
    for _ in range(180):
        s.advance(1/60)
        rig.pose()
        size = max(size,rig.near[1])
    check('he holds the gauntlet towards us',size > 1.4,size)
else:
    for what in ('his boots burn all through tools','his hands close and open gradually','a palm steadies him in the wind',
                 'his weight goes from one leg to the other','standing he looks at the ball','he falls as a body, not as a picture','he holds the gauntlet towards us'):
        check(what,False,'there is nothing for it')

# What is only his.
own = {k:v for k,v in s.c.own.items() if k not in s.c.parts.motion}
check('he has small actions of his own',{'gauntlet_check','visor_flip','boot_hiccup'} <= set(own),list(own))
check('people can pick them by name',all(listed.get(k)==a['title'] for k,a in own.items()) and bool(own),listed)
check('he may do them by himself',bool(own) and not any(a['big'] for a in own.values()))
surface = QImage(600,400,QImage.Format_ARGB32_Premultiplied)
if own:
    from suit_own import DURATIONS
for key in own:
    s = stage()
    b,rig = s.hero,s.hero.armour
    rest = joints(rig)
    home = b.x,b.y
    before = strength(s)
    assert s.perform(key),key
    story,seconds,most,step,was,modes = s.script,0.,0.,0.,rest,set()
    while s.script is story and seconds < 9:
        s.advance(1/60)
        seconds += 1/60
        modes.add(b.mode)
        now = joints(rig)
        most,step,was = max(most,turn(now,rest)),max(step,turn(now,was)),now
        if round(seconds*60)%4==0:
            surface.fill(0)
            with QPainter(surface) as p:
                p.translate(300-b.x,200-b.y)
                s.paint(p)
    title = own[key]['title']
    check(f'{title} takes as long as it should',abs(seconds-DURATIONS[key]) < .6,seconds)
    check(f'{title} happens where he hovers',modes=={'rope'} and hypot(b.x-home[0],b.y-home[1]) < 45,(modes,b.x-home[0],b.y-home[1]))
    check(f'{title} can be seen',most > 9 or key=='plate_check',most)
    check(f'{title} has no cut',step < 26,step)
    check(f'{title} ends at rest',turn(joints(rig),rest) < 26,turn(joints(rig),rest))
    check(f'{title} costs no strength',strength(s)==before,(before,strength(s)))

print('FAILED: '+', '.join(fails) if fails else 'Iron Man is alive between his great moves.',flush=True)
os._exit(bool(fails))
