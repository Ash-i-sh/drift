"""Frame pacing and processor use of a hanging character on the real display."""
import sys;sys.path.insert(0,'app')
import tempfile,json,time,psutil
from pathlib import Path
from PySide6.QtWidgets import QApplication
from PySide6.QtCore import QTimer
from drift import Hub
import cast
d=Path(tempfile.mkdtemp());(d/'c.json').write_text(json.dumps(dict(season='Off',character='moko',hover=False)));app=QApplication([]);app.setQuitOnLastWindowClosed(False);h=Hub(app,d/'c.json');me=psutil.Process();gaps=[];last=[0];paint=[]
old=cast.Stage.frame;draw=cast.Stage.paintEvent
def frame(s):n=time.perf_counter();gaps.append((n-last[0])*1000);last[0]=n;old(s)
def pe(s,e):n=time.perf_counter();draw(s,e);paint.append((time.perf_counter()-n)*1000)
cast.Stage.frame=frame;cast.Stage.paintEvent=pe
def mark(name):
    g=sorted(gaps[2:]) or [0];q=sorted(paint) or [0];print(f'{name:9} frames {len(g):4} mean {sum(g)/len(g):5.1f} ms 95th {g[int(len(g)*.95)-1]:5.1f} worst {g[-1]:5.1f}  paint mean {sum(q)/len(q):4.1f}  cpu {me.cpu_percent()/psutil.cpu_count():4.1f}%');gaps.clear();paint.clear()
def go():
    if not h.cast.stage:print('no stage');app.quit();return
    h.cast.sync();s=h.cast.stage;s.timer.timeout.disconnect();s.timer.timeout.connect(s.frame);s.next=1e9
    QTimer.singleShot(4000,lambda:(mark('settle'),s.begin(iter([999]))));QTimer.singleShot(16000,lambda:(gaps.clear(),paint.clear(),me.cpu_percent()));QTimer.singleShot(21000,lambda:(mark('resting'),s.perform('villain')));QTimer.singleShot(34000,lambda:(mark('villain'),app.quit()))
QTimer.singleShot(2500,go);app.exec();h.cast.stop()
