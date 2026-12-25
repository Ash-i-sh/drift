"""Twelve companion stories for the website and the README, four at a time. python build/record_stories.py [proof]"""
import os,sys,random,subprocess
from pathlib import Path
os.environ['QT_QPA_PLATFORM']='offscreen'
sys.path.insert(0,str(Path(__file__).resolve().parent))
from record_cast import *
# Who, which story and the second it starts at. Each page is one button below the film.
PAGES=((('batman','festival',.9),('echo','festival',.9),('pinch','festival',.9),('snowman','festival',.9)),
       (('spider-man-stark','encounter',.9),('wisp','encounter',.9),('thanos','encounter',.9),('gloop','festival',.9)),
       (('sundae','playtime',.9),('fern','playtime',.9),('moko','festival',.9),('lupe','playtime',.9)))
WIDE,HIGH,LONG,OUT=1100,684,4,ROOT/'website/assets/cast'
def page(app,row):
    random.seed(11);panels=[]
    for who,key,start in row:
        panel=Panel(app,Character(ROOT/'characters'/who),key)
        for _ in range(round(start*FPS)):panel.step()
        panels.append(panel)
    return panels
def draw(panels):
    im=QImage(WIDE,HIGH,QImage.Format_RGB32);im.fill(QColor('#0b111d'));p=QPainter(im);p.setRenderHints(QPainter.Antialiasing|QPainter.SmoothPixmapTransform)
    for j,a in enumerate(panels):
        s=a.t.stage;w,h=538,296;p.save();p.translate(8+546*(j%2),8+338*(j//2));p.save();clip=QPainterPath();clip.addRoundedRect(QRectF(0,0,w,h),14,14);p.setClipPath(clip,Qt.IntersectClip);k=w/619;p.scale(k,k)
        p.drawImage(0,0,a.bg);p.fillRect(QRectF(0,318,619,30),QColor('#121c2c'));p.translate(309.5,298);p.scale(a.cam,a.cam);p.translate(-a.cx,-a.cy);line(p,-80,s.floor,590,s.floor,'#4b6889',.7);s.paint(p);p.restore()
        label(p,10,h+2,300,34,a.name,17,'#f0f6ff',True,LEFT);label(p,w-250,h+2,240,34,a.title,14,a.colour,True,RIGHT);p.restore()
    p.end();return im
if __name__=='__main__':
    app=QApplication([]);fonts(app)
    if 'proof' in sys.argv:
        sheet=QImage(WIDE*2,HIGH*3//1,QImage.Format_RGB32);q=QPainter(sheet);q.setRenderHint(QPainter.SmoothPixmapTransform)
        for n,row in enumerate(PAGES):
            panels=page(app,row)
            for m in range(4):
                q.drawImage(QRectF(m*WIDE/2,n*HIGH/2,WIDE/2-4,HIGH/2-4),draw(panels))
                for _ in range(round(LONG*FPS/4)):
                    for a in panels:a.step()
        q.end();sheet.copy(0,0,WIDE*2,HIGH*3//2).save(sys.argv[-1],quality=88);os._exit(0)
    film=OUT/'stories.mp4';pipe=subprocess.Popen(ff('-f','rawvideo','-pix_fmt','bgr0','-s',f'{WIDE}x{HIGH}','-r',FPS,'-i','-','-an','-vf','scale=out_color_matrix=bt709:out_range=tv,format=yuv420p','-c:v','libx264','-preset','slow','-crf',21,'-g',240,'-color_primaries','bt709','-color_trc','bt709','-colorspace','bt709','-movflags','+faststart',film),stdin=subprocess.PIPE)
    for n,row in enumerate(PAGES):
        panels=page(app,row)
        for f in range(LONG*FPS):
            im=draw(panels);pipe.stdin.write(im.constBits())
            if n==0 and f==LONG*FPS//2:im.save(str(OUT/'stories-poster.webp'),quality=88)
            for a in panels:a.step()
    pipe.stdin.close();assert pipe.wait()==0;print(film.name,LONG*len(PAGES),'s',film.stat().st_size//1024,'KB')
    subprocess.run(ff('-i',film,'-vf','fps=20,scale=820:-2:flags=lanczos','-c:v','libwebp_anim','-q:v',80,'-compression_level',4,'-loop',0,OUT/'stories.webp'),check=True);print('stories.webp',(OUT/'stories.webp').stat().st_size//1024,'KB');sys.stdout.flush();os._exit(0)
