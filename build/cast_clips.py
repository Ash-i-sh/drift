"""Quick overview and a contact sheet of all live notch portraits."""
import sys,subprocess as sp,math
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from record_cast import (TEMP,ROOT,ORDER,SLOTS,LEFT,RIGHT,Qt,QApplication,QImage,
                 QColor,QPainter,QRectF,portrait,Character,tile,label,fonts,profile,ff)

app=QApplication([])
fonts(app)
out=Path(sys.argv[1])
actors={k:Character(ROOT/'characters'/k) for k in ORDER}


def movie(name,frames,w,h,hz):
    cmd=ff('-f','rawvideo','-pix_fmt','bgr0','-s',f'{w}x{h}','-r',hz,'-i','-',
           '-an','-vf','scale=out_color_matrix=bt709:out_range=tv,format=yuv420p','-c:v','libx264',
           '-preset','veryfast','-threads',4,'-g',hz,'-crf',15,'-colorspace','bt709',
           '-color_primaries','bt709','-color_trc','bt709','-movflags','+faststart',out/(name+'.mp4'))
    proc=sp.Popen(cmd,stdin=sp.PIPE)
    try:
        for im in frames:
            proc.stdin.write(im.constBits())
    finally:
        proc.stdin.close()
        if proc.wait():raise RuntimeError(name)


def highlights():
    groups=[
        [('monica-geller',0),('batman',3),('pam-beesly',3),('wisp',1)],
        [('r2-d2',3),('phoebe-buffay',0),('marty-mcfly',2),('dwight-schrute',3)],
        [('ross-geller',1),('moko',3),('walter-white',0),('michael-scott',3)],
    ]
    board=QImage(1100,684,QImage.Format_RGB32)
    for group in groups:
        streams=[]
        try:
            for key,j in group:
                x=14+632*(j%2)
                y=82+370*(j//2)
                cmd=ff('-ss',1.25,'-threads',2,'-i',TEMP/(key+'.mp4'),'-frames:v',240,
                       '-filter_threads',1,'-vf',f'crop=620:318:{x}:{y},scale=536:276:flags=lanczos',
                       '-pix_fmt','bgr0','-f','rawvideo','-')
                streams.append(sp.Popen(cmd,stdout=sp.PIPE))
            for _ in range(240):
                board.fill(QColor('#0c1321'))
                with QPainter(board) as p:
                    for n,((key,j),stream) in enumerate(zip(group,streams)):
                        pix=stream.stdout.read(536*276*4)
                        assert len(pix)==536*276*4
                        photo=QImage(pix,536,276,QImage.Format_RGB32)
                        x=8+548*(n%2)
                        y=8+342*(n//2)
                        p.drawImage(x,y,photo)
                        _,colour,scenes=profile(key)
                        label(p,x+12,y+276,300,54,actors[key].name,22,'#f0f6ff',True,LEFT)
                        label(p,x+196,y+276,328,54,scenes[j],18,colour,True,RIGHT)
                yield board
        finally:
            for stream in streams:
                stream.stdout.close()
                if stream.wait():raise RuntimeError('clip decoder')


def portraits():
    groups=[('Look around',''),('Now playing','music'),('At work','code'),('In a call','calls'),
            ('Dozing off','nap'),('Winter wardrobe','holiday'),('Signature details','craft')]
    im=QImage(1344,870,QImage.Format_RGB32)
    for page,(title,kind) in enumerate(groups):
        for j in range(90):
            t=j/30+.2
            im.fill(QColor('#0d1321'))
            with QPainter(im) as p:
                p.setRenderHint(QPainter.Antialiasing)
                label(p,25,0,270,75,'DRIFT    /    PORTRAITS',18,'#7fe4d8',True,LEFT)
                label(p,410,0,524,75,title,25,'#edf4ff',True)
                label(p,1080,0,239,75,f'{page+1:02} / 07',18,'#97acc9',True,RIGHT)
                for i,k in enumerate(ORDER):
                    a=actors[k]
                    x=20+187*(i%7)
                    y=77+(i//7)*196
                    tile(p,x,y,178,184,14,'#172238','#26334d')
                    phase=t+i*.17
                    what='weld' if k=='iron-man' and kind=='craft' else kind
                    portrait(p,a,x+89,y+116,6.24,phase*4,math.sin(t*2.37+.38*i),[what],phase,1,None,
                              {'suit_pitch':.79*math.cos(t*2.4+i*.76)})
                    label(p,x,y+140,178,26,a.name,16,'#cfdfef',True)
            if j==27:im.save(str(TEMP/('head-'+str(page)+'.png')))
            yield im


if __name__=='__main__':
    if 'heads' not in sys.argv:
        movie('Highlights',highlights(),1100,684,60)
        sp.run(ff('-i',out/'Highlights.mp4','-vf','fps=18,scale=738:-2:flags=lanczos',
                '-c:v','libwebp','-b:v',0,'-q:v',88,'-compression_level',3,
                '-loop',0,out/'Highlights.webp'),check=True)
    if 'clips' not in sys.argv:
        movie('Portraits',portraits(),1344,870,30)
