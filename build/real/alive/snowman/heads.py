"""The face for the notch: with the hat, without it, the carrot by itself, and the headphones."""
from stuff import *
import json


def head_(self, OUT):
    self.pose('hang', 0.); PPU = 26; doc = {}; k = self.skin; only = os.environ.get('ONLY', '').split()
    def snap(name, box):
        if only and name not in only: return
        left, top = frame(*box, PPU); shoot(os.path.join(OUT, name + '.png'), 160); doc[name] = dict(left=left - 0., top=top + HH, ppu=PPU)
    body = k.rest[:, 2] < 12.55
    def still(lid): self.table['still'] = {'fn': lambda t: dict(yaw=(10, 0, 0), lid=lid, nose='off', swing=0., look=(6, 0)), 'kind': 'floor', 'sim': dict(T=1., s=[lambda t: 0.] * 3, l=[lambda t: 0.] * 3, arm={s: (lambda t: V(0, 0, 0)) for s in SIDES}, pom=lambda t: V(.0, 0, 0), nose=lambda t: V(0, 0, 0), c=[lambda t: V(0, 0)] * 3)}; self.pose('still', 0.); self.push(); self.hole.o.hide_render = True; [setattr(o, 'hide_render', True) for a in self.arms.values() for o in [t.o for t in a.all]]; [setattr(b, 'hide_render', True) for b, _ in self.buttons]
    # The head alone: everything below the neck is taken away, and the neck is closed by the round of the head itself.
    co = k.rest; f = k.faces; keep = (co[f][:, :, 2] > 13.62).all(1); face = mesh('face alone', co, f[keep], k.o.data.materials[0]); paint(face, 'rest', co, 'FLOAT_VECTOR'); paint(face, 'hollow', self.hollow * (co[:, 2] > 14.2)); paint(face, 'wet', np.zeros(len(co))); at_ = (self.gs[0], self.gs[1]); g = np.einsum('ijk,ij->ik', co[self.gs[0]], self.gs[1])[:, 2] > 13.6; chin = ellipsoids('chin', [((0, 0, HH), (RH * .985, RH * .95 * .985, 3.95 * .985))], snow('chin snow', rest=False), voxel=.10, smooth=2); q_ = rng(5).normal(size=(9000, 3)); q_ /= np.linalg.norm(q_, axis=1)[:, None]; q_ = q_ * V(RH, RH * .95, 3.95) * .98; q_ = q_[(q_[:, 2] < -2.55)]; beard = Dots('chin grains', len(q_), snow('chin grain', rest=False, soft=False)); br = .03 + .07 * rng(6).random(len(q_)) ** 3
    for shut in (0, 1):
        for hat in (1, 0):
            name = ('head' if hat else 'head-bare') + ('-shut' if shut else ''); still(1. if shut else 0.); self.hat.show(bool(hat)); k.o.hide_render = True; move(face, k.now); M = self.m['head']; chin.matrix_world = matrix(M.at - M.turn @ M.middle, M.turn); beard.pose(M.at + q_ @ M.turn.T, br); r = np.where(g & ~(self.under & bool(hat)), self.gr, 0); self.grain.pose(k.place(self.gs, self.gl)[0], r); fl = np.einsum('ijk,ij->ik', co[self.fs[0]], self.fs[1])[:, 2] > 13.6; self.flakes.pose(k.place(self.fs, .05)[0], self.fr * fl * 1.); snap(name, (0, HH + 2.4, 15, 17))
    still(0.); self.hat.show(False); k.o.hide_render = True; face.hide_render = chin.hide_render = True; self.grain.o.hide_render = self.flakes.o.hide_render = True
    for o in bpy.data.objects:
        if o.type in ('MESH', 'CURVES', 'POINTCLOUD') and o is not self.carrot.o: o.hide_render = True
    self.carrot.o.hide_render = False; self.carrot.pose([V(-.5, 0, HH), V(2.2, -.9, HH + .1), V(4.9, -1.7, HH - .1)]); self.carrot.push(); snap('nose', (2.2, HH, 10, 6))
    for q in (self.hat.objs, [face, chin, beard.o]):
        for o in q: o.hide_render = False; o.is_holdout = True
    self.carrot.o.hide_render = True; still(0.); k.o.hide_render = True; self.hat.show(True); self.carrot.o.hide_render = True; [setattr(o, 'hide_render', True) for e in self.eyes.values() for o in e.all]; [setattr(b, 'hide_render', True) for b in self.bits]; self.phones.pose(self.m['head']); self.carrot.pose([V(.9, -6., HH - .6), V(3.6, -6.9, HH - .5), V(6.3, -7.7, HH - .7)]); self.carrot.push(); self.carrot.o.hide_render = False; self.carrot.o.is_holdout = True; snap('headphones', (0, HH + 1., 18, 18)); old = os.path.join(OUT, 'heads.json')
    if only and os.path.exists(old): doc = {**json.load(open(old)), **doc}
    json.dump(doc, open(old, 'w'))
