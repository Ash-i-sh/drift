# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

Drift is a desktop notch for Windows and macOS (music, timers, files, alerts, animated companions), written in Python 3.12 and PySide6 6.9.3. The repository also holds its themes, downloadable characters, browser extension, website and packaging scripts.

## Commands

Run everything from the repository root, except the app itself. `build/` scripts use relative paths and put `app/` on `sys.path` themselves.

```bash
cd app && python -m pip install -r requirements.txt && python drift.py   # run from source

python app/test_core.py                               # unittest suites: test_core, test_meet, test_handy
python app/test_core.py Behavior.test_monitor_disconnect   # one unittest
python build/broken_character_test.py                 # build/*_test.py are plain scripts: one file = one suite
node --test build/downloads-site.test.mjs             # website data
python build/mac_test.py                              # real windows on a Mac (no toolchain needed)

python build/check.py [View ...]                      # contact sheet of notch views in dist/preview/contact.png
python build/cast_look.py dist/preview/look.png moko:wave moko:theme@diwali   # look at a character's tricks
python build/serve.py                                 # website at http://localhost:8737
python build/bundle.py [win] [mac] [browser]          # release ZIPs in dist/
```

There is no linter, pytest configuration or CI test run. The workflows only publish the website and build installers. The full regression list is in `build()` in `build/release.py`; `python build/release.py` runs it, then rebuilds packs and bundles.

- `build/*_test.py` print `ok`/`FAIL` lines or assert, and exit non-zero on failure. Some accept names to narrow the run (`stories_test.py`, `engineer_test.py`, `theme_test.py`, which also takes `--plan`). `cast_test.py` arguments only limit which sheets are drawn; it always plays every trick.
- `toolchain/` (Python runtimes, Phosphor icons) is not in the repository. Set `DRIFT_TOOLS` to use another location. Anything importing `build/film.py` reads `toolchain/icons/assets/fill/cursor-fill.svg` at import, so those tests fail without it; `bundle.py` and `update_test.py` need the runtimes.
- In the docs, `python` means `toolchain/py/python.exe`: releases are built and tested on Windows.
- `downloads-site.test.mjs` requires `website/downloads.json` to match the version in `app/channel.json`, so it fails between a version bump and running `node build/downloads-site.mjs` after the release is published.

## App architecture

`app/` is a flat set of modules imported by bare name. The UI modules chain star imports (`drift` → `preferences`, `island` → `art`, `core`, `motion`), so a name used in `drift.py` may come from several files away. `bundle.py` ships every `.py`, `.wav`, `.json` and `.png` directly in `app/` except `test_*`.

**Hub (`drift.py`)** owns everything: options, one `Island` per display, the cast, theme packs, updater, relay and tools.
- `Hub.loop` is the polling heartbeat. Its interval changes with activity, and `ready(name, seconds)` throttles each check.
- Slow work goes through `Hub.job(name, fn)` to a thread pool and returns on the UI thread in `Hub.receive(name, value, error)`. A job already queued under the same name is dropped. A new job needs a branch in `receive` (or in `Handy.receive`, which gets the first look at most results).
- Options live in `hub.o`, merged from `core.defaults`, `studio.extras` and `handy.extras`, then `preferences.json`. Change them with `Hub.change(key, value)`, which applies side effects, saves and refreshes.

**Notch (`island.py`)** is a hand-painted widget with spring animation from `motion.py`. `panels.py` draws the tool pages, `preferences.py`, `more_settings.py` and `catalogue.py` the settings window, `controls.py` its painted controls.

**Platform code** is in `native.py`, which defines the same functions twice under `if WIN: … else:`; add to both sides. `bridge.py` holds the smaller system features. Tests replace `native` functions with stand-ins.
- Every overlay window calls `native.overlay(self)` in its constructor, before `setGeometry`. Without it macOS hides the window whenever another app is active, and Qt makes near-fullscreen windows 20 px too small.
- Position top-edge overlays with `native.area(screen)`, not `availableGeometry()`: on a Mac it includes the menu bar strip. Compare a window against the area it asked for, never its actual `geometry()`, or `Cast.sync` can rebuild it in a loop.
- Raise overlays with `native.lift(window)`. Qt's `raise_()` activates the whole app on a Mac and takes the keyboard from the app in use.
- An installed Mac app can run the source: `/Applications/Drift.app/Contents/Resources/python/bin/python3.12` with `QT_PLUGIN_PATH` set to its `PySide6/Qt/plugins`. It has no `QtTest` and no offscreen plugin.

**Second notch**: `relay.py` receives Claude Code events from `hook.py` over a local pipe and reads Codex logs. `hook.py` is started by Claude Code itself, so it must stay standard-library only. Drift never answers a permission request by itself; no answer means the normal prompt appears.

**Characters** (`cast.py`): `Cast` picks the character, `Stage` is a transparent overlay per display, `Body` and `Chain` are the simulated actor and rope. Tricks are generators in `plays.py` (`do_<name>` for characters, `toy_<name>` for themes) that yield seconds or a condition to wait for. There are several rendering paths:
- Pixel bodies are drawn by `kinds.py`; rendered parts by `real.py`.
- `stories.py` maps each original or miniature to `stories_wild`, `stories_studio` or `stories_screen`, each with a matching `_art` module.
- Iron Man uses `armour.py` and the `suit_*` modules. He hovers (`suit_idle.py`): `Armour.float` is 1 while the boots carry him. The rope is still what the physics uses, but it stays invisible except for the tricks in `ON_THE_LINE`; after a fall or walk he returns with `suit_show.return_home`. `Gait` in `suit_walk.py` fixes pace and contact time per landing, which is what keeps planted feet from sliding, and changes them evenly in between. Whatever changes at once on foot (start, stop, turning round) goes through `Walk.change`, which fades the difference. `Stage.stride` accelerates and brakes him. In the air `suit_flight.py` decides the way (`Route`, a curve) and the posture (`Wings`): the body follows the direction it really moves in, seen from the side through `Scene.turn`, and is upright only when it hovers, climbs or brakes. Every flight goes through `Scene.fly`. Place and speed never jump: each part starts from the speed he has (`Pilot`, `Route`, `performer.Follow`), and postures are eased. `play_test.py` measures this for the ball. From the side he is his own rendered three-quarter pictures turned further column by column (`suit_views.turned`), never drawn shapes. `suit_pilot.py` draws Pip Arden, the original character inside the suit.
- `suit_display.py` holds his scenes for the whole display. They are drawn in a separate click-through window (`Theatre`), and each scene must report every pixel it paints in its `*_region` function; `iron_display_test.py` compares the result with a full repaint. `suit_director.py` maps real events to them in `REASONS`. One of them is the portal fight in `suit_battle.py`: `choose` draws the opponent, its first attack, one of the `move_*` endings and a gesture without repeating the last ones. The opponent (`suit_foes.Foe`: a drawn villain or any installed character) attacks twice through `attack_strike`, `attack_throw` or `attack_charge`; `Foe` turns these acts into frames of a sprite character's own clips (by `effect`), pose pictures of a miniature, or joint angles. Each fight is a set of `(time, value)` tracks fixed at the start, and `self.T` is where the next part begins, so a new attack or ending is one method. The portal opens while he still hovers at the notch; he notices (`seen`), leaves (`leave`) and meets the opponent at `met`, and nothing may hit before that. `portalFights` sets how often fights come between other adventures (`Director._fight_due`), independent of `displayActions`. `battleFoes` holds only the opponents the user switched on or off in `foe_picker.py`; by default everyone with rendered artwork may appear and pixel drawings may not. The picker stays one row until it is opened, and its list scrolls, so it does not grow with the collection.
- One Piece characters and imported Shimeji packs (`body == 'sprite'`) play timed clips validated by `sprite_clips.py`. `sprite_stage.py` picks the scene class from the clip's `effect`: `sword_stage`, `chef_stage`, `navigator_stage`, `sniper_stage`, `doctor_stage`, `fleur_stage`, `cyborg_stage`, `brook_stage` or `jinbe_stage`, with props in the matching `*_fx`/`*_guests` modules.
- `cast_scenes.py` runs multi-character visits.
- `screen_play.py` holds what every companion can play: the ball, stroking, the right-click menu and the shows for the whole display (`KINDS`). The selected companion performs them: a show gives a `Pose`, `performer.py` moves the companion (Iron Man on his jets, everyone else on its line), and everything it throws, draws or shoots starts at its hand (the bubbles appear by themselves, and it pops them with a beam). A show must report what it paints in `rects()`; `play_test.py` checks it.
- Shows, the ball and the portal fights use every display with a notch. `Stage.displays()` lists them with their areas in the coordinates of the stage, its own first, so other displays have places outside `0..right`. `Stage.wings` holds one more window for each: `Theatre` lets clicks through, `Field` (for the ball) passes them to the stage. A show is one game over all of them, never one per display: `Show.field` spreads things over the whole area and `patrol` moves the companion through it; a companion on a line hangs from the notch of the display it is on (`Swinger.hold`); the ball uses `Stage.ground(x)`, as every display has its own floor; and `suit_battle.arena` lets the displays take turns.
- The companion never throws the ball: it catches it, brings it to the pointer and holds it out until it is taken. Every companion watches a throw first. Iron Man flies after a ball that is far away or high up (`suit_ball.py`: `plan` picks where he meets it), everyone else runs (`screen_play.catch`). `play_ball.py` draws the ball.

Effects sample the stage or clip clock. Do not add separate timers or per-frame randomness: interrupted and replayed scenes, and the virtual clock in `build/film.py`, depend on it. Every trick must finish with the character back at the notch, which `cast_test.py` checks.

A character that raises while drawing or moving is set aside through `Cast.unfit` / `report.Unfit` so the notch keeps painting. Log caught errors with `report.caught`, which scrubs paths, links and addresses.

## Packs are data, and pushing publishes them

Themes and characters contain only JSON and PNG, never code; every value is validated on load. A new trick, body or effect therefore needs an app release, while artwork that uses existing motion can ship alone.

Installed copies read `themes/` and `characters/` from `raw.githubusercontent.com/<repo>/HEAD/`. Pushing to the default branch makes them live, and pushing `website/**` to `main` deploys the site.

- Raise a pack's `version` with every change, or clients ignore it.
- Weekly themes are generated by `build/weeks.py`; edit that file, not their `theme.json`. `desert-night`, `coffeehouse` and `rainy-rooftops` are edited directly. Then run `python build/themes.py` to rebuild the index and packs.
- After character changes run `python build/catalogue_previews.py`, then `python build/character_library.py`, and commit previews, packs and `characters/catalogue.json` together. Verify with `character_library_test.py`, `catalogue_test.py` and `catalogue_page_test.py`.
- In `characters/catalogue.json`, sprite characters belong under `companions`, not `characters`, because clients before 1.6 cannot render them.
- Never delete old archives in `characters/library/` or `characters/library.json`; older clients still use them.
- `build/starter-characters.json` lists the characters bundled with the app. They ship as pixel art; their rendered parts are a download.

Field references: `themes/README.md`, `characters/README.md` and `characters/SPRITE_ACTIONS.md` (clip format and effect timings).

## Releases

The version lives in `app/channel.json`. `PUBLISHING.md` has the full order: data and source first, then ZIPs and checksums on a draft release, installer workflows, publication, and finally the website snapshot and README links. `build/INSTALLER_PACKAGING.md` covers Setup, MSIX and DMG. The in-app updater accepts only GitHub hosts and requires a matching SHA-256.
