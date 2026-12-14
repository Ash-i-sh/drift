"""Frame pacing on the real display. Run from the project root."""
import sys;sys.path.insert(0,'app')
from drift import *
import tempfile
app=QApplication([]);app.setQuitOnLastWindowClosed(False)
d=tempfile.TemporaryDirectory()
h=Hub(app,Path(d.name)/'c.json');h.o['hover']=False
a=next(iter(h.windows.values()))
ts=[];cost=[]
orig=Island.paintEvent
def paint(self,e):
    t0=time.perf_counter();orig(self,e);t1=time.perf_counter()
    if self is a and self.frame.isActive():ts.append(t0);cost.append(t1-t0)
Island.paintEvent=paint
seq=['Home','','Timer','Home','Shelf','','Media','','signal','Home','']
def run(i=0):
    global ts,cost
    if i:
        gaps=[(y-x)*1000 for x,y in zip(ts,ts[1:]) if y-x<.3]
        if gaps:print(f"{seq[i-1] or 'collapse':9} frames {len(ts):3} mean gap {sum(gaps)/len(gaps):5.1f}ms 95th {sorted(gaps)[int(len(gaps)*.95)]:5.1f}ms worst {max(gaps):5.1f}ms  paint mean {sum(cost)/len(cost)*1000:.1f}ms max {max(cost)*1000:.1f}ms")
        ts,cost=[],[]
    if i==len(seq):
        print('media:',{k:(v if k!='art' else len(v or b'')) for k,v in h.track.items()},h.media_status,'sources',native.sources,'vol',h.vol,'batt',h.battery)
        h.cleanup();app.quit();return
    if seq[i]=='signal':h.relay.push(h.Signal('done','Claude Code','Finished','The settings window now covers time, layout and motion.','Drift',seconds=3))
    else:a.showpanel(seq[i]);a.leaveAt=0
    QTimer.singleShot(1100,lambda:run(i+1))
QTimer.singleShot(4000,run)
app.exec()
