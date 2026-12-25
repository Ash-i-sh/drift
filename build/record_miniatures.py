"""Record the README animation from Qt. No intermediate video or chroma subsampling."""
from pathlib import Path
import subprocess, sys
sys.path[:0] = ['app','build']
from film import finish
from record import Stunt

def render():
    target = Path('media/miniatures-hd.webp')
    film = Stunt(size=(560, 350), zoom=2, fps=30, focus=280, backdrop='website/assets/dusk.jpg',
                 themeSync=False, season='Off', updates='Off', claude=False, codex=False)
    film.h.tops = lambda stage: []
    film.h.expression = lambda *args: ''
    film.h.quiet = False
    film.seen = 0
    width, height = (round(v * film.zoom) for v in film.size)
    with subprocess.Popen([
        'ffmpeg', '-v','error','-y','-f','rawvideo','-pix_fmt','bgr0','-s',f'{width}x{height}',
        '-r',str(film.fps),'-i','-','-an','-pix_fmt','bgra','-c:v','libwebp_anim',
        '-compression_level','4','-lossless','1','-quality','92','-loop','0',str(target)
    ], stdin=subprocess.PIPE) as proc:
        film.pipe = proc
        for actor, action in [('iron-man','repulsor'),('batman','cape_glide')]:
            film.h.o['character'] = actor
            film.cast(actor, 11, 88)
            stage = film.stage
            stage.timer.stop()
            film.run(.4)
            if not stage.perform(action):
                raise RuntimeError(action)
            story = stage.script
            film.until(lambda: stage.script is not story,18)
            if stage.script is story:
                raise RuntimeError('Timed out during '+action)
            film.run(.3)
            stage.deleteLater()
            film.stage = None
        proc.stdin.close()
        if proc.wait():
            raise RuntimeError('WebP encoding failed')
        film.pipe = None
    print(target, width, height, film.count, target.stat().st_size, flush=True)
    film.close()

if __name__ == '__main__':
    render()
    finish()
