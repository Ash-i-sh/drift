# Make a character

**New here?** [Make a character that feels alive](LIVING_CHARACTERS.md) takes you from an empty folder to a companion that breathes, climbs and walks. This page describes the files.

A character folder contains `character.json` with its pixel drawing, palette, rope and tricks. Realistic looks and miniatures also include a `parts/` folder with a manifest and pictures. Drift downloads data and supplies the animation code itself.

There are four ways to draw a character:

| | Pictures | Example |
| --- | --- | --- |
| Pixel | None. Letters in `character.json` | The nine that come with Drift |
| Parts | Head, body and limbs, put together and moved by Drift | The miniatures |
| Timed sprites | A row of pictures for each action, see [timed actions](SPRITE_ACTIONS.md) | The One Piece crew |
| One body | A whole body in every picture, see [below](README.md#one-body) | Moko, realistic |

## Timed sprite downloads

Timed sprite packs go under `companions` in `catalogue.json`. Earlier clients read only `characters`, which contains the originals and rendered miniatures. The ten One Piece packs use the regular card, preview, verification, installation and removal flow. Only their previews ship with Drift.

To rebuild these archives, place the ten individual [source ZIPs](https://github.com/Vijay-Janarthanan/drift/releases/tag/straw-hats-v1) in `dist/straw-hats-v1`. Run `python build/catalogue_previews.py` followed by `python build/character_library.py --crew dist/straw-hats-v1`. Routine catalog builds reuse the files pinned in `build/crew.json`. Run `python build/crew_runtime_test.py` to check the crew in the desktop app. See the [timed action format](SPRITE_ACTIONS.md) for details.

## Add one

1. Copy a character with the body you want, for example `characters/moko` to `characters/my-friend`.
2. In `character.json` set `"id"` to the folder name and `"version"` to 1.
3. Draw the head and change the colours.
4. Look at it: `python build/cast_look.py dist/preview/look.png my-friend:wave my-friend:swing`.
5. For a downloadable miniature, add its ID and gallery pose to `build/miniatures.json`. The current gallery needs rendered parts and a valid pose. A local pixel character can stay in its folder without a gallery entry.
6. From the repository root run `python build/catalogue_previews.py` and then `python build/character_library.py`. Verify with `python build/character_library_test.py`, `python build/catalogue_test.py` and `python build/catalogue_page_test.py` before publishing the matching previews, packs and `characters/catalogue.json` together.
7. For each update, increase `version` **before** rebuilding the pack. Keep the old `characters/index.json`, `characters/library.json` and previously published archives available to older clients.
8. Add the role and story titles to `website/stories.json` in the same order as the app. Run `node build/downloads-site.mjs --gallery` and `node --test build/downloads-site.test.mjs`. Include the matching gallery data and artwork in the same change.

## Extra poses

In `parts/parts.json`, the optional `sheets` object maps a PNG stem to named frames. Each frame has the usual `box` and joint coordinates, plus a `rect` of four integers giving left, top, width and height in pixels within that PNG. Frame names must be unique across standalone parts and sheets. Keep the base poses and portraits as standalone PNGs for older clients.

A pack can include two sheets of up to 2048 × 2048 pixels each, with up to 32 frames per sheet and 8 million extracted pixels in total. The loader accepts up to 160 standalone parts. The entire download must fit within 164 files, 20 MB compressed, 36 MB unpacked and 20 million source pixels. See [the installer](../app/character_library.py) and [the renderer](../app/real.py) for validation.

## Movement and games

Use `motion` in `parts/parts.json` to name sequences of existing poses. The app reads up to 24 sequences of up to 32 frames each. Mark the grip, hand or weapon position with matching `-x` and `-y` coordinates for each pose that needs it. For example, Thor’s `axe` point follows his fist and `blade` follows Stormbreaker. Attach effects to those points so they move with the artwork.

The app supplies the movement code. [screen_play.py](../app/screen_play.py) handles the ball and four screen effects. [performer.py](../app/performer.py) selects the movement for a companion. Drive animation from the stage clock, report all painted areas in `rects()` and return to the notch after a finish or interruption. Check for the required poses before enabling new moves so an older download can still play.

Run `python build/play_test.py` for shared behavior and the relevant character test, such as `python build/thor_test.py`, for grips, actions and flight. Use `python build/stories_test.py thor` to check story names and return paths. New movements require a matching app release.

## Fields

| Field | Meaning |
| --- | --- |
| `body` | climber, snowman, spider, bat, ghost, slime, cone, bud, crab or sprite |
| `colors` | One letter for each colour used in the rows |
| `blink` | Colours that change when the eyes close |
| `head`, `torso` | `rows` of letters. A dot is empty |
| `limbs` | Colours of `arm`, `hand`, `leg`, `foot` and `tail` |
| `cape` | Optional fabric colour for a climber. Its hem follows the body's motion |
| `rope` | `style` (cord, ice, silk, tail, goo, mist, tether or vine), `color` and `length` |
| `scale` | Size of one pixel, 1.5 to 5 |
| `face` | Rows where the `eye` and the `mouth` are, so glasses and headphones fit |
| `tricks` | What it does on its own |
| `treat` | What it likes to catch |
| `guest` | `true` for a visitor that only comes with a theme |
| `collection` | The group name shown in the character picker. Defaults to Drift originals |
| `role`, `routine` | The character’s role and the name of its signature scene |
| `partner` | ID of another character in this collection |
| `physics` | Optional `gravity`, `tension`, `damping`, `swing` and `bounce`. Omitted values retain the original behavior |

See `TRICKS` in [plays.py](../app/plays.py) for accepted manifest names, including the routines in [cast_specials.py](../app/cast_specials.py). Some tricks require a particular body, such as `scoop` for a cone and `split` for a slime. `character_bit` plays a short character moment. Characters of one collection visit each other with `cast_visit` and `cast_ensemble`, which every character has.

New choreography can go in [cast_routines.py](../app/cast_routines.py). [kinds.py](../app/kinds.py) draws pixel bodies. Register the four story titles for a miniature in the appropriate profile listed in [stories.py](../app/stories.py).

Please draw your own characters. Film, comic and game characters belong to their owners.

<a id="one-body"></a>

## A character as one body

Moko is the first one, from Drift 1.7.0. Every picture shows the whole character, rendered from one model with a skeleton. Nothing is pinned on and nothing moves by itself. The physics of Drift choose the picture: the length of the rope drives the climb, the pull of the rope makes him trail behind it, and the angle he aims at raises his arm. The code is in `app/living.py`, and `app/real.py` reads the files.

### parts.json

```json
{
  "living": 1,
  "upright": true,
  "cycle": 12.258,
  "pace": {"hang": 11, "climb": 20, "sway": 0},
  "motion": {"hang": ["hang-00", "hang-01"], "idle": ["idle-00"]},
  "parts": {
    "hang-00": {"box": [-13.9, -17.1, 22.1, 27.9], "grip-x": -4.6, "grip-y": -15.8, "slack": 3,
                "carry-x": 1.5, "carry-y": 7.5, "head-x": 2.1, "head-y": -8.9, "head-a": 23.3},
    "head": {"box": [-6.3, -5.2, 12.6, 8.9]},
    "head-shut": {"box": [-6.3, -5.2, 12.6, 8.9]}
  }
}
```

| Field | Meaning |
| --- | --- |
| `living` | `1` makes it one body |
| `upright` | `true` when it hangs by a hand and not by its tail |
| `cycle` | How far one round of `climb` takes it, in body units. 2 to 60, 12 when left out |
| `pace` | Pictures per second of a move. 0 to 60, 10 when left out. `climb`, `sway`, `aim` and `walk` follow the physics, so their pace is not used while they do |
| `motion` | Moves and the names of their pictures, in order. At most 56 moves with 64 pictures each. A name has small letters and hyphens, at most 25 |
| `parts` | Every picture: its `box` (left, top, width, height in body units, y points down) and its anchors. At most 720 |
| `reach` | `[low, high]`: from how far down to how far up the pictures of `aim` point, in degrees. `[10, 110]` when left out |
| `face` | `"painted"` for a figure that was painted as a whole. The notch then shows its `head` as it is |
| `clips` | Scenes timed by hand, as in [SPRITE_ACTIONS.md](SPRITE_ACTIONS.md). Their pictures come before anything the body would do by itself |
| `between` | `{"frame-12>frame-13": ["way-1", "way-2"]}`: up to four pictures for the way from one pose of a scene to the next, 40 ms each. Without them one picture turns softly into the other |
| `scale` | How many pixels one unit of the body is, 1.5 to 5, when the living body needs another size than the `scale` in `character.json`, which the pixel look uses |
| `eyes` | How much lower the eyes are than in the pixel look, -6 to 6 body units: glasses from the wardrobe sit there |
| `signed` | `["music", "worried"]`: activities whose floating signs, such as notes or drops, are in the pictures already, so Drift leaves its own out |
| `acts` | What only this character does: `{"act-violin": {"title": "Play the violin", "place": "rope", "times": 2}}`. The name is a move in `motion` and begins with `act-`. `place` is `rope`, or `floor` when it comes down for it. `times` is how often the move plays, 1 to 8. The small ones on the rope happen by themselves a few times a minute. One on the floor, or with `"big": true`, waits until a trick is due. A hero who hovers can have them too and does them in the air. All of them are in the list of tricks under their title. At most 12 |

There is one file for each name, `hang-00.webp` or `hang-00.png`, never both. `head` and `head-shut` are needed for the face in the notch, and `headphones` can be added. A download holds at most 740 files, 20 MB packed and 36 MB unpacked, no side longer than 2048 pixels and 32 million pixels together.

### Moves

`hang` and `idle` are needed. A move that is missing falls back to one of these two.

| Where | Moves |
| --- | --- |
| On the rope | `hang`, `climb`, `sway` (pulled along), `aim` (the arm from down to up), `music`, `eat`, `nap`, `work`, `cheer`, `greeting`, `worried` |
| Off the rope | `idle`, `walk`, `air`, `drag` (held by the pointer), `pose-crouch`, `pose-reach`, `pose-offer`, `pose-punch`, `pose-wind`, `pose-sneak`, `pose-cheer` |
| Only when it has them | `flight` (it flies by itself, cape and all), `land` (once, when it comes down), `speak` (for talking; nothing plays it at the moment), and the words of a story: `act`, `offer`, `give`, `react`, `listen`, `wave`, `pull` |

`sway` and `aim` are read from one end to the other. `climb` and `walk` go round and round. All others are loops in time, so the last picture has to lead back to the first.

### Anchors

Each picture says where things are, in body units:

| Anchor | Where |
| --- | --- |
| `grip-x`, `grip-y` | The fist on the rope. Every picture of a move on the rope needs it |
| `slack` | How far the rope runs on below the fist |
| `carry-x`, `carry-y` | The free hand, for what he holds and throws |
| `head-x`, `head-y`, `head-a` | The middle of the head and how far it leans, for hats and headphones |
| `shoulder-x`, `shoulder-y` | The shoulder of the free arm |

### character.json

Keep the pixel drawing, because it comes with the app. Add `"parts": "parts"` and `"bodyVersion"`, the version of the download. Raise `bodyVersion` when a picture changes. `version` stays the one of the pixel drawing. Drift 1.6 and older cannot draw one body, so `build/older-bodies.json` holds the entry of the catalogue they get instead, and the archive it names has to stay in `characters/library`.

### Make the pictures

For a new character use the kit in `build/real/alive`, see [the guide](LIVING_CHARACTERS.md). Moko came before it and has scripts of his own in `build/real/rig`. They need Blender 5.

```
blender --background --factory-startup --python build/real/rig/build.py
blender --background --factory-startup --python build/real/rig/moves.py -- stills OUT hang:0 climb:0.5
blender --background --factory-startup --python build/real/rig/moves.py -- render OUT hang climb idle
blender --background --factory-startup --python build/real/rig/moves.py -- head OUT
python build/real/rig/pack.py OUT characters/moko/parts
```

1. `build.py` makes the body, the skeleton and the weights, and saves `moko_rig.blend`. The file is large and is not in the repository.
2. `moves.py` renders the moves. `stills` is for a quick look, `render` makes the real pictures and writes the anchors beside them, `anchors` writes only the anchors.
3. `pack.py` crops the pictures, mirrors the moves on the rope and writes the `parts` folder anew. It says so when a picture touches the edge.
4. `check.py` and `sheet.py` put pictures side by side, so a jump between two of them shows.

Then rebuild the previews and the catalogue and run the tests:

```
python build/catalogue_previews.py
python build/character_library.py
python build/living_test.py
python build/body_pack_test.py
python build/character_library_test.py
```

## Artwork

Iron Man’s pilot uses `app/tony-pilot.png` and `app/tony-pilot.json`. To regenerate them from the fitting in `build/tony/`, install NumPy and ModernGL in the build environment and run `python build/tony/bake.py` from the repository root. Drift loads the finished artwork with Qt. Run `python build/tony_pilot_test.py` and `python build/iron_hands_test.py` to check the fit and hand positions.

The optional costume renders use the [MakeHuman Community CC0 base mesh and rig](https://www.makehumancommunity.org/about/license.html).
