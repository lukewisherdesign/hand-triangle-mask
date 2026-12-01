# First test print: step by step

> For the person fitting the mask, before printing it. Version 0.7.0, checked 25 November 2026 on Windows 11 with Blender 5.3.0 and PrusaSlicer 2.9. Nothing in this guide has been printed yet: the times and weights come from PrusaSlicer.

You print three small flat cards, hold them to your face, measure the four depth and height numbers, and only then print a thin shell of your face. The cards take about an hour and tell you whether the shell is worth printing.

**Before anything goes near your face:**

- Take off all brim and support, and sand every edge and tip.
- Close your eyes while you bring a part to your face. Do not press.
- Use a fit-test shell exported by version 0.6.1 or newer. Older ones lined the model's hollow eye sockets and could bulge back toward the eyes.

| Print | Time | Filament | How it prints |
| --- | --- | --- | --- |
| Profile cards | about 1 h | 20 g | Flat, no supports, 5 mm brim |
| Fit-test shell (contact areas, margin 8) | about 2 h 45 min | 46 g | Upright, organic supports, 8 mm brim |

*Sliced on the generic head in PrusaSlicer 2.9.6 for an Original Prusa i3 MK2S, 0.35mm FAST, Prusament PLA, 15% infill. Your head and printer will give different numbers.*

## 1. Export the cards and the shell

1. Open the viewer (`viewer\OPEN_FACE_FIT_VIEWER.bat`) with your ten measurements typed in and **Resize head to these numbers** done. Press **Ctrl+S**.
2. In **Check and export**, under **Fit test**, click **Export profile cards**. → After a few seconds a folder opens with `profile_cards.stl` and `report.txt`.
3. Tick **Contact areas only** and set **Margin** to 8. Click **Export fit-test shell**. → A second folder opens with `fit_test_shell.stl`.
4. Check the line under the button says **1 piece**. If it says 2 or more, raise **Margin** and export again.

Each export goes in its own dated folder inside `viewer\print_export`.

## 2. Print the cards

![The three cards lying flat on one plate, with one, two and three notches on their outside edges](../assets/renders/profile-cards-plate-v0.7.0.png)

*Render of the exported plate, generic head, v0.7.0.*

1. Open `profile_cards.stl` in your slicer. It already lies flat; do not turn it.
2. No supports. Add a 5 mm brim. Any layer height works; 0.35 mm is quickest.
3. Print it.
4. Cut away the brim. Sand every edge and round the pointed ends. Do not take material off the long inside edge: that edge is the part being tested.

## 3. Check the cards on your face

![The three cards in place on the generic head: one down the centre line, one across the brow, one across the cheeks](../assets/renders/profile-cards-on-face-v0.7.0.png)

*Render, generic head, v0.7.0. Orange has one notch, blue two, green three.*

Count the notches on the outside edge. In front of a mirror, close your eyes, hold each card square to your face at its place, and rest it there without pressing. Do each card twice.

| Card | Where to hold it | If you see this | Do this |
| --- | --- | --- | --- |
| 1 notch | Straight down the middle, forehead to nose tip | Gap at the bridge; forehead and nose tip touch | Raise **8 Bridge depth** |
| | | Rocks on the bridge | Lower **8 Bridge depth** |
| | | Nose tip touches first; gap at the forehead | Raise **8 Bridge depth** and **5 Nose projection** |
| | | The dip is above or below your own bridge | Measure **10 Brow to tip** again |
| 2 notches | Level, 10 mm above the brow line | Middle touches; gaps at both ends | Lower **2 Temple width** |
| | | Ends touch; gap in the middle | Raise **2 Temple width** |
| 3 notches | Level, 24 mm below the corners of the eyes | Nose touches; gaps at both cheeks | Raise **5 Nose projection** |
| | | Cheeks touch; gap at the nose | Lower **5 Nose projection** |
| | | Gap or pinch only at the outer ends | Measure **1 Cheekbones** and **3 Eye socket** again |

These are starting points, not exact rules. A gap of up to about 2 mm is fine: the mask has a 5 mm padding gap.

## 4. Measure the depth and height numbers again

Measurements **3, 5, 8, 9 and 10** shape the surface the mask sits on. If any were estimates, measure them now with calipers, following the [measuring guide](measuring-guide.md). Take two readings and use the average.

## 5. Decide

| What happened | What to do |
| --- | --- |
| The cards sit well and no number changed by more than about 2 mm | Print the shell you exported in step 1 |
| A card is clearly off, or a number changed by more than about 2 mm | Type the new numbers, click **Resize head to these numbers**, press **Ctrl+S**, and export the cards and the shell again. Print the new cards first |

2 mm is a judgement, chosen to match the card check.

## 6. Print the shell

![The contact-area shell from the front and from behind, open around both eyes](../assets/renders/fit-test-shell-v0.7.0.png)

*Render of the exported shell, generic head, margin 8, v0.7.0.*

1. Open `fit_test_shell.stl` in your slicer. Leave it upright, as exported: lying it down took longer when tried.
2. Supports everywhere, style **organic**. In PrusaSlicer, organic supports took about half the time of the default supports. 8 mm brim.
3. Print it. It is tall and stands on a narrow edge, so watch the first layers and check the brim stays down.
4. Take off all supports and brim. Sand the rim, both eye openings and the nostril edge.

## 7. Check the shell on your face

1. Check that nothing sticks into the eye openings.
2. Close your eyes, bring the shell slowly to your face, and let it rest without pressing. If anything touches near an eye, stop.
3. It should sit evenly, without rocking or gaps. Note where it touches, gaps or presses: forehead, brows, temples, nose, cheeks.
4. If it rocks or gaps, use the card table above to find the number to change, then export and print again.

When the shell sits evenly, go on to [printing the final mask](final-print.md).
