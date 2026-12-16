"""A 60 Hz overview with four close views at a time, taken from full-size chapters."""
import sys, subprocess as sp
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from record_engineer import (movie,ff,DEST,TEMP,FPS,QImage,QPainter,QColor,Qt,label,ENTRIES,left,right)

# Start in seconds, followed by a crop centred on the relevant gesture.
PAGES=[
    [('assembly',.07,526,297),('foam',.14,608,305),
     ('dance_music',1.27,525,365),('orrery',1.68,583,266)],
    [('heist',.82,635,365),('workshop',.66,526,289),
     ('service',.69,526,365),('shower',.97,526,263)],
    [('invasion',1.20,524,270),('catch_ball',.53,609,294),
     ('fireworks',1.93,520,264),('terminal',.71,525,365)]]
LENGTH=4


def highlights():
    board=QImage(960,620,QImage.Format_RGB32)
    for panels in PAGES:
        streams=[]
        try:
            for key,sec,x,y in panels:
                # Retain the entire miniature and the interacting prop at all times.
                w,h=604,344
                x0=max(0,min(960-w,x-w//2))
                y0=max(66,min(544-h,y-h//2))
                cmd=ff('-ss',sec,'-threads',2,'-i',TEMP/(key+'.mp4'),'-frames:v',LENGTH*FPS,
                       '-filter_threads',1,'-vf',f'crop={w}:{h}:{x0}:{y0},scale=474:270:flags=lanczos',
                       '-pix_fmt','bgr0','-f','rawvideo','-')
                streams.append(sp.Popen(cmd,stdout=sp.PIPE))
            for j in range(LENGTH*FPS):
                board.fill(QColor('#0b111d'))
                with QPainter(board) as p:
                    for n,((key,_,_,_),proc) in enumerate(zip(panels,streams)):
                        pixels=proc.stdout.read(474*270*4)
                        assert len(pixels)==474*270*4,key
                        im=QImage(pixels,474,270,QImage.Format_RGB32)
                        x=3+480*(n%2)
                        y=3+(n//2)*310
                        p.drawImage(x,y,im)
                        label(p,x+14,y+270,385,35,ENTRIES[key],18,'#e1f0ff',True,left)
                        label(p,x+394,y+270,64,35,f'{list(ENTRIES).index(key)+1:02} / 40',
                              14,'#8de5d3',True,right)
                yield board
        finally:
            for proc in streams:
                proc.stdout.close()
                if proc.wait():raise RuntimeError('decode failed')


movie(DEST/'Highlights.mp4',highlights())
sp.run(ff('-i',DEST/'Highlights.mp4','-vf','fps=20,scale=720:-2:flags=lanczos',
          '-c:v','libwebp','-b:v',0,'-q:v',89,'-compression_level',3,'-loop',0,DEST/'Highlights.webp'),check=True)
