"""Textured surfaces and skin weights for the civilian fitting, in portrait coordinates."""
import numpy as np
from PySide6.QtGui import QImage, QPainter
from PySide6.QtCore import Qt
from fitting import WIDTH, HEIGHT, Tony, FIGURE, aviators, contour
from motion import FINGERS, hand_point


def ramp(lo,hi,x):
    f = np.clip((x-lo)/(hi-lo),0.,1.)
    return f*f*(3.-2.*f)


def roundness(x):
    return np.sqrt(np.clip(1-x*x,0,1)+.05)-.224


def grid(x0,y0,x1,y1,spacing=5):
    y,x = np.mgrid[y0:y1:spacing,x0:x1:spacing].astype('f')
    return x,y


def texture(source=None,clip=None,glasses=False):
    image = QImage(WIDTH,HEIGHT,QImage.Format_ARGB32_Premultiplied)
    image.fill(Qt.transparent)
    with QPainter(image) as p:
        p.setRenderHint(QPainter.Antialiasing)
        if clip:
            p.setClipPath(clip)
        if source is not None:
            p.drawImage(0,0,source)
        if glasses:
            aviators(p)
    return image.convertToFormat(QImage.Format_RGBA8888_Premultiplied)


def mesh(x,y,z,weights,uv=None):
    # At most four adjacent bones influence a vertex. Preserve full precision
    # at shared boundaries so viewpoints and accessories cannot drift apart.
    order = list(weights)
    w = np.stack([np.broadcast_to(weights[key],x.shape) for key in order],axis=-1)
    w = w.reshape(-1,len(order))
    assert np.max(abs(w.sum(1)-1))<.0001
    assert ((w>0).sum(1)<=4).all()
    influence = np.zeros((len(w),4),'f')
    bone = np.zeros_like(influence)
    for i in range(min(len(order),4)):
        b = w.argmax(1)
        influence[:,i] = w[np.arange(len(w)),b]
        bone[:,i] = b
        w[np.arange(len(w)),b] = 0
    xyz = np.stack((x,y,z),axis=-1).reshape(-1,3)
    st = np.stack(uv if uv is not None else (x,y),axis=-1).reshape(-1,2)
    vertices = np.hstack((xyz,bone,influence,st)).astype('f')
    base = np.arange(x.size,dtype='i').reshape(x.shape)[:-1,:-1,None]
    n = x.shape[1]
    indices = base + np.array([0,1,n,n,1,n+1],dtype='i')
    return vertices,indices,order


def suit():
    x,y = grid(290,179,800,1449,4)
    # A single garment crosses the belt and crotch. The weight of the legs
    # only begins to take over below the waistcoat and the hem of the jacket.
    half = np.interp(y,[185,245,296,398,560,750],[55,60,175,164,139,175])
    z = 115*roundness((x-542)/half)*np.interp(y,[240,325,445,555,701],[.54,.98,1,.93,.84])
    pants = ramp(690,838,y)
    radius = np.interp(y,[776,1020,1330,1398],[85,55,48,62])
    centre = np.interp(y,[776,1020,1340,1434],[78,108,147,164])
    legs = roundness((abs(x-538)-centre)/radius)
    z = z*(1-pants)+pants*(legs*radius+np.interp(y,[776,1015,1340,1432],[0,39,0,57]))
    z += 15*np.exp(-((x-540)/31)**2)*ramp(223,294,y)*ramp(590,307,y)
    chest = ramp(676,391,y)
    thigh = ramp(712,845,y)
    knee = ramp(967,1090,y)
    feet = ramp(1240,1341,y)
    weights = dict(chest=chest,hips=1-chest-thigh,floor=feet)
    for s in (-1,1):
        side = (x>=538) if s>0 else (x<538)
        weights['leg',s] = (thigh-knee)*side
        weights['shin',s] = (knee-feet)*side
    return mesh(x,y,z,weights)


def portrait():
    x,y = grid(422,12,631,260,2)
    # Shallow eye sockets, cheekbones and nose on a curved cranium. All
    # features stay on a single rigid surface with the fitted spectacles.
    width = np.interp(y,[27,57,99,164,201,230,253],[28,73,80,74,63,47,23])
    cx = np.interp(y,[34,120,225],[519,526,532])
    z = 88*roundness((x-cx)/width)*np.interp(y,[31,72,139,223,250],[.3,.86,1.,.96,.71])
    def bump(a,b,w,h):
        return np.exp(-((x-a)/w)**2-((y-b)/h)**2)
    z += 20*bump(514,169,12,21)+12*bump(518,145,8,27)
    z += 7*bump(490,167,14,14)+8*bump(555,166,16,12)
    z -= 6*bump(493,145,12,8)+6*bump(546,142,13,8)
    return mesh(x,y,z,{'head':1.})


def sleeve(s,lower):
    x,y = grid(0,270,450,650,3)
    wx = x if s<0 else WIDTH-x
    along = ((398-x)*106+(y-358)*119)/(106**2+119**2)
    across = ((x-398)*119+(y-358)*106)/159
    fore = ((292-x)*145+(y-477)*84)/(145**2+84**2)
    off = ((x-292)*84+(y-477)*145)/168
    # Cuff and hand roll together while the elbow keeps its volume.
    if lower:
        # Ease the baggy elbow into a tapered sleeve. Keep the wrist seam
        # and palm attached to the original pencil line of the shirt.
        taper = -.14*off*ramp(.68,.04,fore)
        dx,dy = taper*84/168,taper*145/168
        fold = ramp(245,317,x)*ramp(433,479,y)
        dx += 25*fold
        dy -= 3*fold
        roll = ramp(.26,.84,fore)
        z = 9+25*fore+(53-31*roll)*roundness(off/(55-3*roll))
        weights = {('forearm',s):1-roll,('cuff',s):roll}
    else:
        # The shoulder seam stays sewn to the jacket. The fabric twists
        # progressively from the seam down to the rotation of the elbow.
        z = 9*along+54*roundness(across/61)
        cap = ramp(283,369,y)
        arm = ramp(-.18,.57,along)*cap
        taper = -6*np.exp(-((along-.22)/.33)**2)*cap-.15*across*ramp(.54,1.05,along)
        dx,dy = taper*119/159,taper*106/159
        # Ease the inner sleeve into the armhole beneath the lapels.
        dx += 8*ramp(347,404,x)*cap*ramp(450,384,y)
        # Keep the rounded elbow under the fold of the forearm.
        rounded = ramp(.95,1.45,along)
        dx += 9*rounded
        dy -= 6*rounded
        dx -= 9*np.exp(-((y-363)/46)**2)*ramp(387,347,x)
        weights = {'chest':1-cap,('shoulder',s):cap-arm,('upper',s):arm}
    return mesh(wx-s*dx,y+dy,z,weights,(wx,y))


def sections(profile):
    """Smooth elliptical sections along a digit or across the palm."""
    rows = np.array(profile)
    before,here,after,last = (np.pad(rows,((1,1),(0,0)),mode='edge')[i:i+len(rows)-1]
                              for i in range(4))
    t = np.arange(5)[:,None,None]/5
    rings = here + t*.5*((after-before)+t*((2*before-5*here+4*after-last)
                     +t*(-before+3*here-3*after+last)))
    rings = np.vstack((rings.transpose(1,0,2).reshape(-1,5),rows[-1]))
    r,y,z,w,h = rings.T[:,:,None]
    theta = np.linspace(0,np.pi*2,65)
    return np.broadcast_arrays(r,y+w*np.cos(theta),z+h*np.sin(theta))


def hand(side):
    # The palm is deeper at the heel and flattens toward the finger roots.
    # Keep the wrist inside the shirt even when viewed edge-on.
    r,y,z = sections([(-22,-3,0,22,18),(-3,-3,0,25,20),(16,-3,0,24,18),
                      (32,0,0,30,17),(47,3,0,32,15),(57,3,0,31,13.7),
                      (65,2,0,29,12),(73,1,0,26,9.1),(79,0,0,.3,.3)])
    # The web between fingers recedes towards the outside of the palm.
    r = r - ramp(40,76,r)*(np.maximum(y,0)*.27 + (y/17)**2)
    # Knuckles and the tendons running from the wrist are visible on
    # the back of the hand when the arms are down.
    back = ramp(-2,-9,z)
    for root,offset,*_ in FINGERS:
        delta = y-offset*(.48+.52*r/60)
        ridge = np.exp(-(delta/4.1)**2-((r-32)/20)**2)
        joint = np.exp(-((r-root)/8)**2-(delta/6.5)**2)
        z = z - back*(.67*ridge + 1.85*joint)
    palm = ('palm',side)
    uv = (np.clip(141-r,80,125),np.clip(560+y,541,587))
    yield mesh(*hand_point(side,r,y,z),{palm:1.},uv)

    # A broad thenar pad blends the opposable thumb into the palm.
    r,y,z = sections([(6,-8,3,1,1),(20,-10,6,13,10),(33,-12,6,17,10),
                      (48,-13,6,13,9),(60,-14,6,9,9),(67,-14,6,9,8.5),
                      (76,-14,7,8.7,7.7),(83,-14,7,6,6),(86,-14,7,.2,.2)])
    a,b = ramp(12,41,r),ramp(56,70,r)
    uv = (np.clip(136-r*.88,67,122),np.clip(557-.59*r+(y+14)*.44,507,557))
    yield mesh(*hand_point(side,r,y,z),{palm:1-a,('thumb',side):a-b,('thumb-tip',side):b},uv)
    for i,(start,offset,a,b,c,w) in enumerate(FINGERS):
        length = a+b+c
        d,y,z = sections([(-12,0,0,1,1),(-4,0,0,w*1.13,w*1.1),
                          (8,0,0,w*1.05,w*1.03),(a-6,0,0,w*.92,w*.93),
                          (a,0,0,w,w),(a+7,0,0,w*.86,w*.85),
                          (a+b,0,0,w*.85,w*.85),(length-7,0,1,w*.82,w*.82),
                          (length-2,0,1,w*.58,w*.58),(length,0,1,.15,.15)])
        root = ramp(-6,9,d)
        mid = ramp(a-6,a+6,d)
        tip = ramp(a+b-5,a+b+5,d)
        weights = {palm:1-root,('finger',side,i):root-mid,
                   ('middle',side,i):mid-tip,('tip',side,i):tip}
        # Sample the original finger pads along their centre lines.
        u = (67,73,80,91)[i]-(47,50,44,29)[i]*np.clip(d/length,0,1)
        v = (555,569,581,592)[i]+((67,73,80,91)[i]-u)*(.18,.10,.12,.05)[i]
        yield mesh(*hand_point(side,start+d,offset+y,z),weights,(u,v+.42*y))


def surfaces():
    original = Tony().image
    # Advancing a folded elbow exposes the underside of a sleeve. Use a
    # rounded overlap instead of ending both surfaces on a straight cut.
    upper = contour((310,275),(425,285),(427,385,411,436),
                    (352,525,297,552,256,514),(235,489,259,439,290,404))
    # The original open palm ends at this curved shirt opening. The new
    # hand turns behind the lip of the cuff instead of twisting its fabric.
    lower = contour((105,414),(205,441),(256,449,315,422,317,483),
                    (318,515,286,535,246,564),(210,588,175,607,152,609),
                    (138,598),(138,586),(149,585),(155,568,150,540,131,523))
    coat = FIGURE.intersected(contour((0,257),(472,257),(488,186),
                                      (580,186),(594,239),(WIDTH,243),
                                      (WIDTH,HEIGHT),(0,HEIGHT)))
    face = contour((430,12),(622,12),(623,193),(587,200),
                   (580,213,566,227,551,237),(526,254,496,239,481,216),(426,200))
    # Recessed shirt openings remain behind the wrists during pronation.
    x,y = grid(125,521,162,592,1)
    for side in (-1,1):
        wx = x if side<0 else WIDTH-x
        yield 'opening',mesh(wx,y,np.zeros_like(x),{('cuff',side):1.},(x,y)),texture(original).copy(0,0,1,1)
    skin = texture(original).copy(0,0,160,612)
    for side in (-1,1):
        for name,part in zip(('palm','thumb','digit','digit','digit','digit'),hand(side)):
            yield name,part,skin
    for side in (-1,1):
        for elbow,mask in ((False,upper),(True,lower)):
            tex = texture(original,mask)
            if side>0:
                tex = tex.mirrored(True,False)
            yield 'arm',sleeve(side,elbow),tex
    yield 'torso',suit(),texture(original,coat)
    head = portrait()
    yield 'head',head,texture(original,face)
    yield 'glasses',head,texture(glasses=True)
