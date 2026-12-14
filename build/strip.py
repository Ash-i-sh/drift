"""Film strips of the main animations, to check the motion frame by frame."""
import sys;sys.path.insert(0,'build')
from film import *
out=Path('dist/preview')
f=Film(size=(760,150));h,i=f.h,f.i;S=h.Signal
i.sigOn=False
h.relay.push(S('done','Claude Code','Finished','The settings window now covers time, layout and motion.','Drift',seconds=4))
f.focus=200;f.run(1.0);f.strip(out/'strip-split.png',2,4)
f.frames=[];f.run(4.2);f.strip(out/'strip-fold.png',8,4)
f.frames=[];f.size=(560,270);f.focus=280;h.studio.ambient.playing=True;i.refresh();f.run(.8,False)
i.showpanel('Home');i.leaveAt=0;f.run(.8);f.strip(out/'strip-home.png',3,4)
f.frames=[];i.showpanel('Tasks');f.run(.6);f.strip(out/'strip-tab.png',3,4)
f.frames=[];i.showpanel('');f.run(.7);f.strip(out/'strip-close.png',3,4)
h.studio.ambient.playing=False;f.close()
