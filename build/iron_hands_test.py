"""Check the gauntlets on the real stage, including mirrored and banked flights."""
from math import dist, hypot
import os
import sys

os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
sys.path[:0] = ['app','build']
from PySide6.QtCore import QPointF
from PySide6.QtWidgets import QApplication
from armour import local
from armour_preview import Preview
from performer import Flyer, Pose
from suit_ball import CARRY, Glider, SIDE, cradle
from play_ball import Ball
from suit_flight import Wings
from suit_hands import REST
from suit_show import Scene, attach, take_off
import suit_idle


def jet(body,side):
    rig = body.armour.pose()
    name = 'palm-left' if side < 0 else 'palm-right'
    assert rig.points[name] == local(rig.arms[side][-1])
    tr = body.picture_transform()
    at,tip = (tr.map(QPointF(*rig.points[k])) for k in (name,name+'-tip'))
    return tip.x()-at.x(),tip.y()-at.y()


def aligned(vector,direction):
    return sum(a*b for a,b in zip(vector,direction)) > .99*hypot(*vector)*hypot(*direction)


def cruise(stage,hz,face,vx,vy,style):
    body = stage.hero
    body.face = face
    take_off(stage)
    scene = Scene(stage,'homeward',suit_idle)
    scene.wings = Wings(style)
    attach(stage,scene)
    for i in range(hz+1):
        stage.clock += 1/hz
        scene.reset()
        scene.base = 460+i*vx/hz,300+i*vy/hz
        scene.fly()
        scene.set_pose()
    rig = body.armour.pose()
    for side in (-1,1):
        if style=='fist' and side*face*vx>0:
            assert scene.fist==side and not rig.power[side]
        else:
            assert rig.power[side]>.45 and rig.hands[side].flex>85
            assert aligned(jet(body,side),(-vx,-vy)),(face,vx,vy,side)
    if vx and not vy and style=='cruise':
        scene.reset()
        scene.wings.brake = 1.
        scene.wings.roll = 26 if vx>0 else -26
        scene.wings.wear(scene)
        scene.set_pose()
        for side in (-1,1):
            dx,dy = jet(body,side)
            assert dx*vx>0 and dy>0
    attach(stage,None)


def run(stage,hz,face):
    b = stage.hero
    stage.left,stage.right,stage.floor = 0,1260,760
    stage.anchor = lambda:(420,34)
    stage.gx,stage.gy = 420,34+stage.want
    b.face = face
    b.armour.float.snap(1)
    stage.join()
    stage.hang()
    stage.begin(stage.life())
    assert all(pose==REST for pose in b.armour.pose().hands.values())
    for action in ('wave','repulsor','transfer','loop'):
        assert stage.perform(action)
        aimed = waved = False
        powered = set()
        for _ in range(hz*10):
            stage.advance(1/hz)
            if not stage.performing:
                break
            rig = b.armour.pose()
            for side in (-1,1):
                _,_,_,lower,wrist,_,palm = rig.arms[side]
                assert 5 <= dist(wrist,palm) <= 13.01
                if rig.power[side]>.2:
                    powered.add(side)
                    assert abs((rig.axes[side]-lower+180)%360-180)<90
                if action=='repulsor' and rig.power[side]>.9 and abs(b.vx)>340:
                    if b.sprite_action[0]=='jet-cruise' and b.sprite_action[1]>.25:
                        assert aligned(jet(b,side),(-b.vx,-b.vy))
            if rig.aim>.98:
                aimed = True
                assert not rig.power[rig.side] and b.art_point('carry')==local(rig.arms[rig.side][-1])
            if action=='wave' and rig.hands[1].turn<20:
                waved = True
                assert rig.hands[-1]==REST
        assert not stage.performing and b.mode=='rope'
        assert waved if action=='wave' else powered=={-1,1},(action,hz,face,powered)
        if action=='repulsor':
            assert aimed


def games(stage):
    flyer = Flyer(stage)
    for side in (-1,1):
        stage.clock += 1/60
        flyer.take(Pose(400,250,side,aim=(400+side*120,130),grip=1.),1.,1/60)
        rig = stage.hero.armour.pose()
        assert rig.hands[side].curl>.9 and not rig.power[side]
        flyer.take(Pose(400,250,side,aim=(400+side*120,130),light=1.),1.,1/60)
        assert rig.pose().hands[side].flex>85 and rig.scene.work==side
    flyer.done()
    glider = Glider(stage)
    list(glider.take_off())
    glider.scene.wings.style = 'cruise'
    stage.dt = 1/60
    for i in range(55):
        stage.clock += stage.dt
        glider.place(920-13*i,300,CARRY,SIDE)
    rig = stage.hero.armour.pose()
    assert not rig.power[1] and rig.power[-1]>.5
    assert rig.hands[1].turn>230
    ball = Ball(stage,0,0)
    for angle in (0,90,180,270):
        stage.hero.turn.snap(angle)
        assert abs(dist(stage.hero.hand(),cradle(stage.hero,ball))-ball.r)<1e-6
    attach(stage,None)


if __name__=='__main__':
    app = QApplication([])
    window = Preview()
    window.timer.stop()
    for hz in (30,60,120):
        for face in (-1,1):
            window.canvas.use(True)
            stage = window.canvas.stage
            run(stage,hz,face)
            for dx,dy in ((-900,0),(900,0),(0,-900),(-840,-310),(840,-310)):
                cruise(stage,hz,face,dx,dy,'cruise')
                if dx:
                    cruise(stage,hz,face,dx,dy,'fist')
        print(hz,'Hz, both facings, gestures, thrust, braking and returns passed')
    games(stage)
    print('Left and right game hands and carrying the ball passed')
