# Publishing Drift

Run every command in this folder. `python` here means `toolchain/py/python.exe`, which is not part of the repository. `node` is Node.js, needed for the planner page, its demo and the download counts.

## Before opening a pull request

1. Create an empty public repository on GitHub.
2. `python build/release.py repo your-name/drift` writes its address into the app, and into the download links and the preview picture of the website. Until you do this, Drift never looks for updates.
3. Commit and push this folder. `.gitignore` leaves out `toolchain/`, `dist/` and the downloads, which are too big for Git.
4. In the repository settings, open Pages and choose GitHub Actions. `.github/workflows/website.yml` then publishes `website/` after every push to `main` that changes it.
5. For the planner window, put four files of the package `Microsoft.Web.WebView2` from nuget.org into `toolchain/webview2/`: `Microsoft.Web.WebView2.Core.dll` (for .NET Framework), `WebView2Loader.dll` (64 bit), `LICENSE.txt` and `NOTICE.txt`.

## A new version

The order matters. The website and the README link to files of the release, so **the GitHub release comes first and the website after it**. A push to `main` that changes `website/` publishes the website at once.

**1. Get it ready**

1. `python build/release.py version 1.7.1` sets the version. Set the default tag in `.github/workflows/windows-setup.yml` and `.github/workflows/macos-dmg.yml` to the same version.
2. When artwork changed, run `python build/catalogue_previews.py` and `python build/character_library.py`.
3. `python build/site_planner.py` and `python build/site_gecko.py` bring the demo and the gecko of the website up to date. With `--check` they only say what is out of date.
4. `python build/release.py` runs the tests, packs everything into `dist/` and checks the packages and the links in the documents. The tests of the planner page need Node, and the planner window is tested on a desktop that nobody sees.
5. Write the release notes in `docs/release-1.7.1.md`. That folder is not part of the repository, so link to the release on GitHub and never to the file.
6. Push the candidate to the branch `mac-check`. It runs `build/mac_test.py` on real Macs and keeps pictures of the notch over another app.

**2. Publish the source and the characters**

7. Push the source and `characters/` to `main`, but leave out `website/` and `README.md`. Drift downloads characters from `main`, so the new ones have to be there before anybody has the new version. Check that the public `characters/catalogue.json` matches yours.
8. Older versions read the same catalogue. Keep `characters/library.json`, its archives for 1.3.0, and the archives named in `build/older-bodies.json` for 1.6 and older.

**3. The GitHub release**

9. Make a draft release `v1.7.1` for the tested commit. Attach the ZIPs from `dist/` and `SHA256SUMS.txt`.
10. Run the workflows **Windows Setup** and **macOS disk images** for that tag and check all three runners. Attach `Drift-Setup-x64.exe` and the two DMGs, and make the checksums again for all seven downloads.
11. Paste the release notes and publish it. From then on, Drift offers the update.

**4. The website and the README**

12. `node build/downloads-site.mjs` reads the published release and refreshes the sizes, the counts and the pictures of the gallery. It stops if a link to a download is missing or the version differs. The titles of the download links in the README end in a size, such as `· 39.8 MB`, and the counts stand between the two `download-counts` comments. Leave both as they are.
13. Look at the website with `python build/serve.py`, also at the planner under `/planner/`.
14. Push `website/` and `README.md`. This publishes GitHub Pages. Then publish the `drift` target of Firebase, which serves drift.shutterisland.in: `firebase deploy --only hosting:drift`.

## A new theme or character

For themes, see the [theme guide](themes/README.md). For characters, see the [character guide](characters/README.md). Add a miniature’s gallery pose to `build/miniatures.json`, bump the pack version, then rebuild the previews and catalogue. Keep referenced archives available for older clients. An artwork change can ship independently when it only uses motion supported by the installed runtime.

## New recordings

| Command | Makes |
| --- | --- |
| `python build/record.py` | Every clip on the website. Add names such as `player` or `moko` for single ones |
| `python build/site_art.py` | Pictures of characters and themes, and `website/looks.js` |
| `python build/media.py` | The pictures in this README, from the clips |
| `python build/record_miniatures.py` | The 30 fps lossless README animation, recorded directly from Drift with the character packs present |
| `node build/record_planner.mjs` | The film and the pictures of the planner on the website, and `media/planner.webp`. Names behind the command make only a part, see the first lines of the file |
| `python build/site_planner.py` | The planner to try on the website, `website/planner/`, from the page Drift ships and the stand-in for Drift in `planner/test` |
| `python build/site_gecko.py` | Moko on the website, `website/assets/gecko/`, from his rendered pictures |
| `python build/serve.py` | Shows the website at http://localhost:8737 |

`build/record_planner.mjs` starts its own hidden Chrome with an empty profile and needs ffmpeg. `build/record.py` runs Drift without a window in a temporary folder. Both use invented examples, never your own data.

## The planner window

The planner is a small Windows program, `planner/host/Planner.cs`, around a page in `planner/web`. Drift starts it and talks to it over its standard input and output. There is no server and no port.

| Command | Does |
| --- | --- |
| `python build/planner_host.py` | Builds `DriftPlanner.exe` into `dist/planner-window` with the compiler that is part of Windows. Drift does it by itself when you run it from source |
| `node planner/test/server.mjs` | Serves the page with a stand-in for Drift behind it, and prints the address to open |
| `node planner/test/shoot.mjs` | Takes pictures of the page in a hidden Chrome |
| `python build/planner_data.py` | Says how large the page is, and fails above 12 MB |
| `python build/holidays.py 2026 2028` | Works out the holidays in `app/holidays.json`. Run it again before the last year comes near |

After a change in `planner/web` or `planner/test`, run `python build/site_planner.py` again, so the demo on the website shows the same planner.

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
| `python build/living_test.py` | A character as one body: which picture shows, and that rope, hat and hand fit |
| `python build/body_pack_test.py` | The download of such a character, and what an older Drift gets instead |
| `python build/alive_kit_test.py` | The guide for people who make a character, and its kit from the starter to the finished folder |
| `python build/monitors_test.py` | Dragging the character to another display |
| `python build/settings_page_test.py` | The Settings window: eight pages, the search, and every setting of 1.7.0 still there |
| `python build/companion_test.py` | The Companion page in the settings |
| `python build/one_companion_test.py` | The chosen companion is the only creature, whatever an old settings file says |
| `python build/popout_test.py`, `reopen_test.py` | A widget in its own notch, pinned widgets, and both after a restart |
| `python build/tasks_test.py`, `app/test_tasks.py` | Tasks, sentences, reminders and the window for a new task |
| `python build/lyrics_test.py` | Lyrics that follow the song, and their own notch |
| `python build/basics_test.py` | Every icon says what it does, and no question opens behind another window |
| `python build/daybook_test.py` | What is written down stays, whatever happens to the computer |
| `python build/trackers_test.py`, `home_test.py`, `year_test.py` | The rules of habits, health, goals, home, money, books, the plus and the year |
| `python build/year_tab_test.py`, `yearpages_test.py`, `yearview_test.py` | The year tab: its pages, every press, and how it is drawn |
| `python build/skyclock_test.py`, `sky_forecast_test.py` | The light of the day, the holidays and the forecast |
| `node --test planner/test/*.test.mjs` | The planner page, without a browser |
| `python build/planner_same_test.py` | Drift and the stand-in behind the demo give the same answers |
| `python build/planner_link_test.py` | The link between Drift and the planner window |
| `python build/planner_window_test.py` | The planner window itself: opening, sizes, displays, and what happens after a crash |
| `python build/planner_join_test.py` | A press in the tab shows in the planner and the other way round. About a minute |
| `python build/planner_pack_test.py` | The planner as it is packed, with its licences |
| `node --test build/site_planner_test.mjs` | The planner to try on the website |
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
