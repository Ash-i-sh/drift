# Make a character

A character folder contains `character.json` with its pixel drawing, palette, rope and tricks. Realistic looks and miniatures also include a `parts/` folder with a manifest and PNG artwork. Drift downloads data and supplies the animation code itself.

## Timed sprite downloads

Drift 1.6.0 adds timed characters under the `companions` list in `catalogue.json`. This keeps the older `characters` list compatible with previous app versions. The ten One Piece packs use the regular card, preview, verification, installation and removal flow. Only previews ship with Drift.

To rebuild these archives, place the ten individual [source ZIPs](https://github.com/Vijay-Janarthanan/drift/releases/tag/straw-hats-v1) in `dist/straw-hats-v1`. Run `python build/catalogue_previews.py` followed by `python build/character_library.py --crew dist/straw-hats-v1`. Routine catalog builds reuse the files pinned in `build/crew.json`. Run `python build/crew_runtime_test.py` to check the crew in the desktop app. See the [timed action format](SPRITE_ACTIONS.md) for details.

## Add one

1. Copy a character with the body you want, for example `characters/moko` to `characters/my-friend`.
2. In `character.json` set `"id"` to the folder name and `"version"` to 1.
3. Draw the head and change the colours.
4. Look at it: `python build/cast_look.py dist/preview/look.png my-friend:wave my-friend:swing`.
5. For a downloadable miniature, add its ID and gallery pose to `build/miniatures.json`. The current gallery needs rendered parts and a valid pose. A local pixel character can stay in its folder without a gallery entry.
6. From the repository root run `python build/catalogue_previews.py` and then `python build/character_library.py`. Verify with `python build/character_library_test.py`, `python build/catalogue_test.py` and `python build/catalogue_page_test.py` before publishing the matching previews, packs and `characters/catalogue.json` together.
7. Increment the manifest version when artwork changes. Keep `characters/library.json` and its archives available for 1.3.0 clients.

Raise `"version"` whenever you change it.

## Extra poses

In `parts/parts.json`, the optional `sheets` object maps a PNG stem to named frames. Each frame has the usual `box` and joint coordinates, plus a `rect` of four integers giving left, top, width and height in pixels within that PNG. Frame names must be unique across standalone parts and sheets. Keep the base poses and portraits as standalone PNGs for older clients.

A pack can include two sheets of up to 2048 × 2048 pixels each, with up to 32 frames per sheet and 8 million extracted pixels in total. Sheets count toward the existing pack limits.

## Fields

| Field | Meaning |
| --- | --- |
| `body` | climber, snowman, spider, bat, ghost, slime, cone, bud or crab |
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
| `prop`, `style` | The prop and choreography for `desktop_job`. See `PROPS` and `JOB_STYLES` in `app/cast_routines.py` |

Drift 1.1 adds `web_patrol`, `repulsor`, `cape_glide`, `hoverboard` and `desktop_job`. The first trick listed after climb, wave and swing is the signature routine shown in settings. A collection can share those built-in routines and supply different art, props, physics and partner IDs.

`tricks` can be climb, wave, swing, grab, pointer, villain, nose, snowball, laser, bungee, leaf, moth, haunt, split, space, berry, scoop, rattle, dance, scuttle and catch. Some belong to one body, such as scoop for cone and split for slime.

Drift 1.2 adds `character_bit` for the second short action in the Superheroes, Back to the Future, Friends and Breaking Bad collections. The bubbles, roles and props for these actions are built into Drift. Conversation scenes live in `app/cast_scenes.py` and use original lines.

Drift 1.2 adds `astromech` as an upright rolling body and nine signature routines from `app/cast_specials.py`. Conversation scenes can cast actors from the same collection or from several. The `crossover` flag on a scene makes it available in the crossover rotation.

A new trick or body requires an app update. New choreography can go in `app/cast_routines.py` and the trick list in `app/plays.py`. Body shapes are drawn in `app/kinds.py`.

Please draw your own characters. Film, comic and game characters belong to their owners.


## Artwork

The optional costume renders use the [MakeHuman Community CC0 base mesh and rig](https://www.makehumancommunity.org/about/license.html). The staged Rachel Green render also uses CC0 skin and hair assets from the [CharacterCreator asset collection](https://github.com/kblood/CharacterCreator/blob/master/LICENSE-NOTES.md).
