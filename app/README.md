# Using Drift

## Start

**Windows Setup** — Quit Drift from the tray and run `Drift-Setup-x64.exe`. Accept the default folder, `%LOCALAPPDATA%\Programs\Drift`, or choose an empty folder. Open Drift from Start. Future installs reuse that folder. Remove the app through Windows Settings → Apps. Settings and downloaded characters stay in your account.

**Portable Windows ZIP** — Extract the whole folder and open `Drift.exe`. Keep the `runtime` folder next to it. To switch to Setup, quit this copy first and choose a different folder. If the portable copy starts at sign-in, disable that option there and re-enable it in the installed app.

**Mac:** mount the DMG and drag Drift to Applications. The ZIP is an alternate download. Both are unsigned previews.

## Everyday

- **Open it:** move the pointer to the notch, or click it if you chose that in Settings. Move away and it folds.
- **Menu:** right-click the notch for settings, live video, displays and Quit. The tray icon does the same.
- **Volume:** scroll over the notch. Hold Shift to change the brightness where the screen supports it.
- **Files:** drag them onto the notch to park them. Drag them out, show them in their folder, copy the path or make a ZIP. Removing one from the shelf never deletes the file.
- **Pet:** pat it, feed it or play. It wears headphones when music plays and gets a book, a pencil or an umbrella when it fits.
- **Companion** — Click to wave, double-click for a ball or right-click to choose a game. Stroke the companion with the pointer to see hearts.
- **Clipboard:** switch on the history in Settings, Features. Pinned items stay after a restart, everything else goes after a day or when Drift closes. Clear history also removes the pinned ones.
- **Start at sign-in:** on Windows, Drift asks soon after the first start. If nobody answers, it asks again next time. You can change it in Settings, General.

## Downloads

A second notch follows each download and ends with Show in folder and Add to Shelf. Without the browser extension it shows the size so far. With it you also get the percentage and the time left:

1. Install the Drift extension, as described under Live video.
2. In Drift, open Settings, Files, and press Connect next to Browser extension.
3. Open Drift from the extensions menu of the browser and type the code under Downloads.

Closing the card only hides it. The download goes on.

## Files from your phone

1. Open the notch, Tools, Phone, and press Show the code.
2. Point the phone camera at the code and open the link.
3. Pick photos or files.

They land on the Shelf and in Downloads, From phone. Phone and computer need the same Wi-Fi. The link works until you press Stop, or for ten minutes after the last file. It is not encrypted, so use it at home or at work and not in a café. If the page does not open, allow Drift for private networks in the Windows firewall.

## Meetings

Open Settings, Meetings, and paste the private address of your calendar. The page says where Google, Outlook and iCloud keep it. A second notch comes up before each meeting with a Join button for Meet, Teams, Zoom, Webex and others. Meetings also show on the Calendar page, and you can put the next one in the closed notch under Settings, Notch.

Drift stores the address encrypted for your user account and asks your calendar every ten minutes.

## Tools

- **Keep awake:** press the tile to switch it on or off. Right-click it to choose 30 minutes, one hour, two or four. It ends by itself when the battery is down to 20%.
- **Copy text:** press the tile and drag over the words, in a picture, a video or any window. Esc cancels. You can switch on Ctrl + Alt + T in Settings, Files. Windows only for now.
- **Convert:** right-click a file on the Shelf, or press Convert. Photos become JPG, PNG or WebP, get smaller, or join into one PDF. PDFs become photos or get smaller. The original never changes. The new file lands next to it.
- **Devices:** battery of Bluetooth headphones, mice and keyboards, as far as Windows or macOS knows it.
- **Prompter:** write your text, press play, and it scrolls under the camera. Scroll over it to move by hand.
- **Hide from screen sharing:** Settings, Meetings. Drift requests capture exclusion. Check your sharing preview before showing private content. Coverage depends on your operating system and capture app. [Windows documentation](https://learn.microsoft.com/en-us/windows/win32/api/winuser/nf-winuser-setwindowdisplayaffinity) · [macOS documentation](https://developer.apple.com/documentation/appkit/nswindow/sharingtype-swift.enum/none)

## Claude and Codex limits

Enable **Show limits and tokens** in **Settings → Activity**, then open **Tools → AI usage**. Select Claude Code or Codex for a breakdown by model. Switch between **Today**, **7 days** and **30 days**.

Drift reads local session logs on your computer. When you open the panel, Drift can refresh public model prices from LiteLLM on GitHub. The dollar estimate excludes models without a known rate. Your actual bill may differ.

Codex records available limits and reset times in its own log. To see Claude Code limits, press **Connect** next to **Claude limits** in **Settings → Activity**. Drift adds a status line to receive the numbers and leaves any existing status line alone.

## Alerts from Claude Code

Open Settings, Activity, and press Connect. Drift adds its own entries to the Claude settings file in your user folder, keeps a backup next to it and leaves everything else as it was. Disconnect takes the entries out again.

You then see when a session finishes, waits for you, or asks to use a tool. Requests show Allow and Deny. If you do nothing, Claude asks in its own window as usual.

## Themes and characters

### One Piece

Open **Settings → Characters → One Piece** and pick any of the ten cards to download and use that companion. **Download crew** queues all missing crew members and keeps your current companion selected. You can remove individual downloads from the menu on each card.

In **Settings → Companion → Character actions**, choose a routine and press **Play action**. Try **Jinbe → All ten · Into the squall** after downloading everyone. Crew members who are on your device join visits automatically. You can still play solo with a single download.

### Your library

- **Automatic:** Settings, Appearance, Weekly themes. A new one every week, with festivals on their day.
- **Keep one:** press a tile, then Keep it. Try it on shows it for a few seconds.
- **Off:** choose None. Rain and night looks have their own switches.
- **Characters** — Right-click the notch and choose **Settings → Characters**. Select a collection, then a picture card. Drift fetches the artwork if needed and activates your choice. Cards show the required file size, download status and which character is in use.
- **Originals** — Nine pixel companions come with Drift. Click Realistic to download an alternate look. Switching back to Pixel keeps the download for later. Use the card menu to remove a download.
- **Upgrades** — Existing 1.3.0 pixel selections move to the Pixel switch on the same character. The app checks GitHub on the first visit to Characters and at startup when theme sync is enabled. It updates installed packs with newer versions. An interrupted download leaves your last working copy in place.
- **Offline** — The catalog pictures, original pixel looks and previous downloads stay available. Reopen Characters when connected to retry a failed catalog check.
- **Import artwork** — Choose **Import ZIP** or **Import folder** on Characters and select a Shimeji set with numbered PNGs such as `shime1.png`. Look under Imported sprites. Drift supplies its own movement and rope physics. Packs with an optional [drift-actions.json](../characters/SPRITE_ACTIONS.md) also appear under **Settings → Companion → Imported actions**. Pick a routine and choose **Play action**. Existing sprite sets still work without this file.
- **Stories** — In **Settings → Companion**, choose a scene under **Try an adventure** and press **Play**. Iron Man has a separate set of suit adventures. The ten One Piece companions use **Character actions**. With a visible top notch on two displays, try a transfer between them.
- **Personality** — Choose **Calm**, **Playful**, **Mischievous** or **Cinematic**. Drift remembers recent adventures and friendship for each companion. New adventures join the automatic rotation as friendship grows. You can play them manually from the start.
- **Companion** — Set an outfit and adventure frequency. Choose **Play routine** for the signature action, **Play moment** for the second one, or **Surprise me** to mix things up. If a routine is playing, the newest request waits its turn. **Invite** needs a partner and **Gather the cast** needs at least three available characters in a supported collection.

## Play together

Turn on animation and keep a notch visible at the top of a display. Right-click the companion, or open **Settings → Companion → Play together**, choose a game under **Something to play** and press **Start**.

| Game | What to do |
| --- | --- |
| Throw a ball | Drag the ball and release it. Your companion catches it and holds it out near your pointer. Grab it again for another throw. |
| Bubble pop | Move the pointer through the bubbles to pop them before your companion does. |
| Star picture | Move near the stars as your companion draws a constellation. |
| Paper planes | Move the pointer into a plane’s path to make it swerve. |
| Light ribbon | Lead the ribbon with the pointer. Hold still to watch the companion draw a pattern. |

**Star picture** stays on the display where your companion starts. The other games can span displays with a visible top notch. The four screen effects let clicks pass through to your apps. Set **Screen effects** to **When asked** to start them yourself or **Sometimes** to include them between adventures.

### Superheroes

Pick a card in **Settings → Characters → Superheroes**. Right-click your companion to choose a game.

Use **Try an adventure** for individual moves. Thor lands at the bottom of the display to call lightning, throw Mjolnir or open the Bifrost with Stormbreaker. The storm fills that display. He spins Mjolnir to fly back to the notch. With another top notch available, right-click him and choose **Ride the Bifrost to the next notch**.

In **Bubble pop**, each superhero has a special move for the last group of bubbles. You can still pop a bubble with the pointer before the move reaches it.

| Superhero | Finishing move |
| --- | --- |
| Iron Man | Locks on and fires guided repulsor shots from both palms. |
| Batman | Throws Batarangs that ricochet between bubbles and return to his hand. |
| Spider-Man | Catches the bubbles in a web, pulls it tight and flips clear. |
| Doctor Doom | Closes two green force fields around the bubbles. |
| Scarlet Witch | Draws the bubbles into spirals and turns them into butterflies. |
| Doctor Strange | Opens a ring of portals that pull the bubbles through one by one. |
| Superman | Freezes the bubbles with his breath and shatters them with a sonic clap. |
| Thanos | Draws the power of all six Infinity Stones into a snap that turns bubbles to dust. |
| Thor | Charges Stormbreaker and sends lightning forking from bubble to bubble. |

**Display actions** controls automatic reactions to events such as timers and meetings for supported companions. For Iron Man, set **Portal fights** separately and use **Opponents** to choose who can appear. Turning portal fights off leaves his other display actions available.

## Character visits

1. Open **Settings → Companion → Visits and conversations**. Try **One more coffee**, **The candy test** or **One very routine drill**.
2. If a scene needs artwork, click **Download cast**. When the downloads finish, press **Play scene**. **Stop** ends an active scene.
3. Keep **Visit frequency** on **Manual only**, or choose a repeat interval. Set **Visit display** to the screen you want to use. It needs a visible top notch under **Settings → Displays**. **Dialogue bubbles** controls the captions.
4. If a companion is missing, check that animation is on, the notch is visible at the top and the card says **In use**. Chill Mode can pause scheduled visits. Use **Browse characters** in Companion to change your selection.

## Live video

**Any window:** right-click the notch, Live video, Choose a window. Drag over the picture to crop it. Keep the window open and not minimised. Protected films stay black.

**One browser tab:** install the Drift extension. Open `chrome://extensions` or `edge://extensions`, switch on Developer mode, press Load unpacked and choose the unzipped `Drift-Browser` folder.

1. Right-click the notch, Live video, Pair a browser tab.
2. Go to the tab with the video, open Drift from the extensions menu and type the code under Video.
3. Open the notch. The tab keeps the sound.

Pictures go from the extension to Drift on the same computer and nowhere else.

## Updates

When a new version is out, the second notch offers it. Press Update and Drift downloads it, checks it, replaces itself and opens again. In Settings, About you can make this automatic, change how often it looks, or switch it off.

## If something goes wrong

Open Settings, About, and press **Copy report**. It puts the Drift version, your system, the screen sizes, the options you switched on and the latest errors on the clipboard. Drift sends nothing. Links, mail addresses and the names of files and folders are left out, but read the text before you share it.

If a character cannot be drawn, the standard pet stands in for a minute and Drift tries again. When it fails twice in ten minutes it stays away until you pick it again in Settings, Characters or restart Drift.

## Where things are kept

Settings, tasks, notes, downloaded themes and characters are in `%LOCALAPPDATA%\Drift` on Windows or `~/Library/Application Support/Drift` on macOS. Pinned clipboard items are in `pins.dat`, which on Windows is encrypted for your user account. Errors are in `drift.log`. To start over, quit Drift and move the folder to a backup location.

## Good to know

- Windows shows notifications of other apps only to packaged apps, so that option may stay unavailable in both Setup and ZIP builds.
- On a Mac, music control works with Music and Spotify, and macOS asks for permission.
- Changing the brightness depends on the screen and its cable.
