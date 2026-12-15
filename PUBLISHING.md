# Publishing Drift

Run every command in this folder. `python` here means `toolchain/py/python.exe`, which is not part of the repository.

## Once

1. Create an empty public repository on GitHub.
2. `python build/release.py repo your-name/drift` writes its address into the app, and into the download links and the preview picture of the website. Until you do this, Drift never looks for updates.
3. Commit and push this folder. `.gitignore` leaves out `toolchain/`, `dist/` and the downloads, which are too big for Git.
4. In the repository settings, open Pages and choose GitHub Actions. `.github/workflows/website.yml` then publishes `website/` after every push.

## A new version

1. `python build/release.py version 1.1.0`
2. `python build/release.py` runs the tests, packs all four files into `dist/` and checks them.
3. Commit and push.
4. On GitHub, create a release with the tag `v1.1.0` and attach the four zip files from `dist/`. The first line of the text is what people read in the second notch.

Keep the file names as they are. The app looks for them by name and compares the checksum that GitHub shows for each file. A release marked as a draft or pre-release is ignored.

People who chose Ask me see the offer in the second notch. With Automatic, Drift installs it when the computer has been idle for a few minutes.

## A new theme or character

No release needed. See [themes](themes/README.md) and [characters](characters/README.md), run `python build/themes.py`, commit and push.

## New recordings

| Command | Makes |
| --- | --- |
| `python build/record.py` | Every clip on the website. Add names such as `player` or `moko` for single ones |
| `python build/site_art.py` | Pictures of pets, characters and themes, and `website/looks.js` |
| `python build/media.py` | The pictures in this README, from the clips |
| `python build/serve.py` | Shows the website at http://localhost:8737 |

## Tests

| Command | Checks |
| --- | --- |
| `python app/test_core.py` | Timers, files, displays, logs |
| `python build/theme_test.py` | Every week of twenty years, festivals on their day, every toy |
| `python build/cast_test.py` | Every trick of every character gets back home |
| `python build/drag_test.py` | Grabbing and throwing a character, with simulated mouse events |
| `python build/alerts.py` | Claude alerts from start to finish, with temporary settings |
| `python build/update_test.py` | Finding, checking and installing an update |
| `python build/sync_test.py` | Downloading themes and characters |
| `python build/dial_test.py` | Connecting when one of GitHub's addresses does not answer |
| `python build/perf.py` | How evenly frames arrive on this screen |

## Installers

See [installer packaging](build/INSTALLER_PACKAGING.md) for the Microsoft Store MSIX and macOS DMGs. Keep the ZIP archives for portable installs and the GitHub updater.

## Signing

Unsigned builds can trigger warnings. For Windows, sign the release executable with a trusted code signing identity and verify the signature before packaging it. Microsoft SmartScreen also uses reputation. For Mac, sign with Developer ID and submit the app for notarization. Publish the SHA-256 checksums alongside the downloads so users can verify they received the same files.

### No-cost signing and distribution options

- **Windows in the Store.** Individual developer registration is free through Microsoft's new onboarding flow. Microsoft signs MSIX packages distributed through the Store after certification. This does not sign the GitHub portable ZIP. [Registration](https://learn.microsoft.com/en-us/windows/apps/publish/whats-new-individual-developer) · [MSIX signing options](https://learn.microsoft.com/en-us/windows/apps/package-and-deploy/code-signing-options)
- **Windows on GitHub.** SignPath Foundation offers signing for approved open-source projects. Check its license and build requirements before applying. [SignPath Foundation terms](https://signpath.org/terms)
- **macOS outside the Store.** Apple requires Developer ID for notarization. Fee waivers are available to eligible nonprofits, accredited educational institutions, and government entities. [Notarization](https://developer.apple.com/documentation/security/notarizing-macos-software-before-distribution/) · [Fee waivers](https://developer.apple.com/help/account/membership/fee-waivers)
