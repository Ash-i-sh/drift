# Drift release checklist

Record the commit, operating system, display setup and results with each release. See [Publishing Drift](PUBLISHING.md) for commands and packaging order.

## Companions and displays

- [ ] Start with an offline profile. Check the nine pixel originals, then download a miniature, switch characters and remove the download.
- [ ] Pat, feed and play with the companion in the notch, hide it, and bring it back from there. Nobody but the chosen companion is ever on the screen, apart from visitors.
- [ ] Try all five games. Catch a second throw, interrupt an effect and check that the companion returns to the notch.
- [ ] Check a transfer between top notches, including a display to the left or above the primary one. Try different scaling on each screen. Disconnect and reconnect a display during play.
- [ ] On Windows, move a companion window and check that it returns. On macOS, switch apps and confirm the companion stays visible without taking keyboard focus.
- [ ] Check the top edge on a MacBook with a camera housing. Verify that the notch stays below the camera and that clicks pass through effects.
- [ ] Run the catalogue and gallery checks. Compare the card pictures, names, routines and download sizes.

## Packaging and updates

- [ ] Start the packaged Windows app and both Mac builds. Test upgrading an existing installation with settings and downloaded characters.
- [ ] Verify release assets and checksums, then check the README and website links against the published release.
- [ ] Test the website in light, dark and reduced motion modes at 390, 820, 1024 and 1440 pixels.

## Regression checks

- [ ] Check alert delivery, permission prompts and reconnecting with temporary settings.
- [ ] Use a local server to exercise update discovery, verification and replacement.
- [ ] Verify theme coverage, regional festival dates and pack updates.
- [ ] Grab and throw a companion. Check that each trick ends back at the notch.
- [ ] Test notifications from other apps in a packaged Windows build.

## Open items

- [ ] Check signing for Windows and macOS before distribution.
- [ ] Test approval prompts in the Claude desktop app.
- [ ] Choose a source licence.
