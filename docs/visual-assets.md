# Visual asset register

Platform for every capture: Windows 11 Home 10.0.26300, Blender 5.3.0, window 1920 x 1111. No image has been cropped or edited.

All images that show the hand sculpt carry the restriction in [rights-and-provenance.md](rights-and-provenance.md).

## Actual captures

Captured on 15 November 2026 from the running viewer, v0.1.0, using the neutral release copy of the model (generic head, no personal measurements) and `tools/capture_screenshots.py`. The code commit is the one that adds this file.

| Asset path | What it shows | Used in |
| --- | --- | --- |
| `assets/screenshots/viewer-both-opaque-v0.1.0.png` | The viewer as it opens: head and hands solid, full sidebar | README hero, user manual |
| `assets/screenshots/measurement-points-v0.1.0.png` | Head only with the fifteen guide points and their names | README, measuring guide |
| `assets/screenshots/transparent-face-v0.1.0.png` | Transparent face mode | Not yet used |
| `assets/screenshots/transparent-hands-v0.1.0.png` | Transparent hands mode | README, user manual |
| `assets/screenshots/cut-only-from-behind-v0.1.0.png` | Show cut only, from the wearer's side, cut smoothing 0 | README |
| `assets/screenshots/cut-smoothing-6mm-v0.1.0.png` | The same view with cut smoothing 6 | User manual |
| `assets/screenshots/no-wrist-from-below-v0.1.0.png` | Hands alone from in front and below, Wrist trim 41, cut smoothing 6 | README, user manual |
| `assets/screenshots/sidebar-measurements-v0.1.0.png` | Sidebar scrolled to the measurements table, all ten placeholders starred | Not yet used |
| `assets/screenshots/sidebar-numbers-changed-v0.1.0.png` | The same after one number is changed: its star is gone and a resize is requested | User manual |
| `assets/screenshots/print-check-v0.2.0.png` | Captured 16 November 2026 from v0.2.0. After Check for printing with Cut smoothing 6 and Wrist trim 41: red thin-wall markers on the recess edge, Print box with results. Blender's own red banner about its online asset library is visible at the bottom and is unrelated | User manual |
| `assets/screenshots/print-options-v0.3.0.png` | Captured 16 November 2026 from v0.3.0. Join, strap slots and a 12 mm nostril gap switched on: orange preview shapes over see-through hands, Print box with the options. A Blender tooltip (from the mouse pointer) and Blender's asset-library banner are visible and unrelated | User manual |
| `assets/screenshots/print-result-v0.3.0.png` | Captured 16 November 2026 from v0.3.0. Show print result after a check: the joined mask with strap slots and red thin-wall markers, Print box with results. The same tooltip is visible | User manual |
| `assets/screenshots/print-result-from-behind-v0.3.0.png` | The same result from the wearer's side | Not yet used |
| `assets/screenshots/sidebar-sections-v0.6.0.png` | Captured 16 November 2026 from v0.6.0. The sidebar in folding sections with Advanced settings ticked | User manual |
| `assets/screenshots/eye-and-strap-options-v0.6.0.png` | See-through hands with orange previews: an eye slit, side and top strap slots, padding pockets | User manual |
| `assets/screenshots/sight-check-v0.6.0.png` | The print result with those options cut, and the first check results (watertight, volume, weight, bed). The sight and balance lines are below the visible part of the sidebar | User manual |
| `assets/screenshots/face-scan-lining-up-v0.6.0.png` | A stand-in scan (made from the generic head, not a person) in green over the model head, with the scan controls | User manual |
| `assets/screenshots/face-scan-as-head-v0.6.0.png` | The stand-in scan as the head, with the hands | User manual |
| `assets/screenshots/own-model-v0.5.0.png` | Captured 16 November 2026 from v0.5.0. The sample blank loaded with **Replace with new model**: sized, centred and seated on the face, with the Mask model box and its controls. No hand sculpt is shown | README, user manual |
| `assets/screenshots/own-model-recess-v0.5.0.png` | The same model in Show cut only from the wearer's side: the recess of the nose and lips | User manual |
| `assets/screenshots/sidebar-fit-test-v0.7.0.png` | Captured 25 November 2026 from v0.7.0. Check and export with the Fit test heading and the Export profile cards button | User manual |
| `assets/screenshots/fit-test-options-v0.4.0.png` | Captured 16 November 2026 from v0.4.0. Print box with Contact areas only ticked, the Margin slider, and the result line after a real export | User manual |

Screenshots from before v0.6.0 show the earlier sidebar, a single list without folding sections. The controls they show still exist under the same names.

## Renders for the printing guides

Workbench renders of real exports from the neutral release model (generic head, starting fit), made on 25 November 2026 with v0.7.0 by a one-off script. They show the software's output, not its window.

| Asset path | What it shows | Used in |
| --- | --- | --- |
| `assets/renders/profile-cards-plate-v0.7.0.png` | The exported profile-card plate from above | First test print guide |
| `assets/renders/profile-cards-on-face-v0.7.0.png` | The three cards in their places on the generic head | First test print guide |
| `assets/renders/fit-test-shell-v0.7.0.png` | The contact-area shell, margin 8, from the front and from behind | First test print guide |
| `assets/renders/final-hands-front-v0.7.0.png` | Both exported hands with side strap slots, from the front | Final print guide |
| `assets/renders/final-hands-back-v0.7.0.png` | The same from the wearer's side, showing the recess | Final print guide |

## Measuring guide sheet

| Asset path | Type | Origin | Notes |
| --- | --- | --- | --- |
| `assets/diagrams/face-measurement-guide.png` | RENDER | Made 1 Dec 2026 with v0.8.0 by `tools/measuring_guide/` | Cycles renders of the generic head (front, side, close side) with all ten measurements drawn between the model's guide points. Plain sculpted eyeballs are added for the render only. Used in the measuring guide |

## Diagrams

Mermaid diagrams in `README.md` and `docs/architecture.md` are written from the code and the model file. They are editable text.
