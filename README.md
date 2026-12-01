# Hand triangle mask

> A Blender file and sidebar that fit a sculpted two-hand triangle mask to a wearer's face from ten caliper measurements, and preview the recess the face needs.

**Status:** Fit preview and STL export verified in software. A mask made with it has been printed in PLA and worn.
**Platform:** Verified on Windows 11 with Blender 5.3.0 only.
**Download:** the model comes in the release zip on the [Releases](../../releases) page.
*Inspired by Angine de Poitrine. This is a fan-made project and is not affiliated with, or endorsed by, Angine de Poitrine.*

**Licence:** code MIT; hand model, images and documents [CC BY-NC 4.0](LICENSE-MODEL.md), personal and other non-commercial use only. See [Licence](#licence).

![Blender window showing a grey two-hand mask sitting over the brow and nose of a generic head, with the Face Fit sidebar listing view buttons, fit sliders, wrist trim and hand dimensions](assets/screenshots/viewer-both-opaque-v0.1.0.png)

*Actual capture: viewer v0.1.0, Blender 5.3.0, Windows 11, 15 November 2026.*

## Why it exists

A mask made from a sculpture only sits properly if the back of it is hollowed to the wearer's face. This project resizes a generic head to a real person's measurements, shows how the hands sit on that head, and cuts a preview of the recess so the fit can be judged before anything is printed.

## What it does

| Feature | Status | Evidence |
| --- | --- | --- |
| Open the viewer with one double-click | Verified | [Validation](docs/validation.md) run 4 |
| Resize the head from ten typed measurements | Verified | `tests/test_all.py`, checks 24 to 29 |
| Reject impossible measurements without changing anything | Verified | `tests/test_all.py`, check 27 |
| Five view modes, including see-through face and hands | Verified | `tests/test_all.py`, checks 6 to 10 |
| Wrap, toward-face and padding-gap sliders | Verified | `tests/test_all.py`, checks 14 to 16 |
| Face recess preview (Boolean cut), hands stay closed solids | Verified | `tests/test_all.py`, checks 11 to 13 |
| Cut smoothing | Verified | `tests/test_all.py`, checks 17 and 18 |
| Wrist trim, square to each wrist, with No wrist and Full wrist buttons | Verified | `tests/test_all.py`, checks 19 to 23 |
| Guide-point, name and dimension-box toggles; thumb offsets | Verified | `tests/test_all.py`, checks 30 to 33 |
| Live hand dimensions | Verified | Read in the sidebar during validation run 4 |
| Rebuild the viewer scene from the earlier Blender file | Verified | [Validation](docs/validation.md) run 5; needs a source file that is not distributed |
| Check for printing: watertight, one piece, thin walls marked in red | Verified | `tests/test_all.py`, checks 34 to 39 |
| Export each hand as STL in millimetres, with a report | Verified | `tests/test_all.py`, checks 40 to 43 |
| Export a fit-test shell for a trial print, whole or contact areas only | Verified | `tests/test_all.py`, checks 44 to 48 |
| Export three flat profile cards for a one-hour fit check | Verified in software | `tests/test_all.py`, two checks after the fit-test shell; nothing printed |
| Join the hands at the index fingers by leaning them in, with no added material | Verified | `tests/test_all.py`, section 8 |
| Strap slots for 1 inch elastic or hook-and-loop strap | Verified | `tests/test_all.py`, section 8 |
| Nostril breathing gap of adjustable size, and a nostril clearance reading | Verified | `tests/test_all.py`, section 8 |
| Export solid or as a hollow shell | Verified | `tests/test_all.py`, section 8; hollow files confirmed in PrusaSlicer |
| Check whether the two hands collide | Verified | `tests/test_all.py`, section 8 |
| Trim colliding hands so separate parts fit together | Implemented | The hands do not overlap in the model, so the trim has never had to act |
| Show print result view | Verified | `tests/test_all.py`, section 8 |
| Replace the hands with your own model file (STL, OBJ, PLY, GLB, FBX): units worked out, centred on the face and seated against it automatically | Verified | `tests/test_all.py`, section 9 |
| Wrap, wrist trim, thumb offsets and the finger join on your own model | Not supported | They are specific to the hand sculpt and are hidden while your model is loaded |
| Use a 3D scan of the face in place of the ten measurements | Verified with a stand-in scan made from the generic head | `tests/test_all.py`, section 11. No real phone scan has been loaded |
| Eye openings of adjustable width, height, spacing and height on the face | Verified | `tests/test_all.py`, section 10 |
| Sight check: what each eye can see past the mask | Verified | `tests/test_all.py`, section 10 |
| Top strap slots | Verified | `tests/test_all.py`, section 10. On the hand sculpt they cut across two fingers |
| Bridge behind the finger join, of adjustable size | Verified | `tests/test_all.py`, section 10 |
| Padding pockets at the forehead and cheeks | Verified | `tests/test_all.py`, section 10 |
| Drain holes for the hollow shell | Verified | `tests/test_all.py`, section 10. Not tried on a resin printer |
| Printer bed check (Prusa presets or your own size) | Verified | `tests/test_all.py`, section 10 |
| Weight estimate and balance warnings | Implemented | The numbers are rules of thumb and have not been compared with a printed part |
| Export lying down; STL, 3MF or both | Verified | `tests/test_all.py`, section 10; 3MF confirmed in PrusaSlicer |
| Saved fits and Reset all sliders | Verified | `tests/test_all.py`, section 10 |
| One-page fit summary | Verified | `tests/test_all.py`, section 10 |
| Advanced settings switch and collapsible sidebar sections | Verified | `sidebar-sections` screenshot |
| Splitting a part that is too big for the bed | Not built in | The check tells you; cut it in your slicer (PrusaSlicer's Cut tool adds pegs) |
| macOS and Linux | Unverified | Not tested |

## Quick start

1. Install [Blender 5.3 or newer](https://www.blender.org/download/). It is free.
2. Download the newest release zip (`hand-triangle-mask-vX.Y.Z.zip`) and extract all of it. The 3D model file is only in the zip, not in the Git repository.
3. Open the `viewer` folder and double-click `OPEN_FACE_FIT_VIEWER.bat`.
4. Blender opens showing the head and hands, with the **Face Fit** sidebar on the right.

## How to use

1. Take the ten measurements in the [measuring guide](docs/measuring-guide.md) with calipers. You end up with ten numbers in millimetres.
2. Open **Your face** in the sidebar and type each number into the **You** column. The star beside each name disappears as you replace its placeholder.
3. Click **Resize head to these numbers**. After a few seconds the **Model** column matches the **You** column and the sidebar says "Head matches these numbers".
4. Click **Transparent hands**, then adjust **Wrap** and **Toward face** until the hands sit where you want them on the face.
5. Set **Face / padding gap** to the thickness of your padding, and **Cut smoothing** to about 6.
6. Click **Show cut only** and orbit behind the hands. You see the recess your face needs.
7. Click **No wrist** if you want the wrists removed with a clean cut square to each wrist.
8. Press **Ctrl+S**. Everything is saved in `viewer/hand_mask_face_fit.blend`.
9. In **Print options**, tick what you want: **Join at index fingers**, **Strap slots**, **Top strap slots**, **Eye openings**, **Nostril gap**, **Hollow shell**. Orange shapes show where they act. Tick **Advanced settings** near the top for the fine controls.
10. Follow [first test print](docs/first-test-print.md): print the profile cards, then the fit-test shell, and hold them to the face. When it fits, click **Check for printing**, read what it says about sight, weight and the printer bed, then **Export for printing**. The STL files and a report land in `viewer/print_export/`. [Printing the final mask](docs/final-print.md) takes it from there.

If you have a 3D scan of the face, **Use a face scan instead** in **Your face** replaces steps 1 to 3. To use a different sculpture, click **Replace with new model** near the top of the sidebar and choose its file. `samples/sample_mask_blank.stl` is a plain blank to try it with.

Full manual with pictures: [docs/user-guide.md](docs/user-guide.md).

## Screenshots

| | |
| --- | --- |
| ![The generic head alone with fifteen coloured guide points, each labelled with its measurement number and name](assets/screenshots/measurement-points-v0.1.0.png) | ![The hands shown see-through so the face and its guide points are visible behind them](assets/screenshots/transparent-hands-v0.1.0.png) |
| Guide points show where each measurement is taken. | Transparent hands, for positioning the mask on the face. |
| ![Backs of the two hands seen from the wearer's side with a hollow cut into each where the face sits](assets/screenshots/cut-only-from-behind-v0.1.0.png) | ![The two hands alone, seen from in front and below, with both wrists cut off flat where the hands begin](assets/screenshots/no-wrist-from-below-v0.1.0.png) |
| Show cut only: the face recess, seen from the wearer's side. | No wrist: a flat cut square to each wrist. |

All are actual captures of v0.1.0; details are in the [visual asset register](docs/visual-assets.md).

## How it works

```mermaid
flowchart LR
    M[Ten measurements typed in the sidebar] --> R[Resize: warp the stored generic head]
    R --> H[Head and guide points]
    R --> C[Recess cutter: 2 mm voxel copy of the head]
    S[Padding gap and cut smoothing sliders] --> C
    W[Wrap, toward face, thumb handles] --> HANDS[Two hand meshes]
    T[Wrist trim slider] --> HANDS
    C -->|Boolean difference| HANDS
    HANDS --> V[What you see and the hand dimensions]
```

Everything lives in one Blender file plus one Python sidebar script. More detail: [docs/architecture.md](docs/architecture.md).

## Requirements and limitations

- Windows 11 and Blender 5.3.0 are the only combination tested. The launcher is a Windows `.bat` file.
- The model file is about 65 MB and Blender needs a few seconds for each cut update.
- The head matches ten measurements, not a scan of a face. Check the fit with a small printed test piece before committing to a full print.
- The exported STL files are confirmed sound in PrusaSlicer. A mask has been printed as two separate hands on an Original Prusa i3 MK2S; the printed result is not yet written into the [validation record](docs/validation.md). The joined mask is about 264 mm wide and did not fit PrusaSlicer's default 200 mm bed. The recess tapers to a thin edge where it meets the outside of each hand, so that edge may print slightly short.
- The hand model is for personal and other non-commercial use only. See [Licence](#licence).

## Safety

This is a costume mask, made at your own risk. The software and model come with no warranty (see the licences).

- **It is not protective equipment** and gives no protection to the face or eyes.
- **Sight:** the hands block part of your view. Run **Sight check** and try the mask on before wearing it anywhere you need to see well. Never wear it while driving, cycling, on stairs or around machinery.
- **Breathing:** keep the nostril gap open and take the mask off if breathing feels restricted or you get hot.
- **Eyes:** use a fit-test shell exported by version 0.6.1 or later; earlier versions could bulge toward the eyes.
- **Skin and edges:** sand or file sharp print edges and support marks. Pad the contact areas. Stop wearing it if your skin becomes irritated.
- **Children:** an adult should check the fit, sight and breathing before a child wears it.

## For developers

```
tests\RUN_TESTS.bat
```

runs 102 headless checks on `viewer/hand_mask_face_fit.blend` and saves nothing. Build and maintenance notes: [docs/rebuilding.md](docs/rebuilding.md).

## Documentation

- [User manual](docs/user-guide.md)
- [First test print](docs/first-test-print.md) and [printing the final mask](docs/final-print.md), step by step
- [Measuring guide](docs/measuring-guide.md)
- [Architecture](docs/architecture.md)
- [Rebuilding the viewer scene](docs/rebuilding.md)
- [Validation record](docs/validation.md)
- [Visual asset register](docs/visual-assets.md)
- [Rights and provenance](docs/rights-and-provenance.md)
- [Roadmap](docs/roadmap.md) and [changelog](CHANGELOG.md)

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md).

## Licence

- **Code** (`viewer/*.py`, `.bat` files, `build_scripts/`, `tests/`, `tools/`, `samples/`): [MIT](LICENSE).
- **Hand model, screenshots, renders and documents:** [CC BY-NC 4.0](LICENSE-MODEL.md). You may make a mask for yourself, change the model and share your changes, as long as you credit Luke Wisher and do not sell the model, files made from it or masks printed from it. For commercial use, ask first.

Details: [rights and provenance](docs/rights-and-provenance.md).

Inspired by Angine de Poitrine. Fan-made; not affiliated with, or endorsed by, Angine de Poitrine.
