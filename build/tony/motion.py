"""Joint transforms for Tony's standalone eight-second greeting.

The bind pose is the open-armed portrait. Coordinates are in fitting pixels,
with y down and z towards the viewer. All motion is sampled from one clock.
"""
from math import cos, sin, pi, radians
import numpy as np

DURATION = 8
NECK = (537,213,8)
PELVIS = (542,742,0)
SPINE = (542,582,0)


def ease(x):
    x = max(0.,min(1.,x))
    return x*x*(3-2*x)


def beat(t, a,b,c,d):
    return ease((t-a)/(b-a))*ease((d-t)/(d-c))


def shift(x=0,y=0,z=0):
    m = np.eye(4)
    m[:3,3] = x,y,z
    return m


def turn(axis, angle):
    axis = np.asarray(axis,dtype=float)
    x,y,z = axis/np.linalg.norm(axis)
    s = sin(radians(angle))
    c = cos(radians(angle))
    n = np.array([[0,-z,y],[z,0,-x],[-y,x,0]])
    m = np.eye(4)
    m[:3,:3] += n*s+(n@n)*(1-c)
    return m


def about(at, roll=0, yaw=0, pitch=0):
    m = turn((0,0,1),roll) @ turn((0,1,0),yaw) @ turn((1,0,0),pitch)
    m[:3,3] = at-m[:3,:3]@at
    return m


def apply(matrix, point):
    return matrix[:3,:3]@point+matrix[:3,3]


def stance(hips,side):
    """Two rigid segments end at a stationary ankle. The knee flexes forwards."""
    hip = np.array((540+side*78,779,0.))
    knee = np.array((535+side*108,1037,40.))
    ankle = np.array((535+side*147,1340,0.))
    h = apply(hips,hip)
    axis = ankle-h
    d = np.linalg.norm(axis)
    axis /= d
    a,b = np.linalg.norm(knee-hip),np.linalg.norm(ankle-knee)
    along = (a*a-b*b+d*d)/(2*d)
    forward = np.array([0.,0.,1.])-axis[2]*axis
    k = h+axis*along+forward/np.linalg.norm(forward)*np.sqrt(max(0,a*a-along*along))

    def align(start, end, new_start, new_end):
        u,v = end-start,new_end-new_start
        n = np.cross(u,v)
        m = np.eye(4)
        if np.linalg.norm(n)>1e-7:
            m = turn(n,np.degrees(np.arctan2(np.linalg.norm(n),u@v)))
        m[:3,3] = new_start-m[:3,:3]@start
        return m

    return align(hip,knee,h,k),align(knee,ankle,k,ankle)


def unshorten(a,b,amount):
    """Recover the length lost in the open-arm reference, along the bone only."""
    direction = np.subtract(b,a)
    direction = direction/np.linalg.norm(direction)
    m = np.eye(4)
    m[:3,:3] += amount*np.outer(direction,direction)
    m[:3,3] = a-m[:3,:3]@a
    return m


def arm(chest,t,side,breath):
    # Delay each joint down the chain. The palms turn out before the cuffs settle.
    lead = side<0
    def reach(lag):
        return beat(t-lag-(0 if lead else .13),3.06,4.27,5.86,7.28)
    def greet(lag):
        return beat(t-lag,.38,1.13,2.09,2.93) if lead else 0.
    shoulder,elbow,wrist = (542+side*140,358,0),(542+side*250,477,9),(543+side*402,560,45)
    wave = greet(0)
    spread = reach(0)
    shrug = beat(t,4.60,4.96,5.06,5.64)
    pulse = sin(2*pi*(t-1.20)*1.64)*beat(t,.92,1.23,2.02,2.40)
    sway = sin(2*pi*t/DURATION*2+side)
    rest = 1-wave-spread
    raise_arm = -31+42*wave+32*spread+6*shrug+1.2*sway
    bend = -51+144*greet(.066)+54*reach(.085)+8*shrug+1.2*sway
    if lead:
        bend += 5*pulse
    else:
        raise_arm += 1.5*beat(t,.60,1.36,2.0,2.96)
        bend -= 2*beat(t,.72,1.48,2.14,3.07)
    # Let the wrist trail slightly on the way up. Releasing it with the
    # forearm prevents a sharp bend on the faster downward stroke.
    salute = beat(t,.49,1.24,2.16,3.0) if lead else 0.
    hand = -84+182*salute+90*reach(.13)+8*shrug+1.5*sway
    if lead:
        hand += 13*pulse
    # Let each wrist settle a beat after its sleeve. Both motions have
    # zero velocity at the loop boundary and remain tied to the pose clock.
    arrival = beat(t,2.73,3.02,3.03,3.34) if lead else 0.
    arrival += beat(t-(0 if lead else .13),7.04,7.39,7.42,7.84)
    hand -= 4.2*arrival
    sign = -side
    lift = 12*wave+6*spread+7*shrug
    clavicle = chest @ shift(side*(9+8*rest+lift*.22),-lift-2*breath,6*wave)
    shoulder_turn = clavicle @ about(shoulder,sign*raise_arm,sign*(14*wave+5),9*wave)
    upper = shoulder_turn @ unshorten(shoulder,elbow,.21*rest+.12*wave)
    # The elbow hinge follows the end of the upper sleeve. Its rotation
    # and all joints below it stay rigid, even when the arm foreshortens.
    forearm = shoulder_turn @ about(elbow,sign*(bend-raise_arm),sign*(6-10*wave))
    forearm[:3,3] += apply(upper,elbow)-apply(forearm,elbow)
    relaxed = 1-greet(.095)-reach(.10)
    twist = turn(np.subtract(wrist,elbow),sign*(2*relaxed+3*spread-6*wave))
    twist[:3,3] = wrist-twist[:3,:3]@wrist
    # Tip the cut of the cuff without bending the whole lower sleeve.
    along = np.array((side*152.,83.,0.))
    along /= np.linalg.norm(along)
    across = np.array((-side*along[1],abs(along[0]),0.))
    hem = np.eye(4)
    hem[:3,:3] += relaxed*np.outer(-.26*along-.08*across,across)
    hem[:3,3] = wrist-hem[:3,:3]@wrist
    cuff = forearm@twist@hem
    # The thumb comes toward the viewer as the palm turns to the thigh.
    # Rotate about the hand's long axis, independently of the shirt cuff.
    palm = forearm@twist@about(wrist,sign*(hand-bend),-sign*10*relaxed,-(138+side*5+2*sway+4*arrival)*relaxed)
    return clavicle,upper,forearm,cuff,palm


# Local coordinates along the hand, across the knuckles and out of the palm.
# Each row gives the base joint, three phalange lengths and the finger radius.
FINGERS = ((60,-15,32,19,16,7.5), (62,0,34,21,17,7.7),
           (57,15,31,19,16,7.1), (50,28,24,15,13,6.2))


def hand_point(side,r,y,z=0):
    return 543+side*(402+r),560+y,45+z


def fingers(bones,t,side):
    palm = bones['palm',side]
    sign = -side
    wave = beat(t,.53,1.16,2.23,2.96) if side<0 else 0.
    open_arms = beat(t-(.13 if side>0 else 0),3.18,4.33,5.99,7.42)
    rest = 1-wave-open_arms
    base = hand_point(side,22,-14,6)
    thumb = palm@about(base,sign*(30+6*wave-17*rest),sign*(3-10*wave+12*rest),-18*rest)
    bones['thumb',side] = thumb
    bones['thumb-tip',side] = thumb@about(hand_point(side,63,-14,6),-sign*(12+8*rest),sign*8*rest)
    for i,(r,y,a,b,_,_) in enumerate(FINGERS):
        # The outer fingers fold further and open last.
        delay = .016*(i-1)
        greeting = beat(t-delay,.53,1.16,2.23,2.96) if side<0 else 0.
        offer = beat(t-delay-(.13 if side>0 else 0),3.18,4.33,5.99,7.42)
        flex = (1-greeting-offer)*(1-.1*side+.065*sin(4*pi*t/DURATION+side))

        fan = (0,-2,-5,-9)[i]+(6,0,-3,-8)[i]*wave
        fan += (-2,2,6,11)[i]*rest
        curl = flex*(12+i*3.8)+2
        knuckle = hand_point(side,r,y)
        base = palm@about(knuckle,sign*fan,sign*curl)
        middle = base@about(hand_point(side,r+a,y),yaw=sign*(1+flex*(32+5*i)))
        tip = middle@about(hand_point(side,r+a+b,y),yaw=sign*(1+flex*(12+2.7*i)))
        bones['finger',side,i] = base
        bones['middle',side,i] = middle
        bones['tip',side,i] = tip


def pose(seconds):
    t = seconds%DURATION
    phase = t*2*pi/DURATION
    breath = sin(2*phase-.45)
    welcome = beat(t,.22,.95,2.24,3.25)
    extend = beat(t,3.10,4.38,5.76,7.34)
    glance = beat(t,3.36,4.24,4.60,5.76)
    settle = beat(t,2.42,3.01,3.13,3.81)
    nod = beat(t,1.85,2.16,2.17,2.53)+beat(t,6.23,6.61,6.63,7.18)
    weight = .24*sin(2*phase)-.89*welcome+.83*settle+.58*extend
    roll = -1.45*weight
    hips = shift(26*weight,3+7*settle+2.6*nod,0) @ about(PELVIS,roll,2.2*weight)
    chest = hips @ shift(0,-3.6*breath-3*extend,0) @ about(
        SPINE,2*weight+.48*sin(2*phase),4.4*welcome-4.7*glance,1.4*extend-2.4*nod)
    head = chest @ about(NECK,-5*welcome+3.7*glance-2*nod+.75*breath,
                         5.3*beat(t,.08,.78,2.14,3.05)-4.7*glance+4.8*settle+1.6*sin(phase),-6.4*nod+3*extend-1.25*breath)
    bones = dict(hips=hips,chest=chest,head=head,floor=np.eye(4))
    for side in (-1,1):
        bones['leg',side],bones['shin',side] = stance(hips,side)
        for name,matrix in zip(('shoulder','upper','forearm','cuff','palm'),arm(chest,t,side,breath)):
            bones[name,side] = matrix
        fingers(bones,t,side)
    return bones
