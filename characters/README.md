# Make a character

A character folder contains `character.json` with its pixel drawing, palette, rope and tricks. Realistic looks and miniatures also include a `parts/` folder with a manifest and PNG artwork. Drift downloads data and supplies the animation code itself.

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
| `body` | climber, snowman, spider, bat, ghost, slime, cone, bud, crab, astromech or sprite |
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

See `TRICKS` in [plays.py](../app/plays.py) for accepted manifest names, including the routines in [cast_specials.py](../app/cast_specials.py). Some tricks require a particular body, such as `scoop` for a cone and `split` for a slime. `character_bit` plays a short character moment. Collection partners and group scenes use [cast_scenes.py](../app/cast_scenes.py). Set `crossover` on a scene to include it in the crossover rotation.

New choreography can go in [cast_routines.py](../app/cast_routines.py). [kinds.py](../app/kinds.py) draws pixel bodies. Register the four story titles for a miniature in the appropriate profile listed in [stories.py](../app/stories.py).

Please draw your own characters. Film, comic and game characters belong to their owners.


## Artwork

Iron Man’s pilot uses `app/tony-pilot.png` and `app/tony-pilot.json`. To regenerate them from the fitting in `build/tony/`, install NumPy and ModernGL in the build environment and run `python build/tony/bake.py` from the repository root. Drift loads the finished artwork with Qt. Run `python build/tony_pilot_test.py` and `python build/iron_hands_test.py` to check the fit and hand positions.

The optional costume renders use the [MakeHuman Community CC0 base mesh and rig](https://www.makehumancommunity.org/about/license.html). The staged Rachel Green render also uses CC0 skin and hair assets from the [CharacterCreator asset collection](https://github.com/kblood/CharacterCreator/blob/master/LICENSE-NOTES.md).
