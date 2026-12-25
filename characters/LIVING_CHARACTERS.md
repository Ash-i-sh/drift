# Make a character that feels alive

This is how the realistic characters in Drift are made: the tools, the steps, the physics and the mistakes we made so you do not have to. Follow it from top to bottom and you end with a character that hangs from the notch, climbs, walks, sleeps, dances and does something only it would do.

Everything here is in the repository. The file format is in [README.md](README.md#one-body), and a pixel character without any 3D is explained [there too](README.md#add-one).

1. [What makes a character look alive](#what-makes-a-character-look-alive)
2. [Choose your way](#choose-your-way)
3. [What you need](#what-you-need)
4. [Your first character in five commands](#your-first-character-in-five-commands)
5. [The body](#the-body)
6. [Skin, fur, eyes and light](#skin-fur-eyes-and-light)
7. [The moves](#the-moves)
8. [The physics](#the-physics)
9. [Something only your character does](#something-only-your-character-does)
10. [Bring painted pictures to life](#bring-painted-pictures-to-life)
11. [Look at it properly](#look-at-it-properly)
12. [Pack it, try it, share it](#pack-it-try-it-share-it)
13. [What goes wrong](#what-goes-wrong)
14. [Where everything is](#where-everything-is)

## What makes a character look alive

Our first realistic characters were made of parts: a head, a body, two arms, each a good picture. They looked wrong at once, because every part moved on its own. These seven rules came out of that.

1. **One skin.** The whole body is one surface. Arms grow out of it and pull it along when they move. Nothing is pinned on.
2. **Whole pictures.** Every picture shows the complete character. Drift never turns a single arm. It only chooses which picture comes next.
3. **Movement starts in the body.** Hips or belly first, then chest, head, arms, and ears, hair and cloth last.
4. **Loose things are late.** An ear follows the head a tenth of a second later, goes a little too far and swings back.
5. **It has weight.** It sinks before it jumps, gives way when it lands and needs a moment to settle.
6. **It is never frozen.** It breathes, blinks and looks somewhere, even when nothing happens.
7. **It does things its own way.** Ten characters can eat. Only one of them throws the berry up and catches it.

A character on the desktop is about 120 pixels tall. Movement has to be bigger than you think: a head that turns 5 degrees is not seen, 15 is. Detail you cannot see at that size is wasted work.

## Choose your way

| You have | Way | Tools |
| --- | --- | --- |
| An idea, or a drawing of your own | Build it in Blender as one body | `build/real/alive`, from [here](#your-first-character-in-five-commands) on |
| Finished paintings of your own character in several poses | Bend the paintings on a skeleton | [Bring painted pictures to life](#bring-painted-pictures-to-life) |
| Pictures of timed scenes that look jumpy | Let the computer paint the pictures in between | `build/real/alive/ways.py`, [below](#smoother-scenes) |
| No 3D and no paintings | Draw pixels as letters in a text file | [Add one](README.md#add-one) |

**Use a character of your own.** Film, comic, game and anime characters belong to their owners, and so do the faces of real people. We cannot take them in from others. The same goes for downloaded models: check the licence first, and write down where the model came from.

## What you need

| Tool | For | Where |
| --- | --- | --- |
| Blender 5 | Rendering the pictures. The scripts were made with 5.3 | [blender.org](https://www.blender.org/download/) |
| Python 3.12 | Everything else | [python.org](https://www.python.org/downloads/) |
| Git | Getting the project and sending your character | [git-scm.com](https://git-scm.com/downloads) |
| ffmpeg | Only for the film | [ffmpeg.org](https://ffmpeg.org/download.html) |

All of it is free. A graphics card helps a lot: the kit uses NVIDIA, Apple, AMD or Intel, whichever Blender finds, and prints its name. We have only tried NVIDIA. Without a card it works too, only much slower.

```
git clone https://github.com/Vijay-Janarthanan/drift
cd drift
python -m pip install -r app/requirements.txt -r build/real/alive/requirements.txt
```

The kit looks for Blender in the usual places. If it does not find it, set `BLENDER` to the full path of the program.

You do not have to be good at Blender. The scripts build and move the body, and Blender takes the picture. You change numbers in a Python file and look at the result.

## Your first character in five commands

Run these from the folder of the project. `my-friend` is the name of your character: small letters, digits and hyphens.

```
python build/real/alive/make.py new my-friend
```

This copies the starter, a small furry friend with floppy ears, to `build/real/alive/my-friend/my-friend.py`, and makes `characters/my-friend/character.json` with a pixel drawing.

```
python build/real/alive/make.py look my-friend idle:0 hang:.3 walk:.1 greeting:.1
```

This makes four quick pictures side by side. `hang:.3` means the move `hang`, 30 percent of the way through. Under every picture you see it at the size it has on the desktop, on light and on dark. Now open `my-friend.py`, change the colours or the shape, and look again. This is where you spend most of your time.

```
python build/real/alive/make.py render my-friend
python build/real/alive/make.py head my-friend
python build/real/alive/make.py pack my-friend
```

`render` makes all 23 moves, about 430 pictures. Put `DRAFT=1` into the environment for rough pictures first. If it stops, `fill` goes on where it was. `head` makes the face for the notch. `pack` cuts the pictures out, writes `parts.json` and tells you what is wrong: a fist that slides on the rope, a sole that leaves the floor, a loop that jumps.

Then watch it in Drift's own stage, with the real rope and the real physics:

```
python build/real/alive/make.py film my-friend
python build/real/alive/make.py tricks my-friend
```

Renders, films and finished folders are in `dist/alive`. That folder is not part of the project.

## The body

A unit is one pixel of the pixel drawing. In the scripts x points right, y away from you and z up. The front of the character is at negative y, and the floor is at `-FOOT`.

A body is a list of soft balls, `(middle, radii)`, that `melt()` turns into one skin. An arm is a row of sixty small balls. Let limbs begin **inside** the body, so they grow out of it.

```python
balls = [((0, 0, 0), (5.5, 4.6, 5.4)),          # chest
         ((0, -.2, -1.6), (5.8, 4.8, 4.4))]     # belly
```

Then say what can move:

- `Lump` is a head, a belly, a claw. It turns, squashes without losing volume and leans.
- `Limb` is an arm, a leg, an ear, a tail. It runs through any points you give it and bends like flesh.
- `pull` says how strongly a limb moves each place of the skin: nothing inside the body, everything outside, soft in between. This softness is what makes a shoulder look like a shoulder.

`knee()` finds the elbow when you know the shoulder and the hand. So you never turn an arm by angles. You say where the hand is.

Order that works: shape and colours at rest, two pictures, repair. One picture of every move, repair. Strips of `walk`, `climb` and `greeting`, repair. Only then the real pictures.

## Skin, fur, eyes and light

**Eyes decide first.** People look at them before anything else.

- Dark and wet against a dull skin, with one big and one small highlight.
- An upper lid that throws a little shade. A lid a bit darker than the skin, with a dark edge: shut, that edge is the line people read as a closed eye.
- They blink, and they look first. The head follows the eyes, the body follows the head.

**Colour is never flat.** Mix two shades of the same colour with a soft noise. Make the belly paler, the hands and feet darker, the cheeks warmer.

**Materials must differ.** Skin, cloth, metal and eyes need clearly different shine, or everything looks like plastic. Roughness that works: eyes .25 under a clear coat, wet jelly .1, plastic .35, cloth and skin under fur .9.

| You want | Use | Good numbers |
| --- | --- | --- |
| Fur | `Fur` | Length .5 to .7, 90,000 to 120,000 strands, thickness .032, tips drawn together in tufts |
| Scales or skin | `skin()` | Shows a soft glow under the surface |
| Jelly | `Jelly` with a clear material | See [The physics](#the-physics) |
| Cloth, knitting | `knit()`, `plain(..., sheen=.3)` | Folds shaded only on cloth |

Paint with `Tree(rest=True)`. The colour then belongs to the resting body, and a spot stays on its place however the body bends.

**Light** is made in `rig/studio.py` and is the same for all characters, so they look good next to each other. Leave it as it is. Furry characters turn the light from behind down with `soft_rim(.5)`, wet ones with `soft_rim(.05)`.

48 samples are enough, because the pictures are shown three times smaller than they are rendered.

## The moves

Every move is a function of `t`, from 0 to 1, that says what the body wants: where it is, how it leans, where the hands are, where it looks. In a loop the end meets the beginning.

```python
def greeting(self, t):
    w = sin(t, 0, 3)          # three waves in one round
    return dict(roll=-9 + 2 * w, look=(8, 5), lid=blink(t, .8),
                mouth=(1.3, .6, .8), hand=(9.4 + 1.5 * w, -2.6, 7.4))
```

| Move | Pictures | Per second | What it is |
| --- | --- | --- | --- |
| `hang` | 40 | 11 | At rest on the rope. People see this most, so give it the most love |
| `sway` | 13 | physics | From pulled to one side to pulled to the other. Not a loop |
| `climb` | 20 | physics | Hand over hand |
| `aim` | 10 | physics | The free arm from down to up, 10 to 110 degrees |
| `greeting`, `cheer` | 20 | 15, 16 | Waves. Is happy |
| `worried`, `music`, `work`, `eat` | 28 | 14, 25, 12, 12 | What it does while you work, listen or take a break |
| `nap` | 20 | 6 | Asleep |
| `drag` | 16 | 14 | Held by the pointer |
| `air` | 14 | 18 | Falls or flies |
| `idle` | 28 | 8 | Stands on the floor |
| `walk` | 16 to 24 | ground | Walks to the right |
| `land` | 10 | 20 | Once, when the soles touch the floor |
| `pose-cheer`, `pose-offer`, `pose-reach`, `pose-punch`, `pose-wind`, `pose-crouch`, `pose-sneak` | 8 to 14 | 8 to 14 | Held for a while in stories |

You can add more, and Drift finds them by their name:

- **A row for one thing in particular.** `work` is shown for tasks, code, files and more. A row called `code`, `rain`, `sun`, `snow` or `night` is shown for that alone. The words are in `DOING` and `SIGNS` in [living.py](../app/living.py).
- **A row without a part.** If a trick takes the nose off (`"nose"` in `character.json`), `bare-hang`, `bare-idle` and so on show the character without it. The two are enough: a move that has no `bare-` row borrows them.
- **Large enough to read.** Your character should hang about 110 to 150 pixels tall. If a face is too small to read at real size, say `"scale": 4` in `pack.json` (1.5 to 5; most use 3). The pixel look keeps its own size.
- **Clothes.** Drift puts the hats, scarves and glasses of the wardrobe and the themes on your character by itself, as soft cloth. If the glasses sit too high, say `"eyes": 1.5` in `pack.json`. A character with a hat of his own (`hatRows` in `character.json`) keeps it on.
- **Notes or sweat of your own.** Drift lets small signs float up beside a character: notes for music, drops for worry. If they are in your pictures already, say so in `pack.json`: `"signed": ["music"]`.

Rules that the app needs:

- The character looks to the **right**, and its free hand is on the right. Drift mirrors it when it turns round.
- In all moves on the rope the fist stays at the same place. More than .15 units and it jumps on the rope.
- On the floor the soles stay at `FOOT`, within .35 units.
- Nothing reaches further than 30 units from the middle.
- Begin a move near the pose it comes from. One picture melts into the next over .13 seconds when the two shapes are alike. When they are far apart Drift changes in .03, or people would see three arms for a moment.
- Leave out what Drift does itself: the angle of the rope, the squash on landing, turning round.
- No blink in `climb`, `sway` and `aim`. When the rope stops there, it would hang with its eyes shut.

## The physics

There are two kinds. Some physics runs in Drift while you watch, and some is worked out before, when the pictures are made.

### In Drift, while you watch

| What happens | What it does with your pictures |
| --- | --- |
| The rope gets shorter or longer | Goes through `climb`, as far as the rope really moved |
| The character is pulled sideways or swings | Picks the picture of `sway` by the strength of the pull |
| It walks | Goes through `walk` by the ground it covered |
| It aims or throws | Picks the picture of `aim` by the angle |
| It falls, lands, is dragged | `air`, `land`, `drag` |

The code is [living.py](../app/living.py). Two numbers have to be right:

- **`cycle`** in `pack.json` is how much rope one round of `climb` takes in. If a hand goes down 4.8 units during the 60 percent of the loop in which it holds, then `cycle` is 4.8 / .6 = 8.
- **One round of `walk` is 23.92 units of ground.** A foot that is down moves back at exactly this pace, or the character slides like on ice. Start with the feet: the foot stays on the ground until it lifts, the hips sink as far as the legs need, and the arms follow.

### Before, in the pictures

**Springs for everything loose.** `follow()` is a weight on a spring that chases the body and closes the loop exactly.

```python
late = follow(lambda u: self.lean(u), seconds, hz=2.2, damping=.28)
ear = body + (late(t) - self.lean(t))        # behind, too far, back
```

| Loose part | `hz` | `damping` |
| --- | --- | --- |
| Long soft ears, a scarf | 2 to 2.5 | .25 to .35 |
| Short ears, a tuft, a leaf | 3 to 4 | .2 to .3 |
| A heavy cape | 1 to 1.5 | .4 to .5 |

**Breath** is a stretch of 1 to 3 percent that keeps the volume: taller means thinner. Above 12 percent it looks like rubber.

**Landing** is a spring that dies away: down, a little too high, still. `-exp(-5 * t) * sin(1.5 rounds)`.

**Jelly** is a body that is soft all through. `rig/jelly.py` works out hundreds of small weights joined by springs and gives you the sagging, the splat and the wobble. You say what it wants, never how it looks. A wobble needs at least 14 pictures a second, or it turns into a jitter.

**Wind and gravity** bend the fur: `fur.wind` goes against the movement and a little down.

## Something only your character does

Give it two to four actions of its own. The small ones happen by themselves a few times a minute, and all of them are in the list of tricks under their title.

1. Write a function whose name begins with `act_` and add the row to `TABLE`: `'act-juggle': ('rope', 36, 14)`. That is the place, the number of pictures (up to 64) and the pictures per second.
2. Let it begin and end like picture 0 of `hang` (on the rope) or `idle` (on the floor).
3. Tell people what it is, in `pack.json`:

```json
"acts": {"act-juggle": {"title": "Juggle three berries", "place": "rope", "times": 2}}
```

Actions on the rope come several times a minute. An action on the floor waits until a trick is due, as set under **Does tricks by itself**, so nobody jumps down all day. Give each character at least two on the rope. `"big": true` keeps an action on the rope for such a moment too.

What makes a good one: you can tell at 120 pixels what is happening, there is a clear pose held for a moment, and nobody else in the cast would do it like that. First six key pictures, then the ones in between, ears and cloth last.

## Bring painted pictures to life

If you painted your character in several poses, the paintings can move themselves. The picture tool cuts a painting into a few layers, bends them on a skeleton with soft weights and lets hair, skirt and ribbons swing behind with mass. The face stays as you painted it. Lupe is made like this.

You need the paintings with a transparent background: one hanging, one standing, a few with other arms and legs, and one with shut eyes. Four to seven are enough.

The tool and its manual are in [build/real/alive/painted](../build/real/alive/painted/MANUAL.md). Lupe's own files lie beside it in [lupe](../build/real/alive/painted/lupe): her paintings, how they are cut, and every move she makes. The steps:

1. Describe the paintings in one JSON file: where the joints are, a few strokes that say which layer is which, and what is loose.
2. Look at the cut. Bend every limb 60 degrees both ways and repair holes.
3. Compute the moves. The common ones are there, and yours go into `moves.py`.
4. Pack and check, the same way as above.

### Smoother scenes

If you have a row of finished poses that jumps from one to the next, let the computer paint the way between them:

```
python build/real/alive/ways.py characters/my-friend/parts --daily --clips
```

`--daily` takes what a character does all day: hanging, climbing, waving, landing, walking, and the changes between them. `--clips` takes every cut of the scenes you timed. For single rows use `--rows`, `--loops` or `--longer`; the top of the file says which is which.

It finds how every place of one picture moves to the next one and writes pictures for a quarter and three quarters of the way. Drift shows each for 40 milliseconds. It works well between similar poses. Poses that differ a lot leave ghosts: look at them and leave those pairs out with `--skip`.

Give him a `land` row too, two or three pictures from deep in the knees to nearly up. Drift plays it after every real fall, and that is where a painted character gets his weight from.

## Look at it properly

Judge your character like somebody who wants to send it back.

- At its real size, on a light **and** on a dark desktop. Then three times enlarged. Never only enlarged.
- In motion, in the film. A good single picture says nothing.
- After every change, from new pictures and not from old ones.

Ask yourself:

- Can I tell what it is doing without reading the name of the move?
- Does it still look like one body when it is pulled to the side?
- Does it settle, or does it stop dead?
- Do the feet stay where they are?
- Do the ears, the hair and the cloth come after the body?
- Is there a jump where the loop closes?
- Is it doing something while it does nothing?

Then show it to somebody without explaining it.

## Pack it, try it, share it

```
python build/real/alive/make.py pack my-friend
python build/real/alive/make.py install my-friend
python app/drift.py
```

`install` copies the finished pictures into `characters/my-friend`. A Drift that you run from the project then lists your character with the others.

Limits: 720 pictures, 56 moves with 64 pictures each, 32 million pixels together, 2048 pixels a side, 20 MB as a download. Our characters have 400 to 450 pictures and 3 to 8 MB.

To share it:

1. Draw your own pixel version in `character.json`, so the character also has a small look. The fields are in [README.md](README.md#fields).
2. Fork [the project](https://github.com/Vijay-Janarthanan/drift), make a branch and add your script folder and `characters/my-friend`.
3. Open a pull request. Say that the character is your own, put the film or a picture into it, and name every model, picture or font you did not make, with its licence.

We add it to the catalogue. How that works is under [Add one](README.md#add-one).

## What goes wrong

| You see | Why | Do this |
| --- | --- | --- |
| Parts that look pinned on | Only the arm turns | Move hips, chest and head too. Make `pull` softer |
| A stiff doll | Everything moves at the same time | Body first, loose parts later, with `follow()` |
| You cannot see that it does anything | Movement too small for 120 pixels | Head 8 to 15 degrees, a hand by half a body |
| It skates | The foot does not go back with the ground | See `walk` in [The physics](#in-drift-while-you-watch) |
| It jumps on the rope | The fist moved | Keep `grip` the same in every picture on the rope |
| It hangs with its eyes shut | A blink in a move the physics chooses | No blink in `climb`, `sway`, `aim` |
| Shut eyes look like two balls | Lids as light as the skin, and no line | A little darker, rough, with a dark edge |
| A dark patch round the mouth | No fur there | Make the fur short instead, and lift the mouth |
| A white or cut edge | Too much light from behind | `soft_rim(.5)` for fur, `soft_rim(.05)` for wet skin |
| The pattern swims over the skin | Painted in space and not on the body | `Tree(rest=True)` |
| No smile at real size | The line is too thin | .17 units or more, and wider than you think |
| Jitter in place of wobble | Too few pictures | At least 14 a second |
| The arm on the rope looks like a third ear | Same shape and colour as the ears | Ears that hang down, or hands in another colour |
| You cannot find the arm that holds the rope | It is behind the head | Let it pass beside the face, or turn the head away from it |
| A little jerk when a move begins | Its first picture is far from the pose before | Begin rope moves near `hang` and floor moves near `idle` |
| It eats and you see no food | The thing is too small or behind the hand | A thing as big as the fist, in front, with bites that show |
| Two moves you cannot tell apart | Only the hand is different | Change the outline: legs, back and head too |
| A leg covers the eyes in the walk | Four legs, big head | Turn the body less, or lift the leg on the far side higher |
| Crumbs or specks round the figure | Left over from cutting or from fur | Look at one picture on white and on black, enlarged four times |
| It takes for ever | Too many samples | 48, and `DRAFT=1` while you try |

## Finished characters to learn from

The eight characters below are in Drift and were made with this kit. Open the one that is closest to yours, or look at it first: `python build/real/alive/make.py look fern idle:0 hang:.3`.

| You want | Look at |
| --- | --- |
| Fur, thin wings that light shines through | Echo: [echo/echo.py](../build/real/alive/echo/echo.py) |
| Jelly that sags, wobbles and drips | Gloop: [gloop/gloop.py](../build/real/alive/gloop/gloop.py) |
| Eight furry legs, wool and thread | Thimble: [thimble/thimble.py](../build/real/alive/thimble/thimble.py) |
| Ice cream, waffle, sauce, things that melt | Sundae: [sundae/sundae.py](../build/real/alive/sundae/sundae.py) |
| Snow, coal, bark, knitted wool | The snowman: [snowman/snowman.py](../build/real/alive/snowman/snowman.py) |
| Cloth worked out thread by thread | Wisp: [wisp/cloth.py](../build/real/alive/wisp/cloth.py) |
| A hard shell, joints and claws | Pinch: [pinch/crab.py](../build/real/alive/pinch/crab.py) |
| Leaves, petals, roots and drops | Fern: [fern/flora.py](../build/real/alive/fern/flora.py) |
| A skeleton in Blender, a run with feet that stay on the floor | Moko: [build/real/rig](../build/real/rig). He came first and does not use the kit |

In each folder the script with the name of the character starts everything, `moves.py` or `acts.py` holds the moves, and `pack.json` says how the pictures are put together. A folder with a `director.py` of its own uses that one in place of the one in the kit. Wisp also needs [Node](https://nodejs.org).

These characters belong to Drift. Learn from them and take parts of the code, but give yours a body and a face of its own.

## Where everything is

| File | What it does |
| --- | --- |
| [build/real/alive/make.py](../build/real/alive/make.py) | The one command. Run it without anything to see what it can do |
| [starter/starter.py](../build/real/alive/starter/starter.py) | The character you copy. Read this first |
| [rig/studio.py](../build/real/alive/rig/studio.py) | Light, materials and `melt()` |
| [rig/motion.py](../build/real/alive/rig/motion.py) | Time: loops, springs, `knee()` |
| [rig/body.py](../build/real/alive/rig/body.py) | Skin, limbs, fur, eyes, mouth |
| [rig/jelly.py](../build/real/alive/rig/jelly.py) | Soft bodies |
| [rig/props.py](../build/real/alive/rig/props.py) | Headphones, a berry, a pad |
| [rig/director.py](../build/real/alive/rig/director.py) | The list of moves |
| [rig/keep.py](../build/real/alive/rig/keep.py) | Where slow work is kept, so it is done once |
| [ways.py](../build/real/alive/ways.py) | Pictures in between |
| [painted/](../build/real/alive/painted/MANUAL.md) | Paintings that move |
| [living.py](../app/living.py) | How Drift chooses the picture |
| [cast.py](../app/cast.py) | Rope, gravity, swinging, tricks |
| [characters/README.md](README.md) | Every field of `character.json` and `parts.json` |

Stuck? Open an [issue](https://github.com/Vijay-Janarthanan/drift/issues) with a picture and the message you got.
