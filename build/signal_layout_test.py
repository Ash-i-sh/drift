"""Make sure a full-size command alert can be read and clicked on each screen."""
import sys
sys.path[:0] = ['app','build']
from film import Film, QRect, QRectF, QPointF, finish
from record import alert_frame

f=Film(size=(840,250),zoom=1,focus=200,signalFold='Stay open',
       season='Off',updates='Off',themeSync=False,claude=False)
i=f.i
f.run(.6,False)
for width,left,scale,direction in [(800,400,1,'below'),(1920,960,1,'right'),
                                    (1366,683,1.5,'below'),(1536,1340,1.25,'left'),
                                    (1920,210,1.5,'right'),(840,200,1,'right')]:
    if width==840:
        alert_frame(f)
    else:
        i.signal_geometry=lambda:(QRect(-width,0,width,1024),
            QRectF(left-width-i.w*scale/2,0,i.w*scale,i.ht*scale).toAlignedRect(),scale)
    f.h.relay.push(f.h.Signal('ask','Claude Code','Run a command',code='npm run build',
                              project='Sample',seconds=60))
    f.run(1.5,False)
    alert=i.sigrect()
    g,primary,z=i.signal_geometry()
    assert alert.width()>390 and alert.height()>110
    assert not QRectF(0,0,i.w,i.ht).intersects(alert), (width,alert)
    assert primary.x()+alert.left()*z>=g.left() and primary.x()+alert.right()*z<=g.right()
    if direction=='below':assert alert.top()>i.ht
    elif direction=='left':assert alert.right()<-15
    else:assert alert.left()>i.w+15
    for key in (':allow',':deny'):
        assert alert.contains(QPointF(f.spot(key)[0]+i.w/2-f.focus,f.spot(key)[1])),key
    f.h.relay.answer(f.h.relay.items[0],'deny')
    f.run(1.4,False)
    assert not i.sigOn
    print(width,scale,direction,'passed')
f.close()
finish()
