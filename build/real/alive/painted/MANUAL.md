# Moving a painted character

You have a character in a few painted poses and want it to live. This tool cuts the paintings into layers, bends them on a skeleton with smooth weights, and lets everything loose (hair, cloth, straps) swing behind with mass. Every row is computed as whole pictures. The face is never redrawn.

Use paintings you made yourself or may use. How Drift shows the result is in the [guide for living characters](../../../../characters/LIVING_CHARACTERS.md).

You need Python 3.12 with `numpy` and `Pillow` (`python -m pip install -r build/real/alive/requirements.txt`). The film also needs `ffmpeg` and Drift's own Python in `toolchain`, or `PySide6`.

**Start with Lupe.** Her folder [lupe](lupe) holds her sixteen paintings, how they are cut (`lupe.json`) and how she moves (`moves.py`). From the project folder:

```
python build/real/alive/painted/try.py build/real/alive/painted/lupe/lupe.json lupe.png still zoom=8 cols=6 climb:0,6,12 act-twirl:0,9,20
```

Open `lupe.png`. Then change a number in her `moves.py` and do it again. For a character of your own, make a folder like hers: `parts` with the paintings and a `parts.json` that says where each lies, `character.json`, and the description.

```
ME/me.json        the description: which paintings, joints, strokes, loose parts
ME/moves.py       your moves, actions and props (optional)
ME/cut/           made by the tool, can stay
ME/out/           the computed rows
ME/characters/me/ the finished folder
T                 below stands for build/real/alive/painted
```

| step | command |
|---|---|
| look at the cut | `python T/cut.py ME/me.json ME/look hang 4` (painting names, then the zoom) |
| find slips in moves.py, 2 seconds | `python T/dry.py ME/me.json` |
| see the bones only, seconds | `python T/stick.py ME/me.json ME/look/s.png act-x eat` |
| single pictures without swinging, seconds | `python T/try.py ME/me.json ME/look/a.png still zoom=8 cols=8 climb:0,6,12,18 act-x:0,9,20` |
| look at some pictures | `python T/try.py ME/me.json ME/look/a.png zoom=5 cols=12 climb:*2 eat:*3 act-x` (`:*2` every second, `:0-12`, `:0,4,8`; `real` adds desktop size on light and dark) |
| compute rows | `python T/build.py ME/me.json ME/out` (all) or `... ME/out eat act-x` (only these) and `--half` for a draft |
| finish | `python T/pack.py ME/me.json ME/out ME/characters/me` |
| check only | `python T/pack.py ME/me.json ME/out ME/characters/me --check` |
| film, sheet | `python T/show.py film ME/characters/me` and `python T/show.py sheet ME/characters/me` |
| moments of the film | `python T/show.py film ME/characters/me ME/look still 3 9.5` |

Measured on a full computer: all rows of Lupe (678 pictures) 2 minutes, 200 pictures between the poses of timed scenes 11 minutes, sheet 1 minute.

First `stick`, `dry` and `try ... still` until the poses are right, then compute the rows. The cut of a painting is kept: only a changed painting is cut again (10 to 20 seconds each).

## 1. The description

Lengths in a painting are its pixels. Units are body units: soles at y = 9.4 (`foot`; 10 for packs with timed scenes, found by itself), y runs down.

Top: `id`, `source` (folder with parts.json and the paintings; relative to the description is fine), `paintings`, `rope` (`grip` in units; left out, it is taken from parts.json), `lids_from` (painting with shut eyes), `tall` (units; left out, from the idle painting: every common move is sized by it), `roles`, `props`, `food`, `pad`, `pen`, `walk`, `rows`, `face`: "still" (nothing in the face moves by itself, for masks), `upright`, `notch`: "drawn" if the notch must not show the painted face, `also`: {"second-name": "row"}.

One painting (all optional except `joints`, `order`, `strokes`):

| key | what |
|---|---|
| `picture`, `scale`, `shift`, `grip` | file if the name differs; size against the others (grows from the soles); moved by units; the middle of the fist on the rope |
| `looks`: "left" | he looks to the left in this painting. Rope rows are worked out looking left, floor rows looking right; the tool takes the mirror image where it must. `"twin": false` forbids that |
| `order` | layers from back to front: `body`, `head`, `arm.n`, `arm.f`, `leg.n`, `leg.f`, `over` (a collar over the arm), or names of your own (`hair`, `cape`). n is near, f is far |
| `joints` | `root waist chest neck head crown`, `sh el wr ha .n/.f`, `hip kn an to .n/.f`. A limb without joints cannot move |
| `strokes`, `areas`, `crumbs` | lines that surely belong to a layer; polygons that surely do; layers that may be in several pieces |
| `extend` `fill` `share` `feather` `stamp` `paint` `retouch` `trim` `erase` | hidden parts: run a limb on under the sleeve; polygon to fill from the painting; pixels both layers have; a soft edge; a part from another of his paintings; a strip in the colour of a named spot; smooth over; cut off a layer; cut off everything |
| `chains` | {"name": {"pts": [...], "kind": "ribbon", "at": "head", "layer": "hair"}}. at: `hips belly ribs neck head upper.n fore.n hand.n thigh.n shin.n foot.n` |
| `skirt`, `cloths` | {"top": [a, b], "hem": [5 points], "rows": 3, "kind": "coat", "at": "ribs"}: a row of chains |
| `pieces` | stiff parts with a pivot: {"jaw": {"pivot": [x,y], "tip": [x,y], "at": "head", "layer": "body", "radius": 1.2}}. In the layer `body` it bends with what is round it (a brim that tips, a jaw that drops). A hat that comes off the head needs a layer of its own, with `fill` for the hair under it |
| `kinds`, `bones`, `radius`, `depth`, `ties` | another swing for a kind; which bones move a layer; how far a bone reaches; how much a layer goes with a turning head (-.5 for hair behind it); a layer that goes stiffly with one bone |
| `eyes` `iris` `mouth` `dome` | ellipses [x, y, rx, ry, angle]; [x, y, r]; the two corners; the round of the head [x, y, rx, ry] |
| `lid` | no painting has shut eyes: {"from": polygon of skin, "lash": [r,g,b], "width": .16} |
| `lend` | {"arm.n": "other-painting"}: this layer always comes from there |
| `back` | for a full turn: {"head": [{"poly": face, "from": hair}], "body": [...]} |

Kinds: ribbon earring bun sash skirt cape hair coat sleeve strap scarf beard braid hat jaw ear blade stiff bag brim curls.

`roles` says which painting a common move uses. Without it: rope is `give`, floor `idle`, and `climb`, `pull`, `cheer`, `offer`, `act`, `react`, `step` mean paintings of that name; a missing one becomes the rope or the floor painting. Arms: `arm.low arm.half arm.up arm.tuck arm.cheer`, legs of the walk: `walk.n walk.f`, mouths: `mouth.wide mouth.smile mouth.rest mouth.shut`. The smallest useful set: {"roles": {"rope": "hang", "floor": "idle", "step": "idle", "cheer": "idle", "offer": "idle", "act": "idle", "react": "idle", "pull": "hang"}}.

`climb` in a painting: {"top": -2.6, "low": 13, "hand": "painting with a fist", "fist": "f", "elbow": -1}. Both hands pull in turn; elbow -1 is down and away from the rope (right for nearly everybody), 1 up and across the face. Best with a painting that looks at the rope (`"twin": false` when only the mirrored one would).
`walk`: {"rounds": 1, "floor": .5, "lean": 1, "bob": 1, "arms": 1, "lift": 1, "hipx": [near, far]}. Short legs: rounds 2.
`sole` in the painting of the walk: {"leg.n": [[heel x, y], [ball x, y]], "leg.f": [...]}, the points that touch the ground. Without it they are guessed from the joints, and a sandal or a boot may go into the floor (pack.py says so).

## 2. moves.py

```python
from moves import *
import moves as common
from clay import Clay

def eat(A, t):                      # t runs from 0 to 1 over the row
    J, ex = common.eat(A, t)        # a common move, changed
    ex['head'] = ...
    return J, ex

ROWS  = {'eat': row('rope', eat, 40, 12, rope=True),        # painting or role, move, pictures, pictures a second
         'act-flex': row('floor', flex, 40, 16, loop=3),    # 1 loop, 0 end to end, 2 once from a fall, 3 an action that starts and ends at rest
         'pose-sneak': None}                                # leaves a row out
ACTS  = {'act-flex': dict(title='Flex', place='floor', times=1)}
SIGNED = ['music']      # only if your own music row shows notes already: Drift then leaves its own out
PROPS = {'bread': bread}            # functions that give Clay(...).done(pivot)
CYCLE = 12.258                      # units of rope in one round of climb
ALSO  = {'cook': 'act-cook'}        # the same pictures under a second name, a word of a story
```

A move gives the joints J and ex, what else happens. Start with `rope(A, ...)` or `stand(A, ...)`: angles in degrees, lengths in units.

- both: `chest neck head breath shrug yaw nod twist spin flare gaze=(x,y) lids=0/.5/1 or (near,far) mouth='painting' wind=degrees or {chain: degrees}`
- `rope`: `lean rise side hip legs=(n,f) knees=(n,f) tuck=(n,f)`; the fist stays where it is
- `stand`: `shift sink hip lean feet=(heel n, heel f) hold=('f',)`; the soles stay
- arms: `near_arm(A,J,ex,up,fore,hand)` (free arm on the rope), `arm(A,J,ex,'n',(up,fore,hand))`: 0 down, 90 ahead, 180 up, whichever way he looks. `hand_to(A,J,'n',point,hand_direction,bend='down')` puts a palm on a point (bend: where the elbow goes, down up back ahead), `arms(A,J,(..),(..))` turns the arms of the painting a little
- time: `keys([(0,0.),(.3,1.,'back'),(1,0.)],t)`, `acting([(0,dict(...)),(.2,dict(...),'out')],t)` (hips first, head and hands late), `ease bump shake blink pop sin cos`. How: soft out in back spring lin hold
- `A.ahead` is +1 or -1, the side he looks to; `A.chin`: a head turned by +10*A.chin sinks its chin; `A.k` his size against 32 units; `A.free`, `A.holds` the hands on the rope; `mouth_at(A,J,ex)`

In ex: `hide=[layers]`, `order=[...]` other order of layers, `use={'arm.n': 'painting'}` or `('painting','arm.f',joints)`, `pieces={'jaw': 12}` or `{'hat': dict(turn=8,x=0,y=-2)}`, `wide={'arm.n': 1.3}`, `rubber={'arm.n': (amp, waves, phase)}` (a long arm hangs through or whips; stretch with `hand_to(..., stretch=6)`: it keeps its width, up to about three arm lengths), `turn turn_head turn_low turn_blur=(body, head)` (degrees; needs `back`; a full turn like Lupe's act-twirl: eight to twelve pictures, blur .8 of what goes by in one picture, the head last away and first back), `squash=(k, x, y)`, `smear=(dx, dy, strength)` a trail for one or two fast pictures.

**Another whole painting in the middle:** `B = A.on(A.role('act')); J, ex = stand(B, ...); ex['painting'] = 'act'`. Work with B, not A. `B.like(J)` gives B the pose J of A. Change on the fastest picture only, with the same place of hips and head; loose parts go on swinging. No fade is made, so there is no ghost.

## 3. Things and effects

`thing(ex, z, 'bun', hand='n', ...)`. z: `back`, `under:arm.n`, `over:body`, `front`. Where: `hand='n'` (turns with the hand; `grip` 0 wrist to 1 fingers; `level=True` keeps it upright), `on='head'` with `point=[x,y]` of the painting (worn), or `at=(x,y)` (free). More: `off=(x,y) angle size flip squash alpha shade light=((r,g,b),.3)`, `dangle=(beats a second, damping)` swings by itself. Appear with `size=pop(t, .2, .8)`. Change the picture by giving another name. Two hands on one thing: `in_both(A,J,ex,'front','book',at,angle,hands=((-2.9,0),(2.9,0)),point=(100,100))`.

There are: bun apple cookie (with -1, -2 bitten) cup bowl book book-shut pad pencil brush pan pan-empty map coin weight flask wrench letter (pantry.py). From his own paintings: `"props": {"cap": {"picture": "hang", "poly": [...], "tall": 5, "pivot": [x,y]}}`. Own general things: Clay (see pantry.py, 3 lines each).

`effect(ex, z, fx.steam, at=(x,y), t=t)`: steam dust burst sparks petals crumbs notes rain (hearts, stars, coins, bubbles) flame water splash lightning frost snow flash glint speed ring shock glow stroke shape. Each has a seed and a time from 0 to 1; see fx.py for the few numbers of each. Glow alone is not seen on a light desktop: give bright things a shape.

## 4. pack.py

Takes the new rows and acts; for a pack with timed scenes also ALL old pictures, "clips", "sheets", old rows and points, unchanged; writes "face": "painted" and `bodyVersion` = version + 1; then makes painted ways between the pictures of the timed scenes (ways.py, 192 px tall), the commonest cuts first and only as many as fit. `"ways": {"skip": ["frame-01>frame-46"], "one": [...]}` in the description leaves out or halves single ones; `--ways 0` none. It checks names, files, grip and fist, soles, begin and end of the acts, 700 pictures, 30 million pixels, 18 MB, 400 KB a picture. WRONG has to be repaired, "look at" has to be looked at.

How many pictures: 700 minus the old ones. A pack with timed scenes gets smaller common rows by itself (hang 36, eat 32, idle 36, ...); all common rows are then about 460 pictures. An own action of 40 to 48 pictures is long enough. What is left over becomes ways.

Too big? Fewer pictures in quiet rows (nap, worried), `"ppu": 7` in the description, `--ways 1`.

## 5. What goes wrong

- **A limb takes pieces of the body along, or leaves some behind.** Look at the cut. Add a stroke or an `areas` patch on the layer that lost them.
- **A hole or a hard edge where the arm was.** `fill` on the body for the hole, `extend` or `share` on the arm for the shoulder, `over` for a collar.
- **Paper doll.** Move hips, chest and head too; do not only turn an arm. Let the hand come last (`acting`, or a lag in `sin(t, .2)`).
- **Timid.** At 120 px a turn of 5 degrees is not seen. Head 8 to 15, chest 6 to 10, legs 15 to 30, a hand by half a body.
- **Rubber neck.** Keep neck + head under about 22 degrees and yaw, nod within 1.
- **The arm looks wrong when raised.** It is painted for one bend: lend the arm of a painting where it is raised (`near_arm(..., 'arm.up')` or `use`).
- **An act does not end at rest.** Give loop=3 and let every value come back to what hang or idle has at t = 0.
- **Cut off at the edge** is printed by build.py. Corners stay within 30 units of the middle.
- **A faint veil round the figure** is taken off by itself (alpha below 3).
- **Elbow or knee on the wrong side, a forearm across the mouth.** `bend='down'` in `hand_to`, `"elbow"` in climb.
- **A hand in front of the eyes** in a wave or a cheer: larger angles away from the head (upper arm 80 to 110, forearm 130 to 150), or the other painting's arm.
- **Scraps of hem or sleeve on a leg or an arm** show as soon as the skirt lifts: `trim` them off, `paint` what is left in the colour below.
- **A dotted outline** where a piece was cut through the middle of something: the stroke ends too near the border; move the border with `areas` to where the colours change.
- **Two processes, one folder:** never run build.py twice into the same out folder.
