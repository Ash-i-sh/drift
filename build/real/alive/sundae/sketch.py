"""Pictures without a renderer: every point of every mesh is put into a picture with a depth, shaded by where it faces.
Good enough to judge a movement, and it does not need the graphics card."""
from studio import *
TONE = dict(ice=(1., .62, .73), sauce=(.55, .06, .14), cream=(1., .95, .88), cherry=(.9, .12, .2), stem=(.4, .5, .2), waffle=(.9, .66, .38), crumb=(.7, .45, .2), twine=(1., .9, .75), lid=(.9, .45, .58), mouth=(.25, .08, .14), glint=(1, 1, 1), tongue=(.95, .3, .45), melted=(1., .5, .65), sweat=(.6, .85, 1.), berry=(.9, .1, .2), leaf=(.3, .6, .2), crystals=(.9, .96, 1.), pad=(.25, .28, .42), headphones=(.36, .42, .94))
def take(window, ppu, clear=False):
    x, z, w, h = window; W, H = round(w * ppu), round(h * ppu); depth = np.full(W * H, 1e9); out = np.zeros((W * H, 3)) + (.36, .53, .72)
    for o in bpy.data.objects:
        if o.type != 'MESH' or o.hide_render: continue
        me = o.data; n = len(me.vertices); co = np.empty(n * 3, 'f4'); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3).astype(float); no = np.empty(n * 3, 'f4'); me.vertex_normals.foreach_get('vector', no); no = no.reshape(-1, 3).astype(float); m = np.array(o.matrix_world); name = me.materials[0].name if me.materials else ''
        c = np.array(TONE.get(name.split('.')[0], (.5, .5, .5))); c = np.broadcast_to(c, (n, 3)).copy()
        if name.startswith('sundae eye'): c[:] = np.where(co[:, 1:2] > -.38, 1., .12)
        if name.startswith('lid'): c[co[:, 2] < .14] = (.3, .1, .18)
        for a in ('cav', 'rib', 'frost', 'blush'):
            q = me.attributes.get(a)
            if q: v = np.empty(n, 'f4'); q.data.foreach_get('value', v); v = v[:, None]; c = c * (1 - v) + v * dict(cav=(.85, .35, .5), rib=(.72, .45, .2), frost=(.93, .97, 1.), blush=(1., .3, .5))[a]
        if np.abs(m - np.eye(4)).max() > 1e-6: q = m[:3, :3]; no = no @ np.linalg.inv(q); no /= np.maximum(1e-9, np.linalg.norm(no, axis=1))[:, None]; co = co @ q.T + m[:3, 3]
        if name.startswith('sprinkle'): i = np.empty(len(me.polygons), 'i4'); me.polygons.foreach_get('material_index', i); c = np.array([(1, .85, .3), (.37, .8, .96), (.48, .88, .55), (1, 1, 1), (1, .36, .56), (.7, .55, 1.)])[np.repeat(i[::len(me.polygons) // (n // 196)], 196)[:n]]
        if name.startswith('mouth'): no = -no
        F = len(me.polygons)
        if F:       # faces wider than a pixel are filled with points
            first = np.empty(F, 'i4'); me.polygons.foreach_get('loop_start', first); many = np.empty(F, 'i4'); me.polygons.foreach_get('loop_total', many); vi = np.empty(len(me.loops), 'i4'); me.loops.foreach_get('vertex_index', vi); f = vi[np.stack([first, first + 1, first + 2, first + np.minimum(3, many - 1)], 1)]; f = f[(no[f, 1] < .15).any(1)]; e = co[f][..., (0, 2)]; big = np.maximum(np.ptp(e[..., 0], axis=1), np.ptp(e[..., 1], axis=1)) * ppu; more = []
            for lo, hi, K in ((1.1, 3, 3), (3, 8, 8), (8, 24, 24), (24, 1e9, 60)):
                g = f[(big > lo) & (big <= hi)]
                if not len(g): continue
                a, b = (v.ravel() for v in np.meshgrid(np.linspace(0, 1, K), np.linspace(0, 1, K))); W4 = np.stack([(1 - a) * (1 - b), a * (1 - b), a * b, (1 - a) * b], 1); more.append([np.einsum('kq,fqd->fkd', W4, v[g]).reshape(-1, 3) for v in (co, no, c)])
            if more: co, no, c = (np.concatenate([v] + [m_[i] for m_ in more]) for i, v in enumerate((co, no, c)))
        front = no[:, 1] < .15; co, no, c = co[front], no[front], c[front]; s = np.clip(.42 + .62 * np.clip(no @ (-.38, -.80, .46), 0, 1) + .12 * no[:, 2], 0, 1.1)[:, None]; i = ((co[:, 0] - x + w / 2) * ppu).astype(int); j = ((z + h / 2 - co[:, 2]) * ppu).astype(int)
        for di, dj in ((0, 0), (1, 0), (0, 1)):
            a, b = i + di, j + dj; ok = (a >= 0) & (a < W) & (b >= 0) & (b < H); q = b[ok] * W + a[ok]; y = co[ok, 1] + .02 * (di + dj); order = np.argsort(-y, kind='stable'); q, y, k = q[order], y[order], (c * s)[ok][order]; near = y < depth[q]; q, y, k = q[near], y[near], k[near]; depth[q] = y; out[q] = k
    out = (np.clip(out, 0, 1) * 255).astype('u1').reshape(H, W, 3); return np.dstack([out, (depth < 1e8).reshape(H, W).astype('u1') * 255]) if clear else out
