# Make a character

A character is a folder with one file, `character.json`: a head and a body made of pixel rows, colours, a rope and a list of tricks. Like themes, characters hold no code and reach everyone through GitHub.

## Add one

1. Copy a character with the body you want, for example `characters/moko` to `characters/my-friend`.
2. In `character.json` set `"id"` to the folder name and `"version"` to 1.
3. Draw the head and change the colours.
4. Look at it: `python build/cast_look.py dist/preview/look.png my-friend:wave my-friend:swing`.
5. Pack it: `python build/themes.py`. Then commit and push.

Raise `"version"` whenever you change it.

## Fields

| Field | Meaning |
| --- | --- |
| `body` | climber, snowman, spider, bat, ghost, slime, cone, bud or crab |
| `colors` | One letter for each colour used in the rows |
| `blink` | Colours that change when the eyes close |
| `head`, `torso` | `rows` of letters. A dot is empty |
| `limbs` | Colours of `arm`, `hand`, `leg`, `foot` and `tail` |
| `rope` | `style` (cord, ice, silk, tail, goo, mist, tether or vine), `color` and `length` |
| `scale` | Size of one pixel, 1.5 to 5 |
| `face` | Rows where the `eye` and the `mouth` are, so glasses and headphones fit |
| `tricks` | What it does on its own |
| `treat` | What it likes to catch |
| `guest` | `true` for a visitor that only comes with a theme |

`tricks` can be climb, wave, swing, grab, pointer, villain, nose, snowball, laser, bungee, leaf, moth, haunt, split, space, berry, scoop, rattle, dance, scuttle and catch. Some belong to one body, such as scoop for cone and split for slime.

A new kind of trick or body needs code in `app/plays.py` or `app/kinds.py`, and so a new version of the app.

Please draw your own characters. Film, comic and game characters belong to their owners.
