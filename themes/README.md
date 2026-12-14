# Make a theme

A theme is a folder with one file, `theme.json`. It can hold colours, pictures made of pixel rows, dates and an outfit. It can never hold code, and Drift checks every value before it uses it.

Copies of Drift look at this folder on GitHub and download what is new. You never have to publish a new version of the app for a theme.

## Add one

1. Copy a theme that is close to your idea, for example `themes/christmas` to `themes/my-theme`.
2. In `theme.json` set `"id"` to the folder name and `"version"` to 1.
3. Change what you like. The list is below.
4. Look at it: `python build/themes.py preview` draws every theme to `dist/preview/themes.png`. In the app, press Try it on in Settings, Appearance.
5. Pack it: `python build/themes.py`. This writes `index.json` and the zip files in `packs/`.
6. Commit and push. Drift picks it up at its next check.

When you change a theme later, raise its `"version"`, or nobody gets the change. The pack script reminds you.

The weekly themes that come with Drift are written by `build/weeks.py`. Edit that file for scheduled themes. Desert Night, Coffeehouse and Rainy Rooftops are manual themes. Their JSON files have no week or dates, and can be edited directly.

## When it shows

| Field | Meaning |
| --- | --- |
| `"week": 44` | The week of the year, 1 to 52 |
| `"on": "10-31"` | A festival with a fixed day. It always shows on that day |
| `"dates": ["2027-10-29"]` | A festival that moves, one day per year |
| `"from": "12-17", "to": "12-26"` | Exact days, stronger than weeks |
| `"regions": ["IN", "NP"]` | Where it is celebrated. It wins over others there |
| `"when": "rain"` or `"night"` | A layer for the weather instead of a week |

## How it looks

| Field | Meaning |
| --- | --- |
| `colors` | `back`, `text`, `muted`, `accent` and `glow`. Keep `back` nearly black so the notch looks real |
| `art` | Your pictures, each with `rows` of letters and `colors` for the letters. A dot is empty |
| `hang` | The garland: `images` (names from `art`), or a `shape` (bulb, ball, flag or star) with `colors`. Also `gap`, `length`, `size` and `twinkle` |
| `fall` | What drifts through the open notch: `images`, `count`, `size`, `speed`, `sway`, `spin`, `alpha` |
| `burst` | Confetti colours |
| `toy` | What the hanging character does with it: `do` and `item` |
| `outfit` | `hat`, `face`, `neck` and `back` as pixel rows. Pets and characters all wear it |
| `guest` | A character that visits, by its id |
| `moments` | A greeting in the second notch: `on`, `at`, `title`, `body`, `burst` |

`toy.do` can be catch, rise, rocket, toss, shoot, stack, bounce, grow, ride, ribbon, flip, glide, pile, build, sparkler, icicles, mirror, unroll, lights, steps, fish, feast, mug, juggle, swarm or dance.

Use your own art, or art you may share. Logos and film or game characters belong to other people.
