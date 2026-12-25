# Timed actions for imported sprites

Add an optional `drift-actions.json` beside the numbered PNGs in your sprite folder or ZIP. In Drift, open **Settings → Companion → Change** and choose **Import folder** or **Import ZIP**. Existing sprite packs work without this file.

Select the imported companion. In **Settings → Companion**, choose a title under **Imported actions** and press **Play action**. The companion drops to the ground, plays the sequence once and returns to its rope. Enable motion and use a visible notch at the top of a display.

## Folder layout

Each folder describes one companion. The same names work inside a ZIP.

```text
My sprite/
  shime1.png
  shime2.png
  shime4.png
  shime44.png
  shime45.png
  drift-actions.json
```

Drift reads `shime1.png` through `shime46.png` from ordinary Shimeji folders. Adding `drift-actions.json` in the same folder enables extra poses through `shime96.png`. You can skip numbers. Include the first image and every frame referenced by the JSON, each with visible artwork. If one ZIP contains several companions, place each action file in its companion’s own PNG folder.

## Example

The first three PNGs in this example are 32 × 32 body drawings. Frames 44 and 45 contain the portrait. The action holds frame 1 for 100 milliseconds, switches to frame 2 for 70 milliseconds, then returns to frame 1 for 70 milliseconds.

```json
{
  "version": 1,
  "portrait": [44, 45],
  "poses": {
    "idle": [1],
    "walk": [1, 2, 1, 2],
    "hang": [4],
    "drag": [4, 2]
  },
  "anchors": {
    "1": {"foot": [16, 30], "grip": [8, 6]},
    "2": {"foot": [16, 30], "grip": [8, 6], "carry": [24, 13]},
    "4": {"foot": [16, 30], "grip": [8, 6]}
  },
  "actions": [
    {
      "id": "salute",
      "title": "Salute",
      "walk": 12,
      "effect": "cheer",
      "cue": 1,
      "frames": [[1, 100], [2, 70], [1, 70]]
    }
  ]
}
```

## Choose movement frames

The optional `poses` object lets you choose frames for `idle`, `walk`, `hang`, `climb`, `drag`, `air` and `sit`. You can also supply `front`, `side`, `reach`, `crouch`, `land` and `greet`. Set only the movements you want to change. Drift uses its usual Shimeji frame choices for the rest.

Each list contains 1 to 32 integer frame numbers. Every number must refer to a visible PNG in the same folder. You can repeat a number to hold a pose longer. Drift controls the movement speed. Use `actions` to specify exact durations.

The `angler` and `gust` effects can use separate prop artwork. In `poses`, give the `fish` and `hat` keys a list containing the respective prop’s frame number, such as `"fish": [93]` and `"hat": [94]`. Draw each prop by itself on a transparent canvas.

## Add movement and a timed effect

On an individual action, `walk` sets the travel distance in body units. Use an integer from 8 to 72. The `walk` list under `poses` separately chooses the artwork for each step.

To trigger a built-in effect, choose an `effect` and set `cue` to a sample index in the action’s `frames` list. Counting starts at zero. In the example, cue 1 triggers the cheer when the second sample begins, 100 milliseconds into the sequence. Leave out both fields for an action without an effect.

Available effects include `impact`, `sleep`, `snack`, `cheer`, `balloon`, `barrage`, `angler`, `treasure`, `resolve`, `rocket` and `gust`. Match your poses to the effect and place its cue at the key moment, such as the instant a punch lands.

## Set a separate notch portrait

The optional `portrait` pair lists the open-eyed frame first and the closed-eyed frame second. In the example, `shime44.png` and `shime45.png` provide the two expressions. Both PNGs must contain visible artwork and have identical canvas dimensions. Keep the face at the same position in each, including transparent padding. Drift mirrors both complete canvases and scales them to fit 96 × 96 pixels, so changes to the eyes leave the rest of the face in place.

If you leave out `portrait`, Drift crops the visible artwork from `shime1.png` and uses it for both expressions. You can use `portrait` and `poses` independently. Each action file still requires at least one timed action.

## Keep the artwork in place

Measure points on the original PNG **before** mirroring or resizing. Use `[x, y]` in pixels from its top-left corner, increasing rightward and downward. The outer edges run from `[0, 0]` to `[width, height]`. Fractional coordinates are allowed. Drift mirrors the artwork and its points together.

| Optional point | Where to put it |
| --- | --- |
| `foot` | Where the sprite touches the ground. Drift aligns this point to its floor. The default is the horizontal centre of the image at the bottom of its visible artwork. |
| `grip` | Where the rope should touch the sprite. Mark the same physical spot in every hanging frame to avoid jumps. |
| `carry` | Where a supported prop attaches, usually the palm. The point alone does not create a prop. |

Use unpadded frame numbers as keys, such as `"4"` for `shime4.png`. Leave out any unused points or the entire `anchors` object. Drift bases all frame sizes on the first PNG. For an outstretched arm or long prop, widen that frame’s canvas, draw the body at its usual scale and mark the foot position on the wider canvas. If a grip or carry point falls outside the renderer’s range of ±32 body units on either axis, check for a mismatched canvas or a much larger pose.

### Timing the longer scenes

The player chooses which way to face based on the space available, then walks back to the notch after each scene. The seven effects below control movement themselves. Omit `walk` for these scenes. Use the following lead and tail times so the whole effect stays visible. The cue is the start of the indicated frame.

| Effect | Lead time | Cue | Time after cue |
| --- | --- | --- | --- |
| `balloon` | 1.25 s | First recoil pose. Put a `carry` point on the inflated belly of the preceding pose. | 1.90 s |
| `barrage` | 1.45 s | First hit. Strike seven times at 180 ms intervals and finish at 1.55 s. Set `carry` on the striking fists. | 2.45 s |
| `angler` | 2.80 s | The fish leaves the water. Put `carry` on each fist holding the rod before this cue. | 2.40 s |
| `treasure` | 2.40 s | Chest opens. The food reaches the mouth at 1.36 s. | 3.55 s |
| `resolve` | 2.10 s | Release the shockwave to scatter the three wisps. | 2.25 s |
| `rocket` | 0.90 s | Lift off toward the notch. Set `carry` between raised hands. Land at 1.58 s. | 2.00 s |
| `gust` | 0.84 s | Hat flies off. Give chase at 0.49 s and catch the hat at 2.05 s. | 3.70 s |

### Sword and crew scenes

The included sword routines work with single-character imports. The player can add a visitor when the matching companion is available. In a portable preview, specify the visitor ZIP with `--guest`. The guest remains a separate import. The player handles the entrances, props, hit tests and exits locally.

| Effect | Lead time | Cue | Time after cue |
| --- | --- | --- | --- |
| `crosscut` | 1.70 s | Cross the lantern. The rock separates after the dash. | 2.00 s |
| `drawcut` | 1.80 s | First slash. Sheathe at 1.04 s to release the bamboo. | 2.40 s |
| `vortex` | 1.70 s | Begin the airborne rotation. Align the feet below the pivot. | 2.50 s |
| `asura` | 1.90 s | Strike with three silhouettes. The optional `echo` pose gives the two accompanying stances. | 2.00 s |
| `inferno` | 2.20 s | Hold the forward blade until 0.99 s. Mark the leading tip with `carry`. | 2.70 s |
| `nap` | 2.50 s | Startled wake-up. Settle back down at 1.40 s. | 3.00 s |
| `weights` | 2.35 s | Barbell touches the ground. Repeat at 1.66 s. | 2.80 s |
| `lost` | 2.60 s | Enter the gate, reappear at 2.60 s and walk back. The portable player uses the nearest other display when available. | 4.52 s |
| `practice` | 2.40 s | Strike while a visitor reaches for lunch. Notice the theft at 1.32 s. | 3.00 s |
| `polish` | 1.50 s | Finish the first wipe, then inspect the tip. | 2.30 s |
| `toast` | 1.60 s | First sip. Raise the cup at 1.61 s. | 2.80 s |
| `relay` | 2.40 s | Split the incoming meteor. A visitor can deliver the opening punch. | 3.10 s |

The `map` and `puzzled` pose lists provide the guest-screen poses for `lost`. All effect names select built-in drawing routines. ZIP files cannot supply executable behavior.

## Cook and crew routines

The portable preview can take two local visitors. The desktop player looks for matching characters among the installed packs. For a cook with a `clip-trio` action, a climb becomes a race when a visitor has hang and climb poses with registered grips.

Place `carry` on the palm, pan, nozzle or toe in the active pose. Times are in seconds relative to the start of the cue frame. The player moves the character, so omit `walk` for these routines.

| Effect | Lead | Contact or action | Tail |
| --- | ---: | --- | ---: |
| `dinner` | 3.00 | Flip the pan at −2.10, catch at −1.69 and pass the plate to the cart at 0. | 3.55 |
| `buffet` | 2.50 | Serve at 0, 0.87 and 1.74. | 4.00 |
| `flambe` | 2.50 | Fire starts at 0. Drop the pan at 0.48 and aim the nozzle at 0.94. | 3.40 |
| `snackraid` | 2.75 | Wake and catch a visitor at the fridge. | 3.40 |
| `rivals` | 2.80 | Block three slashes at 0, 0.65 and 1.20. | 3.50 |
| `argument` | 2.70 | Jump over the diner at 0 and 1.24. | 4.20 |
| `trio` | 3.00 | The guests hit the mine at −0.44 and −0.18. Deliver the finishing kick at 0. | 3.90 |
| `diable` | 2.25 | Spin up and deflect the cannonball. | 2.25 |
| `ifrit` | 2.30 | Kick at 0, 0.32, 0.64 and 1.13. | 2.62 |
| `concasse` | 1.90 | Tuck, invert, then plant the heel at 0. | 2.30 |
| `tablekick` | 1.65 | Register the planted hand as the foot. Use four rotating poses at 105 ms each from −0.84 to 1.68. | 2.30 |
| `skywalk` | 2.36 | Four upward steps 0.44 s apart. Tuck at 0 and invert from 0.197 to 0.403. | 2.50 |
| `flambage` | 1.80 | Mark the high kick at 0 to redirect the shell. | 2.10 |
| `dodge` | 1.65 | Lean, duck and jump at 0, 0.62 and 1.45. | 2.75 |
| `prep` | 2.40 | Chop every 0.22 s from −1.9, then season the dish at 0. | 3.40 |
| `coffee` | 1.60 | Mark the cup for steam during the first sip. | 2.93 |
| `shine` | 1.90 | Register the shoe for the polish glints. | 2.09 |
| `hearts` | 1.50 | Start the first of two hops. | 2.443 |

## Navigator and weather routines

Three guests can appear together. In the Windows preview, pass a separate `--guest` argument for each ZIP. The desktop app finds the installed cook, captain and swordsman by their paired action IDs. A navigator with the `clip-squall` action can race up to two of them on the ropes. Installing the navigator also adds a visitor to the cook’s `hearts` routine.

Use `carry` for the active staff tip, clenched umbrella hand, palm or compass. The `echo` list supplies optional silhouettes for mirages. Aim the sprite right and leave walking to the player. All times below are in seconds relative to the cue.

| Effect | Lead | Main cue | Tail |
| --- | ---: | --- | ---: |
| `smitten` | 3.00 | The cook offers flowers. Mark the palm at 1.00, raise it at 1.54 and sip from 1.98 to 2.86. | 4.60 |
| `thunder` | 2.60 | Point the staff toward the mast when lightning strikes. | 3.00 |
| `squall` | 2.50 | Shelter the group with the umbrella grip until 3.71. | 4.60 |
| `mirage` | 2.50 | Four copies orbit the caster and dissolve by 2.95. | 3.50 |
| `stolen` | 2.60 | Catch the fruit thief with a bolt. | 3.60 |
| `cyclone` | 2.00 | Begin the airborne staff spin. | 3.30 |
| `wrongway` | 3.00 | Point right. The visitor runs left. | 4.00 |
| `rain` | 2.00 | Hold the umbrella until 1.61. Flowers follow the storm. | 3.60 |
| `gustsword` | 2.00 | Release the wind arc toward the serpent. | 2.60 |
| `hoard` | 2.40 | Open the chest. | 3.55 |
| `forecast` | 2.10 | Check the compass. The weather reaction runs from 0.82 through 2.46. | 3.20 |
| `parasail` | 2.15 | Lift off with the umbrella. Release at 2.03. | 3.789 |
| `climatact` | 2.40 | Make hot, cold and electrical bubbles orbit the staff. | 3.30 |
| `chart` | 2.002 | Look through a spyglass to follow the star chart. | 3.113 |
| `siesta` | 2.40 | Sleep under the parasol. | 3.75 |
| `berry` | 1.80 | Drop coins at 0, 0.62 and 1.26. | 3.00 |
| `shopping` | 2.15 | Catch the stack and juggle the boxes. | 3.10 |
| `brush` | 2.00 | Mark the tip of the hairbrush. | 2.59 |
| `compass` | 1.60 | Track the local pointer with the compass needle. | 3.00 |

The offline player’s **Preview weather** submenu plays one of six sample conditions. The full app uses the cached conditions from the configured weather city. With weather disabled or unavailable, the navigator checks her compass. The effect makes no network requests. In the supplied pack, the weather poses are 37 for snow, 72 for sun, 73 for clouds, 75 to 77 for a storm, rain or wind, and 81 for a clear night.

## Slingshot and crew routines

The Usopp set uses 20 actions plus the shared rope race. Four visitor ZIPs can accompany the main pack. Pass one `--guest` for each visitor in the portable player. The app looks up Luffy, Zoro, Sanji and Nami by their action IDs. If a visitor is absent, the lead still plays the routine.

On shooting poses, set `grip` on the forward fist and `carry` on the pouch. The last sample before the cue holds full draw. The cue starts the release. Keep the forward fist steady for the first 0.10 seconds while the bands contract. The projectile then leaves the fork. On balancing poses, set `carry` on the tip of the nose.

All times are seconds relative to the cue. The first and last columns of numbers give the lengths of the two parts of the reference clip.

| Effect | Before | Cue and action | After |
| --- | ---: | --- | ---: |
| `kabuto` | 2.50 | Release the first shot. Release again at 1.40 to hit the mirror and then the bullseye. | 4.10 |
| `rubberlaunch` | 2.70 | Luffy lets go. Land at 1.28 and turn to face him. | 3.80 |
| `firebird` | 2.50 | Turn the projectile into a bird and follow its flight into fireworks. | 3.60 |
| `candy` | 2.80 | Mark the palm. Luffy takes a pellet and breathes fire at 1.22. | 3.80 |
| `greens` | 2.50 | Plant the seed and dodge the two bites. | 4.00 |
| `beetle` | 2.60 | Let a beetle land on the nose and fly to Luffy’s hat at 1.20. | 4.10 |
| `wolf` | 2.50 | Send a clockwork wolf through a wall. | 3.50 |
| `talltale` | 2.60 | Tell Luffy a sea monster story. | 4.30 |
| `triple` | 2.50 | Split one shot across three moving targets. | 3.00 |
| `stray` | 2.50 | Wake Zoro with the shot, then sprint away at 1.83. | 3.80 |
| `sniperking` | 2.70 | Put on the mask at −1.57 and leap at the cue. | 4.00 |
| `treasurehit` | 2.50 | Hit the chest and brace for Nami’s lightning at 2.89. | 4.20 |
| `kitchen` | 2.50 | Make Sanji’s stove flare up. | 3.50 |
| `shipwright` | 2.40 | Hammer at −0.56, 0 and 0.52, then launch the boat. | 4.20 |
| `haki` | 2.20 | Follow the pointer with binoculars. Frames 87 to 89 look ahead, up and down. | 3.50 |
| `workshop` | 2.40 | Wind up a runaway machine. | 3.60 |
| `banner` | 2.40 | Mark the brush tip and reveal the flag. | 3.30 |
| `balance` | 2.10 | Toss a ball onto the nose. Lose balance at 1.33. | 3.40 |
| `hide` | 2.00 | Pretend to sleep as the drone passes overhead. | 3.40 |
| `grapple` | 2.20 | Launch the hook. Use hanging poses 5 to 8 with a registered grip on each. | 5.00 |

The hook uses the nearest other enabled display with a visible notch. With only one display or mirrored screens the rider swings locally. A second stage draws the crossing from 0.89 to 2.96, then the home stage resumes drawing. Dragging the character cancels the routine.

## Doctor routines and transformations

The doctor pack has 20 actions and the shared **Crew rope race**. It uses 94 full-body images and two notch portraits. The portable player accepts up to nine separate visitor ZIPs, one per `--guest`. The main app looks up visitors in the installed library. Chopper's race gives priority to Luffy and Usopp.

The rope catches the antler on hanging and greeting poses. Set `grip` where the antler meets the hand or cap. For medical poses set `carry` on the instrument itself. A roll, bottle and stethoscope each have a different point of contact. All coordinates are measured on the source PNG. The player accounts for which way the character faces, and scales the art around the registered feet.

A quick throw after pulling the rope free triggers Guard Point. At release, speeds above 380 logical pixels per second select frames 74 to 76 for inflation, bounce and compression. A gentle drop keeps its regular landing. Grabbing during a routine restores the usual scale and hands control back to the pointer.

Times below are in seconds, relative to each action’s cue.

| Effect | Before | What to align | After |
| --- | ---: | --- | ---: |
| `monster` | 2.30 | Bite, grow, roar, slam at 2.10 using the fist on frame 57, then shrink. | 5.14 |
| `ballthief` | 2.50 | Luffy takes the ball at the cue. Catch it again at 3.03. | 4.402 |
| `invention` | 2.55 | The machine pops at −1.50. Bandage Usopp from 0 to 1.85. | 4.35 |
| `guardpoint` | 2.30 | Puff up, bounce and deflect three shots. | 4.636 |
| `praise` | 2.00 | Synchronize four little dance steps with the crew’s applause. | 4.00 |
| `heavylift` | 2.30 | Align the center of the bar to the midpoint between the hands in poses 50 and 51. | 4.48 |
| `sleepyexam` | 2.00 | Listen at Zoro’s chest until 1.60, then hop back. | 4.28 |
| `gallop` | 2.30 | Jump both markers on the deck in Walk Point. | 4.431 |
| `raincold` | 2.45 | Offer Nami the bottle from 0 to 1.65. | 4.25 |
| `horncharge` | 2.30 | Launch the crate with an upward head flick at 1.60. | 4.39 |
| `triage` | 2.45 | Listen until 1.25, then bandage Luffy until 2.15. | 4.30 |
| `kungfu` | 2.30 | Two punches land at 0.56 and 0.94, followed by a kick at 1.82. | 4.50 |
| `candyfloss` | 2.00 | Mark the muzzle through 2.25 to attach the cotton candy. | 4.00 |
| `tinyride` | 2.10 | Luffy and Usopp lift a stretcher. Use baby poses 93 to 96. | 4.20 |
| `brainpoint` | 2.05 | Move the pointer to guide the scanner within the stage. | 3.50 |
| `hatdrop` | 2.00 | Land at 0 and pull the brim down over the eyes. | 3.50 |
| `hiding` | 2.00 | Peek around the wrong side of a ship’s mast. | 3.80 |
| `fever` | 2.00 | Examine a toy laptop. The animated gauge uses no hardware data. | 3.30 |
| `backpack` | 2.00 | Fall asleep with the medical bag and dream of candy. | 4.00 |
| `rumble` | 2.30 | Play the transformation relay and finish with a tired baby pose. | 5.40 |

## Flower hands and crew visits

Robin has 20 timed actions. Her separate rope race invites Luffy and Chopper first. The preview accepts nine visitors. In Drift, install each visitor separately. Missing guests use solo effects. All actions use the local simulation clock. Set the cue to the first frame in the action's second phase.

Frames 23 and 24 are open and closed portraits. Frames 73 through 84 are props. Give each prop a `grip` at the center of its flower and a `carry` contact on its fingertip, palm, pinch or knuckle. The renderer grows the hand from its flower toward the contact point. In order, these poses are spread fingers, flat hand, grip, fist, palm up, palm down, index finger, pinch, V sign, claw, cupped palm and thumbs up. Keep both horizontal palms facing right in the rendered pose. Drift mirrors these along with Robin.

Seconds below are relative to the cue. The complete timing is in `drift-actions.json`.

| Effect | Before | What to align | After |
| --- | ---: | --- | ---: |
| `seis` | 2.30 | Cross arms on frames 27 and 28. Open into the six-hand fan. | 4.38 |
| `headpats` | 2.20 | Kneel on 61 to 63 and pat Chopper's hat. | 4.71 |
| `lunchtrap` | 2.55 | Block Luffy's reach, let go at 0.79 and throw him lunch at 2.21. | 4.56 |
| `demonio` | 2.30 | Transform on 57, spread wings on 58 and land at 2.09 on 60. | 4.565 |
| `puppets` | 2.40 | Use 69 to 71 for the show with Luffy, Chopper and Usopp. Bow on 72. | 5.75 |
| `gigantesco` | 2.30 | Catch the falling parcel at 0.93. | 4.66 |
| `tickles` | 2.40 | Alternate the hands until Luffy tips over. | 4.389 |
| `wings` | 2.30 | Play five wing beats in 3.62 seconds and land on 56. | 4.40 |
| `cradle` | 2.20 | Rock Chopper to sleep on two hands. | 4.66 |
| `cuerpo` | 2.30 | The double meets the hand on 26 at 2.12. Set its fingertip contact. | 4.27 |
| `wrongturn` | 2.20 | Redirect Zoro with moving signposts. | 4.60 |
| `heartcatch` | 2.20 | Catch Sanji's hearts. Extend the hands at 2.23. | 4.58 |
| `chartroom` | 2.30 | Share the chart with Nami on 85 to 88 and watch for treasure. | 4.63 |
| `poneglyph` | 2.30 | Put the contact at the brush tip on 90. Switch to the loupe on 91. | 4.60 |
| `petaljump` | 2.30 | Visit the nearest other visible Drift display from 0.40 to 2.85, or cross the current screen. | 4.30 |
| `stairs` | 2.30 | Play 93 to 96 three times, planting a foot every 0.40, then leap down. | 4.56 |
| `cursorbloom` | 2.30 | A hand reaches toward the pointer without moving it. | 4.36 |
| `booknap` | 2.30 | Sit on 45 to 46, doze on 47 and stretch on 48. | 4.605 |
| `cafe` | 2.30 | Set the cup rim as the contact on 41 to 44 for steam. | 4.51 |
| `milfleur` | 2.30 | Lift Robin on a palm between 0.28 and 3.73 as the garden grows. | 5.00 |

## Cyborg workshop and shipbuilding

Franky's pack contains 25 timed routines and a separate rope race with Usopp and Luffy. The Windows preview bundles all seven visitor packs. In the desktop build, import the crew separately. If a guest is missing, Franky can still play the routine.

Each action has 2.40 seconds before the cue and 4.90 seconds from the cue to the end. The cue marks time zero. The controller times each hit, jump and change of equipment from the same clock that selects the sprite. Use the authored foot markers for the body. On frames 5 to 8 the grip attaches the raised fist to the rope. Frames 23 to 24 are the two notch portraits. Frame 32 is the separate mechanical fist.

| Effect | Timing or interaction |
| --- | --- |
| `superpose` | Meet the red star halves on frames 27 and 28. The second salute starts at 2.15. |
| `cannonwork` | Usopp helps build the cannon. Light the fuse with the torch on 54 and recoil at 0.96. |
| `strongright` | Connect the socket on 31 to the plug on 32. Strike the bell at 0.40 and 2.73. |
| `misbutton` | Luffy hits the switch. Fire both palm jets from 0.43 to 2.52 on 46. |
| `radical` | Charge at the palms, then hit the drone at 0.50. Use the palm contacts through recoil. |
| `roboeyes` | Chopper watches the armor lock into place. Grow through 1.08 and shrink by 4.15. |
| `shoulders` | For 93 to 96, put carry on the left shoulder and grip on the right as viewed. The riders hop off at 3.18. |
| `weaponsleft` | Fire from the forearm on 35 and 36 at 0.12, 0.57 and 1.02. |
| `shipyard` | Assemble the hull and sails. Launch the ship at 1.45. |
| `coupvent` | Mark the pipe opening on 43. Catch the recoil at 0.41 and land at 1.48. |
| `crossedwires` | Chopper and Usopp reverse the switches. Franky walks backwards between 1.28 and 3.25. |
| `general` | Equip armor on 73 to 76, punch, jump and land at 3.04 on 80. |
| `skybridge` | Weld before zero. Run along the bridge and fly to the nearest other enabled display, or stay on the same display. Return at 2.75. |
| `stoneface` | Try three hairstyles on Robin. She holds her reaction until 2.70. |
| `hairdial` | Press the nose on 65. Change hair at 0, 0.83 and 1.66. |
| `receipt` | Present the drone, then react to Nami's invoice at 2.36. |
| `superchef` | Upgrade Sanji's oven. Use the top of the hair as the landing point on 57 and 59. |
| `skywalksteel` | Step up one platform every 0.40 seconds using 85 to 88. Leap down at 2.98. |
| `gps` | Hand Zoro a navigator. The compass spins at 2.65. |
| `repair` | Set carry on the exposed gears of 81 to 84. Spark when the tool slips. |
| `notchweld` | The telescoping torch follows the moving underside of the notch from the tip on 53 to 54. |
| `colacell` | Reveal the cola compartment, drink and refill the gauge. |
| `speakers` | Pulse from both speaker centers on 69 to 72 in quarter-second steps. |
| `delivery` | Catch the parcel on 89 at 0.72, then send it to the notch. |
| `jetpack` | Roll during flight and reverse course. Use both palm nozzles for 46 to 47 and the rear one for 48. |

The full desktop build reacts to playback starting, a completed download, and an unplugged battery crossing into the low range (15% or below). Respective media, downloads and power settings must be on. Reactions respect motion, quiet time, idle and companion settings. They use existing status signals. The portable preview plays the same scenes from its menu without listening for desktop events.

## Brook

The Soul King preview includes 25 routines and **Crew rope race**. Eight optional guests play their own roles. In the full app, import the visitor ZIPs separately. For the preview player, pass one `--guest` argument per visitor. The Windows preview archive already contains the cast.

Start the opening poses 2.4 seconds before the cue and run the second phase for 4.9 seconds. Times below are in seconds relative to this cue. The packaged manifest has the frame-by-frame timing.

| Effect | Choreography |
| --- | --- |
| `soulking` | Strum, jump at 1.60, slide at 2.36 and take a bow. |
| `wigtheft` | Luffy borrows the afro at 0. Chase him and put it back on at 3.56. |
| `soulflight` | Send a spirit out of the seated body. Wake at 3.60. |
| `skulltest` | Hand Chopper the skull for a musical checkup. Laugh at 2.50. |
| `soulsolid` | Freeze a moving target. Shatter the ice at 2.36. |
| `ampoverload` | Franky's amplifier blows Brook backwards at 1.05. Land at 2.21. |
| `humming` | Dash past bamboo before the delayed cut at 1.78. |
| `iceduel` | Clash with Zoro at 0 and 1.13, then jump into a downward slash at 2.15. |
| `iceglide` | Skate out, spin in the air at 1.44 and skate back. |
| `ghostreader` | Robin catches the spirit in a lamp. Wake at 2.48. |
| `scatterbones` | Slump and fall apart. Pieces start snapping back at 3.46. |
| `ghoststorm` | Nami answers the haunting with lightning. Straighten the hat at 3.74. |
| `afropanic` | Puff up the hair, rain on it, scorch it and fix it. |
| `milkservice` | Accept Sanji's bottle at 0. Lift it at 0.61 and finish at 1.95. |
| `yohoho` | Laugh the skull loose and catch it at 2.70. |
| `campfire` | Interrupt Usopp's story with a ghost. |
| `milkheal` | Drink a glass of milk and shed healing sparks. |
| `ghostvisit` | Leave the skeleton at home while the spirit visits the next display. On a single display, loop locally. |
| `hookedcane` | Catch the bottom of the notch at 0.05 and pull until 2.26. |
| `serenade` | Alternate the violin bow under a crescent moon. |
| `midnightshow` | Set the clock to midnight and summon four singers. |
| `crewjam` | Dance with all eight guests. Spirits fill any open places. |
| `rebuild` | Charge up the fallen skeleton and reassemble it. |
| `spotlight` | Dance under a light that follows the pointer inside the scene. |
| `skulljuggle` | Toss the skull, a bone and a shoe. Catch at 3.56. |

Measure `foot` on the support line, `grip` at the rope hand, and `carry` at the prop contact. The sword uses the tip, the guitar uses the strings, and the cane uses the hook. Frame 50 uses both hand points. Frames 52, 57 to 60, 65 to 72 and 76 are separate parts or spirits. The notch uses portraits 23 and 24.

In the full app, playback starting, low battery at or below 15% while unplugged, plugging in, starting a focus session and reaching local midnight can trigger the concert, collapse, rebuild, violin and ghost choir respectively. The portable preview plays these scenes from its menu. Music scenes are silent and leave the user's audio alone.

## Jinbe

The helmsman has 25 timed routines and a separate crew rope race. The Windows preview bundles all nine guests. To make a custom player, pass each visitor as a separate `--guest` ZIP. In the desktop build, import crew packs separately. The scenes still run when no guests are installed.

Each clip has a 2.4 second lead-in, followed by 4.9 seconds of action. Times below are seconds from the cue. The player samples water and sprite motion on one clock. It never executes code from the ZIP.

| Effect | Movement and timing |
| --- | --- |
| `karate` | Bow, plant both feet, strike at 0, 0.69 and 1.65, then slam down at 2.18. |
| `bottomless` | Luffy drinks the stream, inflates and sprays it back at 1.74. |
| `brickfist` | Crack the training wall and follow through with a second punch at 1.43. |
| `splitwave` | Zoro cuts the crest but the falling water still gets him. |
| `waterbullet` | Throw three shots at moving targets at 0, 0.99 and 1.93. |
| `steamkick` | Sanji evaporates the jet with a flaming kick. |
| `whirlthrow` | Scoop, wind up and throw the current over one shoulder. |
| `stormtide` | Nami strikes a rising wave with lightning. |
| `waterguard` | Reflect three flying fish with a sphere of water. |
| `watersling` | Usopp fires a water balloon and gets caught in the spray. |
| `surfbreak` | Swim across the desktop and leap clear of the surface. |
| `bubbleride` | Give Chopper a ride over Jinbe's topknot. |
| `stillwater` | Float above a quiet pool. Nod off and wake up. |
| `readingpool` | Keep Robin dry inside a bubble while fish bounce off. |
| `hightide` | Fill a battery with water and throw a double wave. |
| `backfire` | Launch Franky with the recoil of his cannon. |
| `tiller` | Steer through a squall and watch the sun break through. |
| `washaway` | Brook loses his afro in the surf and catches up to it. |
| `deepdive` | Submerge, breach the other pool at 1.32, and dive home at 2.42. |
| `lifeguard` | Catch Luffy at 0.76, toss him up and catch him again at 2.89. |
| `splashdown` | Do a cannonball and throw a double splash at 1.25. |
| `tidepool` | Carry a fish in a bubble and let it go at 3.58. |
| `lookout` | Check a map, sight an island and point the way. |
| `currentride` | Ride the wave out, jump, turn and surf back. |
| `fullsail` | Steer the ship with nine visitors split across two decks. |

Use frames 1 to 12 for core actions, 13 to 22 for walking and turning, and 23 to 24 for the two notch portraits. The action sheets cover strikes (25 to 36), water handling (37 to 48), diving and swimming (49 to 60), reactions and catches (61 to 72) and navigation (73 to 84). Each `foot` marks the support line. Measure `grip` at the closed rope hand for 5 to 8. The `carry` point follows the palm, fist or prop. Keep these contacts when replacing art so the water meets the hands.

On an extended desktop, the full app can trigger the dive after the pointer moves to another enabled display and stays for 1.25 seconds. A single screen gets two local pools. Plugging in while power reactions are enabled plays High tide. Starting a focus session can play Still water. These reactions follow the companion's quiet and motion settings. The standalone player lets you select the same scenes manually.

## Format and limits

- Save one UTF-8 JSON file per set, up to 64 KiB, with `"version": 1`. Use only the fields shown above. Duplicate keys are rejected.
- Include 1 to 25 actions. Each `id` must be unique and use 1 to 18 lowercase ASCII letters or hyphens, beginning with a letter.
- Choose a printable plain-text `title` of 1 to 48 characters with no surrounding whitespace, angle brackets or line breaks.
- Each action has 1 to 128 pairs of `[frame number, milliseconds]`. Both values must be integers. Each sample lasts 16 to 1,500 milliseconds. The entire action lasts 200 to 12,000 milliseconds. Frames can repeat.
- Each image must fit within 1,024 × 1,024 pixels and 2 MB. One companion can contain at most 16 million decoded pixels. Import up to 16 sets and 40 MB of files at a time.
- Use only PNG artwork and declarative timing data. Drift ignores unrelated files such as Shimeji XML and JARs. Script fields and unknown commands in the action file fail validation.

If any action file is invalid, the import stops before adding any companion from that batch. Correct the file and import again. Importing unchanged artwork and metadata under the same name reuses the existing entry. Changing the JSON creates a separate entry so you can compare revisions.
