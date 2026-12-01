# Printing the final mask: step by step

> For the person fitting the mask, after the [first test print](first-test-print.md). Version 0.7.0, checked 25 November 2026 on Windows 11 with Blender 5.3.0 and PrusaSlicer 2.9. **Nothing in this guide has been printed, and gluing the two hands has not been tried.** The sizes and times come from the viewer and PrusaSlicer.

You export the two hands, print them one at a time, glue them at the fingertips, then add padding and a strap.

![The two hands as exported on the generic head, from the front, with a strap slot in each](../assets/renders/final-hands-front-v0.7.0.png)

*Render of the exported hands, generic head, starting fit, side strap slots on, v0.7.0.*

| Part | Size (w x h x d) | 0.20mm NORMAL | 0.35mm FAST | Filament |
| --- | --- | --- | --- | --- |
| Left hand | 151 x 156 x 63 mm | 9 h 19 min | 5 h 12 min | 107 g |
| Right hand | 147 x 153 x 62 mm | 8 h 46 min | 4 h 53 min | 100 g |
| Both | 298 mm wide once joined | about 18 h | about 10 h | about 207 g |

*Generic head at the starting fit, sliced in PrusaSlicer 2.9.6 for an Original Prusa i3 MK2S, upright, 15% infill, organic supports, 8 mm brim, Prusament PLA. The filament includes supports. 0.20 mm layers show far fewer steps on the curved fingers.*

**One part or two?** Joined, the mask is about 298 mm wide. That is too big for a 250 x 210 mm bed, so on most printers you print the hands separately and glue them. Each hand fits a 250 x 210 x 200 mm printer. If your printer is big enough (Prusa XL and similar), tick **Join at index fingers** and skip step 9.

**You need:** about 230 g of PLA, side cutters, sandpaper (120 and 240 grit), two-part epoxy, masking tape, 5 mm foam padding, and about 60 cm of 25 mm (1 inch) strap with a buckle or hook-and-loop.

## 1. Before you start

- The [first test print](first-test-print.md) sits evenly on the face.
- No measurement in **Your face** has a star (*), and the line under them says **Head matches these numbers**.
- Leave **Wrap**, **Toward face** and **Face / padding gap** as they were for the fit test: the test was made with them.

## 2. Set the print options

![The Face Fit sidebar with Print options and Check and export](../assets/screenshots/sight-check-v0.6.0.png)

*Actual capture, v0.6.0, with more options switched on than you need.*

| Option | Set it to | Why |
| --- | --- | --- |
| Printer (top of **Check and export**) | Your printer, or **Other** with its bed size | The check says whether each part fits |
| Join at index fingers | **Off**, unless the joined mask fits your printer | 298 mm wide on the generic head |
| Side strap fixing | **1 inch strap slot** or **Cord pin holes**, **Cut it** on | Holds the mask on. Slots are 27 x 4 mm; pin holes 1.5 mm for cord. **Cut depth** above 0 makes a blind, glue-in pocket from the back |
| Nostril gap | **0**, unless the check says the mask is closer than 6 mm | 22 mm clear on the generic head |
| Hollow shell | **Off** on a filament printer | Solid with low infill is lighter and quicker. Hollow is for resin |
| Eye openings | Your choice | On the generic head each eye sees about 80% past the hands, straight ahead clear |
| Top strap slots | Your choice | Only if the mask slides down. The slots cut across two fingers |
| Padding pockets | Your choice (needs **Advanced settings**) | Seats for foam pads at the forehead and cheeks |

## 3. Check for printing

1. Click **Check for printing**. It takes 20 to 40 seconds.
2. Compare the lines under it with this table.
3. At the top of the sidebar, click **Show print result** and turn the view round to see the hands exactly as they will print. Click **Both opaque** to go back.

| Line | You want | If not |
| --- | --- | --- |
| Left / Right | watertight, one piece | Do not print. Move a slider by 1 and check again |
| bed | fits | Check the printer size |
| Hands do not collide | ticked | Lower **Wrap** or **Toward face** slightly |
| Nostrils | 6 mm or more clear | Raise **Nostril gap** |
| Sight | straight ahead: clear | Turn on **Eye openings** |

Red markers along the edge of the recess are normal: the edge tapers to nothing where it meets the outside of the hand.

## 4. Save the fit

1. Open **Saved fits**, type a name, and click **Save**.
2. Click **Export fit summary** and keep the one-page sheet with the mask.
3. Press **Ctrl+S**.

## 5. Export the hands

1. Click **Export for printing**. → After about 30 seconds a folder opens with `hand_left.stl`, `hand_right.stl`, `both_hands_reference.stl` (for looking at, not printing) and `report.txt`.
2. Open `report.txt`. Under **Warnings** at the bottom it must say **none**.

## 6. Slice each hand

In PrusaSlicer (other slicers have the same settings under other names):

1. Open `hand_left.stl`. Leave it upright, as exported.
2. **Supports**: Everywhere. **Infill**: 15%. Tick **Brim**.
3. In Expert mode, **Print Settings**, **Support material**: **Style** Organic. **Skirt and brim**: **Brim width** 8 mm.
4. Slice. Drag the layer slider and check supports reach under the palm and thumb.
5. Save the project, export the G-code, and do the same for `hand_right.stl`.

## 7. Print both hands

Print one hand at a time. Watch the first layers: the brim must be flat and stuck all round. Each hand is about 156 mm tall and prints for many hours, so use a heated bed if you have one and look in now and then.

A cheaper first check is fine: one hand at 0.35 mm takes about 5 hours.

## 8. Clean up

1. Let each hand cool, then cut away the brim.
2. Cut the supports off in small pieces, working away from yourself. Wear eye protection.
3. Sand the whole edge of the recess, the strap slots and every fingertip. Nothing that touches skin may be sharp.
4. Inside the recess, sand only enough to smooth it: it is shaped to the face.

![The two hands from behind, showing the recess cut to the face](../assets/renders/final-hands-back-v0.7.0.png)

*Render, generic head, v0.7.0, from the wearer's side.*

## 9. Glue the hands together

**Not yet tried.** On the generic head the index fingertips sit about 1 mm apart when printed separately. Epoxy fills a gap that small; the strength of the joint is unknown.

1. Lay both hands face down in the triangle, the index fingertips meeting. Where the thumbs also meet, glue them too.
2. Roughen the meeting faces with 120 grit sandpaper and wipe off the dust.
3. Hold the triangle to the face once, dry, to check the hands line up as they did in Blender.
4. Put a little mixed epoxy on each meeting face, press together, and tape across the back of each joint.
5. Leave it for the full curing time on the packet. Then remove any glue that squeezed into the recess.

## 10. Padding and strap

1. Line the recess with 5 mm foam: the recess was made 5 mm clear of the face for it (the **Face / padding gap**). Start at the forehead, then the cheeks and bridge.
2. Thread the strap through the slot on each side, from the outside in, and fasten it behind the head.
3. With padding pockets, `report.txt` lists their centres.

## 11. First time on

1. Check every edge once more with your fingers.
2. Close your eyes, bring the mask to the face, and let it rest without pressing. Then open them.
3. Tighten the strap only until the mask stays put. Look ahead, left, right and down.
4. Wear it a few minutes and note anything that presses or rubs. Raising **Face / padding gap** by 1 mm makes room everywhere; a measurement change fixes one place.

## If something goes wrong

| Problem | Try |
| --- | --- |
| The hand comes loose during the print | Clean the bed, use a heated bed and a brim, and print again |
| Supports are fused to the palm | Cut them off in small pieces. For the next hand, raise **Top contact Z distance** to 0.25 mm in Print Settings, Support material |
| The glued joint snaps | Sand both faces again and use a slower-curing epoxy |
| The export folder has `mask_joined.stl` instead of two hands | **Join at index fingers** is ticked. Untick it and export again |
