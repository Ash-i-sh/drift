"""Makes the moving pictures of README.md from the recorded clips. Needs ffmpeg and Pillow.

    python build/media.py"""
import subprocess,json
from pathlib import Path
from PIL import Image,ImageDraw
A=Path('website/assets');M=Path('media');M.mkdir(exist_ok=True)
for name,clip,fps,wide,quality in (('notch',Path('dist/notch.mp4'),24,960,72),('second-notch',Path('dist/second-notch.mp4'),24,960,78),('themes',A/'year.mp4',15,720,50),('moko',A/'cast/moko.mp4',20,720,62)):
    if clip.exists():subprocess.run(['ffmpeg','-v','error','-y','-i',str(clip),'-vf',f'fps={fps},scale={wide}:-2:flags=lanczos','-c:v','libwebp','-q:v',str(quality),'-compression_level','6','-loop','0','-an',str(M/f'{name}.webp')],check=True)
text=Path('website/looks.js').read_text('utf8');cast=json.loads(text[text.index('{'):text.rindex('}')+1])['cast']
W,H,z=1760,470,.86;wall=Image.open(A/'dusk.jpg').convert('RGB');wall=wall.resize((W,round(wall.height*W/wall.width)));im=wall.crop((0,40,W,40+H)).convert('RGBA');d=ImageDraw.Draw(im)
for n,a in enumerate(cast):
    x=W/len(cast)*(n+.5);y=(120,86,140,100)[n%4];p=Image.open(A/f"cast/{a['id']}.webp").convert('RGBA');p=p.resize((round(p.width*z),round(p.height*z)),Image.LANCZOS)
    d.line([(x,0),(x,y+4)],fill=a['line'],width=5);im.alpha_composite(p,(round(x-160*z),round(y-120*z)))
im.convert('RGB').save(M/'characters.jpg',quality=90)
