"""Render the standalone fitting in motion. Run python build/tony/preview.py from the repo root."""
import shutil
import subprocess

import moderngl as gl
import numpy as np

from fitting import OUT
from model import surfaces
from motion import pose, DURATION

FPS = 60
# A fixed orthographic camera leaves room around the fingertips during the wave.
CAMERA = (1256,1570)
STUDIO = """
#version 330
in vec2 point;
out vec4 rgba;
void main() {
    vec2 q = point - vec2(542,617);
    vec3 color = mix(vec3(.458,.529,.58),vec3(.117,.168,.24),smoothstep(0.,1280.,length(q)));
    color += vec3(.045,.051,.06)*exp(-pow(abs(point.y-1463.)/100.,2.));
    float shadow = 0.;
    for (int i=0;i<3;++i) {
        vec2 c = i==0 ? vec2(540,1429) : i==1 ? vec2(383,1426) : vec2(689,1420);
        vec2 radii = i==0 ? vec2(270,34) : vec2(97,11);
        vec2 d = (point-c)/radii;
        shadow += (i==0 ? .3 : .6)*exp(-dot(d,d));
    }
    rgba = vec4(color*(1.-shadow),1.);
}
"""
GROUND = """
#version 330
out vec2 point;
uniform vec2 camera;
void main() {
    vec2 corner = vec2((gl_VertexID<<1)&2,gl_VertexID&2);
    point = vec2(543,720) + camera*(corner-.5);
    gl_Position = vec4(2.*corner-1.,0.,1.);
}
"""
VERTEX = """
#version 330
uniform mat4 bones[8];
uniform vec2 camera;
uniform vec4 bounds;
in vec3 vertex;
in vec2 coord;
in vec4 indices;
in vec4 weights;
out vec3 world;
out vec3 rest;
out vec2 uv;
void main() {
    vec4 xyz = vec4(0);
    for(int i=0;i<4;i++)
        xyz += weights[i] * (bones[int(indices[i])] * vec4(vertex,1));
    world = xyz.xyz;
    rest = vertex;
    uv = (coord-bounds.xy)/bounds.zw;
    gl_Position = vec4(2.*(world.xy-vec2(543,720))/camera,-world.z/900.,1.);
}
"""
LIGHT = """
#version 330
uniform sampler2D garment;
uniform int layer;
uniform vec2 chin;
in vec2 uv;
in vec3 world;
in vec3 rest;
out vec4 rgba;
vec3 normal(vec3 xyz) {
    return normalize(cross(dFdx(xyz),dFdy(xyz)));
}
void main() {
    vec4 base = texture(garment,uv);
    vec3 n = normal(world);
    vec3 light = normalize(vec3(-.62,-.46,.78));
    if(layer==5) {
        vec2 q = vec2((uv.x-143.-.165*(uv.y-555.))/12.,(uv.y-555.)/32.);
        float f = dot(q,q);
        if (f>1.) discard;
        rgba = vec4(mix(vec3(.10,.085,.10),vec3(.47,.49,.55),smoothstep(.48,1.,f)),1.);
        return;
    }
    if (layer>=4) {
        // Sample creases on the palm side only. The back of the hand
        // reads by its knuckles, tendons and the light from above.
        float along = abs(rest.x-543.)-402.;
        float y = rest.y-560.;
        float depth = rest.z-45.;
        float face = smoothstep(-4.,6.,depth);
        vec3 skin = vec3(.693,.458,.374);
        vec3 texel = base.rgb + skin*(1.-base.a);
        vec3 tint = mix(skin,clamp(texel,skin-.24,skin+.19),.14+.55*face);
        float shade = .71+.40*dot(n,light)+.13*n.z;
        float vein = sin(.62*y+.063*along)+.25*sin(.31*y-.23*along);
        tint += vec3(.011,.009,.008)*vein*(1.-face)*smoothstep(9.,38.,along);
        if (layer==7) {
            shade -= .16*smoothstep(71.,88.,along)*exp(-pow(abs(depth)/3.9,2.));
            tint *= 1.-.095*smoothstep(83.,125.,along);
        }
        if (layer==6) shade = mix(1.,shade,smoothstep(26.,58.,along));
        if (layer==7) shade = mix(1.,shade,smoothstep(60.,86.,along));
        if (layer==4) shade = mix(shade,1.,smoothstep(53.,73.,along));
        float cuff = smoothstep(-9.,19.,along+.007*y*y);
        shade *= mix(.58,1.,cuff);
        vec3 specular = vec3(.086,.073,.06)*pow(max(dot(n,normalize(light+vec3(0,0,1))),0.),16.);
        rgba = vec4(tint*shade+specular*cuff,1.);
        return;
    }
    if(base.a<.025) discard;
    float gain = 1.+.19*clamp(dot(n-normal(rest),light),-.95,.95);
    if(layer==0) {
        // Unbunch the heavy folds of the raised sleeve as it hangs.
        float vertical = abs(dFdy(rest.y));
        float fold = smoothstep(314.,390.,rest.y)*(1.-smoothstep(448.,482.,rest.y));
        float ease = .49*fold*(1.-smoothstep(.68,1.05,vertical));
        vec4 soft = textureLod(garment,uv,3.4);
        if (soft.a>.98) base.rgb = mix(base.rgb,soft.rgb,ease);
    }
    if(layer==1) {
        vec2 d = (world.xy-chin)/vec2(50.,25.);
        gain *= 1.-.34*exp(-dot(d,d));
    }
    if(layer==3) {
        float streak = exp(-pow(abs(rest.x-527.+n.x*23.+n.y*28.)/7.,2.));
        base.rgb += vec3(.11,.095,.08)*streak*base.a;
    }
    rgba = vec4(base.rgb*gain,base.a);
}
"""


class Studio:
    def __init__(self,width,height):
        self.width,self.height = width,height
        ctx = self.ctx = gl.create_standalone_context(require=330)
        ctx.enable(gl.BLEND)
        ctx.blend_func = gl.ONE,gl.ONE_MINUS_SRC_ALPHA
        self.frame = ctx.simple_framebuffer((width,height),components=4)
        self.canvas = ctx.simple_framebuffer((width,height),components=4,samples=4)
        self.canvas.use()
        ground = ctx.program(vertex_shader=GROUND,fragment_shader=STUDIO)
        ground['camera'].value = CAMERA
        self.bg = ctx.vertex_array(ground,[])
        program = self.program = ctx.program(vertex_shader=VERTEX,fragment_shader=LIGHT)
        program['camera'].value = CAMERA
        self.layers = []
        for name,(vertices,indices,order),image in surfaces():
            vao = ctx.vertex_array(program,[(ctx.buffer(vertices),'3f 4f 4f 2f','vertex','indices','weights','coord')],
                                   index_buffer=ctx.buffer(indices))
            w,h = image.width(),image.height()
            box = (0,0,w,h)
            tex = ctx.texture((w,h),4,image.constBits())
            tex.build_mipmaps()
            tex.filter = gl.LINEAR_MIPMAP_LINEAR,gl.LINEAR
            tex.repeat_x = tex.repeat_y = False
            self.layers.append((name,order,vao,tex,box))

    def render(self,t,include=None,head_pose=None):
        # A selected set of layers bakes one transparent, articulated part.
        self.canvas.clear()
        if include is None:
            self.bg.render(vertices=3)
        matrices = pose(t)
        if head_pose is not None:
            matrices['head'] = head_pose
        chin = matrices['head']@np.array([523,243,46,1.])
        self.program['chin'].value = tuple(chin[:2])
        palette = np.zeros((8,4,4),'f')
        for name,order,vao,tex,box in self.layers:
            if include is not None and not include(name,order):
                continue
            if name == 'palm':
                self.ctx.enable(gl.DEPTH_TEST)
            elif name == 'arm':
                self.ctx.disable(gl.DEPTH_TEST)
            self.program['bounds'].value = box
            self.program['layer'].value = ('arm','torso','head','glasses','palm','opening','thumb','digit').index(name)
            for i,key in enumerate(order):
                palette[i] = matrices[key].T
            self.program['bones'].write(palette)
            tex.use(0)
            vao.render()
            if include is None and name in ('head','glasses'):
                self.ctx.copy_framebuffer(self.frame,self.canvas)
                yield self.frame.read(components=4)
        if include is not None:
            self.ctx.disable(gl.DEPTH_TEST)
            self.ctx.copy_framebuffer(self.frame,self.canvas)
            yield self.frame.read(components=4)


def encoder():
    try:
        from imageio_ffmpeg import get_ffmpeg_exe
        return get_ffmpeg_exe()
    except ImportError:
        if ffmpeg := shutil.which('ffmpeg'):
            return ffmpeg
        raise RuntimeError("Install imageio-ffmpeg or put ffmpeg on PATH") from None


def movies():
    # Export one performance. Snapshot the stage before and after drawing
    # the frames of the sunglasses, so the two takes stay in perfect sync.
    width,height = 960,1200
    studio = Studio(width,height)
    pair = np.empty((height,2*width,4),dtype=np.uint8)
    filters = (f'[0:v]format=yuv420p,split=3[duo][a][b];'
               f'[a]crop={width}:{height}:0:0[plain];'
               f'[b]crop={width}:{height}:{width}:0[shades]')
    command = [encoder(),'-y','-loglevel','error','-f','rawvideo','-pix_fmt','rgba',
               '-s',f'{2*width}x{height}','-r',str(FPS),'-i','-','-filter_complex',filters]
    for stream,name in [('duo','Tony-comparison'),('plain','Tony'),('shades','Tony-Aviators')]:
        command += ['-map',f'[{stream}]','-an','-c:v','libx264','-preset','veryfast',
                    '-crf','15','-threads','3','-movflags','+faststart',str(OUT/(name+'.mp4'))]
    OUT.mkdir(parents=True,exist_ok=True)
    with subprocess.Popen(command,stdin=subprocess.PIPE) as process:
        with process.stdin:
            for i in range(DURATION*FPS):
                for half,rgba in enumerate(studio.render(i/FPS)):
                    pair[:,half*width:(half+1)*width] = np.frombuffer(
                        rgba,dtype=np.uint8).reshape(height,width,4)
                process.stdin.write(pair)
        if process.wait():
            raise subprocess.CalledProcessError(process.returncode,command)


if __name__=='__main__':
    movies()
