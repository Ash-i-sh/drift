"""Render Drift's own scene and portrait painters with a deterministic simulation clock."""
import os,sys,subprocess as sp,json,math,random
from pathlib import Path
os.environ['QT_QPA_PLATFORM']='offscreen'
sys.path.insert(0,str(Path(__file__).resolve().parent))
from engineer_preview import (QApplication,QImage,QPainter,Qt,QColor,QRectF,Theatre,fonts,
                              FACES,ENTRIES,GROUPS,ROOT,W,H,label,tile)

FPS=60
TEMP=ROOT/'dist'/'motion-lab'/'chapters'
DEST=Path(sys.argv[1]).resolve()
TEMP.mkdir(parents=True,exist_ok=True)
DEST.mkdir(parents=True,exist_ok=True)
app=QApplication([])
fonts(app)
theatre=Theatre(app.primaryScreen())
left=Qt.AlignLeft|Qt.AlignVCenter
right=Qt.AlignRight|Qt.AlignVCenter


def ff(*args):
    return ['ffmpeg','-y','-loglevel','error',*map(str,args)]


def movie(path,frames):
    proc=sp.Popen(ff('-f','rawvideo','-pix_fmt','bgr0','-s','960x620','-r',FPS,'-i','-',
                     '-an','-vf','scale=out_color_matrix=bt709:out_range=tv,format=yuv420p',
                     '-c:v','libx264','-preset','veryfast','-threads',4,'-g',FPS,
                     '-crf',16,'-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709',
                     '-movflags','+faststart',path),stdin=sp.PIPE)
    try:
        for n,im in enumerate(frames,1):
            proc.stdin.write(im.constBits())
    finally:
        proc.stdin.close()
        if proc.wait():raise RuntimeError('ffmpeg error')
    return n


def footer(p,title,subtitle,badge,progress):
    p.fillRect(QRectF(0,H,W,38),QColor('#0c1321'))
    label(p,16,H+2,300,32,title,13,'#f4f8ff',True,left)
    label(p,235,H+2,180,32,subtitle,10,'#9fafcc',False,right)
    label(p,415,H+2,50,32,badge,10,'#83e1da',True,right)
    p.fillRect(QRectF(0,H+36,W*progress,2),QColor('#74ddd2'))


def scenes(key,i):
    random.seed(347+i)
    theatre.start(key)
    group=next(g for g,entries in GROUPS.items() if key in entries)
    if group=='Desktop reactions':group='Simulated desktop event'
    im=QImage(W*2,620,QImage.Format_RGB32)
    for j in range(20*FPS):
        theatre.gaze.to=.45*math.sin(j*.023)
        theatre.pitch.to=.48+.31*math.sin(j*.05)
        theatre.tick(1/FPS)
        im.fill(QColor('#101929'))
        with QPainter(im) as p:
            p.scale(2,2)
            theatre.paint(p)
            footer(p,ENTRIES[key],group,f'{i:02} / {len(ENTRIES)}',i/len(ENTRIES))
        yield im
        if theatre.done and theatre.wait>.26:break
    else:raise RuntimeError(key)


def heads():
    im=QImage(960,620,QImage.Format_RGB32)
    faces=list(FACES.items())[1:]
    for page in range(2):
        for j in range(FPS*6):
            t=j/FPS
            theatre.stage.clock=t
            theatre.gaze.snap(.85*math.sin(2.4*t))
            theatre.pitch.snap(.77*math.sin(3*t+.7))
            im.fill(QColor('#101929'))
            with QPainter(im) as p:
                p.scale(2,2)
                p.setRenderHint(QPainter.Antialiasing)
                p.drawImage(QRectF(0,0,W,H),theatre.bg)
                for idx,(title,mode) in enumerate(faces[page*8:page*8+8]):
                    x=66+116*(idx%4)
                    y=12+128*(idx//4)
                    tile(p,x-54,y,108,119,10,'#0c1321','#344462')
                    theatre.head=mode
                    theatre.face(p,x,y+84,5.15)
                    label(p,x-54,y+86,108,27,title,10,'#dfe9fb',True)
                footer(p,'Inside the notch','Helmet and accessories',f'0{page+1} / 02',(t+6*page)/12)
            yield im
    theatre.head='auto'


def join():
    out=[';FFMETADATA1']
    start=0
    rows=[]
    clips=[]
    for key,title in ENTRIES.items():
        n=int((TEMP/(key+'.len')).read_text())
        out+=['[CHAPTER]',f'TIMEBASE=1/{FPS}',f'START={start}',f'END={start+n}',f'title={title}']
        rows.append(dict(key=key,title=title,start=start/FPS,duration=n/FPS,
                         group=next(g for g,entries in GROUPS.items() if key in entries)))
        start+=n
        clips.append(f"file '{key}.mp4'")
    (TEMP/'reel.ffmeta').write_text('\n'.join(out)+'\n','utf8')
    (TEMP/'reel.txt').write_text('\n'.join(clips)+'\n','utf8')
    (TEMP/'chapters.json').write_text(json.dumps(rows,indent=1),'utf8')
    sp.run(ff('-f','concat','-safe',0,'-i',TEMP/'reel.txt','-i',TEMP/'reel.ffmeta',
              '-map','0:v','-map_metadata',1,'-map_chapters',1,'-c','copy','-movflags','+faststart',
              DEST/'All-40.mp4'),check=True)


if __name__=='__main__':
    selected=sys.argv[2:]
    if not selected or 'heads' in selected:
        print('Helmets',movie(DEST/'Helmets.mp4',heads()),flush=True)
    for i,key in enumerate(ENTRIES,1):
        if selected and key not in selected:continue
        app.processEvents()
        count=movie(TEMP/(key+'.mp4'),scenes(key,i))
        print(key,count,flush=True)
        (TEMP/(key+'.len')).write_text(str(count))
    if not selected or 'join' in selected:join()
