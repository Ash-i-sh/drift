# Straw Hats for Drift

[Get the players and individual packs](https://github.com/Vijay-Janarthanan/drift/releases/tag/straw-hats-v1)

The standalone player includes all ten companions. Extract the entire player ZIP, then open **Drift Preview**. Click the title or right-click a companion to switch characters or pick an action. With the notch focused, Space repeats the action, Right runs the next one, 1 and 2 change size and Escape quits. The player works offline. It does not install anything or change your Drift settings.

Try Sanji’s dinner for Luffy, Nami’s forecast and Jinbe’s Full Sail. Turn off automatic adventures from the menu if you prefer to play each action yourself.

## Using the packs separately

Drift 1.5.1 only supports basic sprite imports. Use the included players for the timed routines and crew scenes. The separate collection contains ten individual sprite ZIPs. Unpack the collection once and keep each character ZIP intact. In a build with [timed action support](SPRITE_ACTIONS.md), use **Settings → Characters → Import ZIP** for each character, then **Settings → Companion → Imported actions → Play action**.

## Rebuilding the players

From the project root, with the Drift toolchain configured, run `python build/pack_preview.py --pack Luffy.zip --guest Zoro.zip --out player.zip`. Supply each additional ZIP with another `--guest` option. The Windows packager runs the bundled player's checks after building.

For macOS, first build the target runtime with `python build/bundle.py mac`. Run `python build/pack_preview_mac.py` with the same pack and guest arguments, a new output path, and `--runtime dist/Drift-Apple-Silicon.zip` or `--runtime dist/Drift-Intel.zip`. On the matching Mac, extract the result and run `"Drift Preview.app/Contents/MacOS/Preview" --check`.
