# Architecture

Everything described here was read from the scripts in this repository and from the model file. Nothing is proposed or inferred unless it says so.

## Pieces

| Piece | Path | Role |
| --- | --- | --- |
| Model file | `viewer/hand_mask_face_fit.blend` (release zip only) | Holds the meshes, controls, drivers and modifiers. Scene **06 - Face fit viewer** is the one the viewer uses; scenes 01 to 05 are earlier stages kept for reference |
| Sidebar | `viewer/fit_viewer_panel.py` | Registers the **Face Fit** panel and its operators, and contains the head resize |
| Launcher | `viewer/OPEN_FACE_FIT_VIEWER.bat` | Finds Blender and runs it with the model and the sidebar script |
| Build scripts | `build_scripts/` | Create scene 06 from the earlier file, in four steps. See [rebuilding.md](rebuilding.md) |
| Tests | `tests/test_all.py`, `tests/RUN_TESTS.bat` | 102 headless checks |
| Tools | `tools/make_release_copy.py`, `tools/capture_screenshots.py` | Make the neutral release copy; capture the documentation screenshots |

## Conventions

- Blender units are metres; the sidebar shows millimetres.
- The wearer's left is +X, which is the right of the screen when you face the mask.
- -Y is forward, away from the face. +Z is up.
- The hands are closed (manifold) meshes of about 475,000 vertices each and are never decimated or smoothed.

## Objects in scene 06

```mermaid
flowchart TD
    subgraph Controls
        FC[VIEW_FIT_CONTROL<br/>Wrap_mm, Nest_mm, Clearance_mm,<br/>Cut_smooth_mm, Wrist_trim_mm]
        VM[VIEW_MEASUREMENTS<br/>ten measurements]
        TD[VIEW_THUMB_Left/Right_DRAG]
    end
    subgraph Head
        GEN[VIEW_Head_and_Neck_GENERIC_mesh<br/>never modified]
        HEAD[VIEW_Head_and_Neck]
        LM[VIEW_Landmarks<br/>15 guide points]
        CUT[VIEW_Face_Cutter<br/>hidden]
    end
    subgraph Hands
        LH[VIEW_Left_Hand]
        RH[VIEW_Right_Hand]
        WP[VIEW_Wrist_*_pivot and _cutter<br/>hidden]
    end
    VM -->|Resize button| HEAD
    GEN -->|warp| HEAD
    HEAD -->|2 mm voxel copy| CUT
    VM --> LM
    FC -->|drivers| CUT
    FC -->|drivers| LH
    FC -->|drivers| RH
    FC -->|drivers| WP
    TD -->|hook| LH
    TD -->|hook| RH
    CUT -->|Boolean: Face recess PREVIEW| LH
    CUT -->|Boolean: Face recess PREVIEW| RH
    WP -->|Boolean: Wrist trim| LH
    WP -->|Boolean: Wrist trim| RH
```

## Head resize

Code: `build_warp` and `resize_head` in `viewer/fit_viewer_panel.py`.

Each guide point stores its position on the generic head in the property `generic_location`. A resize reads the ten numbers from `VIEW_MEASUREMENTS`, builds a warp from the generic guide points, applies it to a fresh copy of the generic mesh, moves the guide points with it, and rebuilds the recess cutter. Because it always starts from the generic mesh, resizes do not accumulate.

| Direction | What the warp does |
| --- | --- |
| Left to right | `x' = x * s`. `s` is the head-width ratio far from the face, and a Gaussian radial-basis field (sigma 30 mm, in 3D) makes it pass exactly through the cheekbone, temple, eye-socket and head-width ratios at their guide points |
| Up and down | One ratio between chin and nose tip, another between nose tip and brow, solved so Face height and Brow to tip are both exact. Above the brow and below the chin the ratio is the mean of the head-width and head-depth ratios. Transitions are blended over 20 mm |
| Front to back | The head-depth ratio everywhere, plus a local stretch of the nose in front of the cheek plane (exact for Nose projection and Head depth). Then a second radial-basis field (sigma 20 mm) moves the nose bridge and eye-socket edges to their measured depths while pinning the nose tip, cheek plane and brow |
| Fixed | Nose tip front to back, the eye line in height, the centre line left to right. This keeps the hands in the same place relative to the face |

Before anything is changed, the warp is applied to the guide points and the ten resulting distances are compared with the typed numbers; if any differs by more than 0.05 mm, or a ratio is outside its allowed range, a `ValueError` is raised and the model is left alone.

## Face recess

`VIEW_Face_Cutter` is a 2 mm voxel remesh of the resized head. Its modifier stack, in order:

1. `Smoothing 1 - grow`: Displace outward by `Cut_smooth_mm`
2. `Smoothing 2 - rebuild`: voxel Remesh at 2 mm
3. `Smoothing 3 - shrink back`: Displace inward by `Cut_smooth_mm` less 0.6 mm
4. `Smoothing 4 - even out`: Smooth, factor 0.5, iterations `2 x Cut_smooth_mm`
5. `Smoothing 5 - refine`: Subdivision, level 1
6. `Padding gap offset`: Displace outward by `Clearance_mm`

Steps 1 to 5 are switched off by drivers when `Cut_smooth_mm` is 0. Growing then shrinking fills hollows narrower than about twice the setting without moving the convex parts of the face inward. Each hand has a Boolean modifier `Face recess PREVIEW` (difference, Manifold solver) that subtracts the cutter; it is off until the user turns the cut on.

## Wrist trim

For each hand, `build_scripts/add_trim_and_smoothing.py` finds the hand's long axis (first principal axis of its vertices) and places a large box whose top face is square to that axis. A Boolean modifier `Wrist trim` removes everything below the face. The box slides along the axis with `Wrist_trim_mm` and reaches the wrist crease at `Wrist_full_mm` (41). The box hangs from a pivot parented to the hand; drivers rotate and shift the pivot with `Wrap_mm`, using a rigid fit of how the wrist region moves between Wrap 0, 15, 30 and 45, so the cut stays square to the wrist.

## Hand controls inherited from the earlier scenes

- **Wrap**: a shape key on each hand, driven by `Wrap_mm / 15`.
- **Toward face**: drivers move the hands along Y with `Nest_mm`.
- **Thumbs**: a Hook modifier with smooth falloff, attached to a drag handle.

These were built before scene 06 and copied into it; their construction scripts are not in this repository.

## Print pipeline

Code: `build_print_parts`, `check_walls`, `export_for_printing` in `viewer/fit_viewer_panel.py`. Print settings live in a registered property group on the scene (`scene.fv_print`), not in the model's custom properties, so changing one can redraw the orange preview shapes immediately.

Nothing in the saved model is changed by the print options. Each check or export builds temporary objects, evaluates them, and removes them:

1. Frozen copies of both hands as displayed, with the wrist trim. Without the join they also carry the face recess.
2. A probe: the intersection of the two hands, whose volume is the collision reading.
3. With the join: the vertices of each copy are shifted toward the centre line by half the fingertip gap plus the overlap, weighted by a smooth ramp over the top 75 mm, so the index fingertips overlap. The recess is cut afterwards so it stays exact.
4. Nostril gap: an ellipsoid at the base of the nostrils is subtracted. Side strap: a 27 x 4 mm bar (slot) or a round bar (cord pin hole) is subtracted from each hand, right through or, with a cut depth, as a blind pocket from the back of the Wrap-bent hand.
5. Join: the two copies are unioned. Otherwise, if the probe found an overlap, the left hand is subtracted from the right.
6. Hollow shell: the part is turned into a fog volume whose density ramps from 0 at the surface to 1 at twice the wall thickness (Mesh to Volume), the surface at half density is extracted (Volume to Mesh), and that inner body is subtracted from the part. This is a true inward offset, so regions thinner than twice the wall simply stay solid.
7. `analyse_solid` counts open edges, pinched edges, separate pieces and hollow spaces; `wall_thickness` samples the walls; the result is stored on the scene and copied into `VIEW_Print_result_*` objects for the Show print result view.
