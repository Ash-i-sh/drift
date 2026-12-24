# Publishing Drift

Run the commands below from the repository root. Windows releases use `toolchain/py/python.exe`. The release toolchain is separate from the repository. Set `DRIFT_TOOLS` to its location if it lives elsewhere. Some visual tests load `icons/assets/fill/cursor-fill.svg` from that directory.

## Before opening a pull request

1. Start from the latest upstream `main`. Keep the upstream repository and release version in `app/channel.json` for feature changes.
2. Run the relevant checks below. For character changes, follow the [character guide](characters/README.md) and run `node build/downloads-site.mjs --gallery` to refresh just the gallery. Use `node --test build/downloads-site.test.mjs` to compare it with the catalogue and published download snapshot.
3. Review the diff for unrelated pack rebuilds. Include the changed source, tests, artwork, matching previews, archives and catalogue together. Keep local toolchains, recordings and installers out of the pull request.
4. Describe the behavior, how to try it, which platforms you tested and any remaining gaps. The [release checklist](CHECKLIST.md) covers manual checks.

## What goes live

Installed copies read pack data from the configured repository’s default branch. Merging a catalogue change makes the new artwork available to existing clients before the next app release. Keep older archives and provide a fallback for clients without the new movement code. The [website workflow](.github/workflows/website.yml) publishes changes under `website/` on `main` and can also run manually.

## A new version

1. Set the version in `app/channel.json`. Run `python build/catalogue_previews.py` and `python build/character_library.py` from the project root. Run the catalogue, character library, companion, cast and desktop test suites. Push the candidate to the `mac-check` branch, which runs `build/mac_test.py` on real Macs and keeps pictures of the notch over another app.
2. Publish the checked data and source together. Confirm the public `characters/catalogue.json` matches your checkout. Keep the older `characters/library.json` and its archives for 1.3.0.
3. Run `python build/bundle.py` with the release toolchain. Check each ZIP, generate `SHA256SUMS.txt` and attach the ZIPs and checksums to a draft GitHub release that targets the tested commit.
4. Run the **Windows Setup** and **macOS disk images** workflows for the draft tag. Check all three runners. Download the tested Windows workflow artifact, attach `Drift-Setup-x64.exe` to the release, verify the DMGs and regenerate the checksums for all seven downloads before publishing.
5. Run `node build/downloads-site.mjs` after publication. This refreshes the gallery artwork, metadata and data snapshot. Match the release links, versions, byte sizes and fallback counts in `website/index.html` and the README. Verify the rendered pages, then publish GitHub Pages and the Drift Firebase target.

## A new theme or character

For themes, see the [theme guide](themes/README.md). For characters, see the [character guide](characters/README.md). Add a miniature’s gallery pose to `build/miniatures.json`, bump the pack version, then rebuild the previews and catalogue. Keep referenced archives available for older clients. An artwork change can ship independently when it only uses motion supported by the installed runtime.

## New recordings

| Command | Makes |
| --- | --- |
| `python build/record.py` | Every clip on the website. Add names such as `player` or `moko` for single ones |
| `python build/site_art.py` | Pictures of pets, characters and themes, and `website/looks.js` |
| `python build/media.py` | The pictures in this README, from the clips |
| `python build/record_miniatures.py` | The 30 fps lossless README animation, recorded directly from Drift with the character packs present |
| `python build/serve.py` | Shows the website at http://localhost:8737 |

## Tests

| Command | Checks |
| --- | --- |
| `python app/test_core.py` | Timers, files, displays, logs |
| `python build/theme_test.py` | Every week of twenty years, festivals on their day, every toy |
| `python build/cast_test.py` | Every trick of every character gets back home |
| `python build/verify_cast.py` | Miniature routines, group visits and settings across three stage layouts |
| `python build/play_test.py` | Ball retrieval, pointer input, screen effects and multiple displays |
| `python build/stories_test.py` | Story titles, scenes, memory and return to the notch |
| `python build/iron_display_test.py` | Portal fights, display actions, repaint areas and interruptions |
| `python build/placement_test.py` | Top edge, camera clearance and companion window placement |
| `python build/mac_test.py app` | Real Mac windows, focus, clicks and swipes with Finder in front |
| `python build/drag_test.py` | Grabbing and throwing a character, with simulated mouse events |
| `python build/alerts.py` | Claude alerts from start to finish, with temporary settings |
| `python build/update_test.py` | Finding, checking and installing an update |
| `python build/sync_test.py` | Theme downloads, the legacy character index and current miniature packs |
| `python build/dial_test.py` | Connecting when one of GitHub's addresses does not answer |
| `python build/perf.py` | How evenly frames arrive on this screen |

## Installers

See [installer packaging](build/INSTALLER_PACKAGING.md) for Windows Setup, the Microsoft Store MSIX and macOS DMGs. Keep the ZIP archives for portable installs and the GitHub updater.

## Signing

Unsigned builds can trigger warnings. For Windows, sign the release executable with a trusted code signing identity and verify the signature before packaging it. Microsoft SmartScreen also uses reputation. For Mac, sign with Developer ID and submit the app for notarization. Publish the SHA-256 checksums alongside the downloads so users can verify they received the same files.

### No-cost signing and distribution options

- **Windows in the Store.** Individual developer registration is free through Microsoft's new onboarding flow. Microsoft signs MSIX packages distributed through the Store after certification. This does not sign the GitHub portable ZIP. [Registration](https://learn.microsoft.com/en-us/windows/apps/publish/whats-new-individual-developer) · [MSIX signing options](https://learn.microsoft.com/en-us/windows/apps/package-and-deploy/code-signing-options)
- **Windows on GitHub.** SignPath Foundation offers signing for approved open-source projects. Check its license and build requirements before applying. [SignPath Foundation terms](https://signpath.org/terms)
- **macOS outside the Store.** Apple requires Developer ID for notarization. Fee waivers are available to eligible nonprofits, accredited educational institutions, and government entities. [Notarization](https://developer.apple.com/documentation/security/notarizing-macos-software-before-distribution/) · [Fee waivers](https://developer.apple.com/help/account/membership/fee-waivers)
