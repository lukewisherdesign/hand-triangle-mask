# Rights and provenance

## Summary

| Item | Where | Origin | Licence |
| --- | --- | --- | --- |
| Hand sculpt (both hands) | Only inside `viewer/hand_mask_face_fit.blend`, which comes in the release zip and is not in Git | Luke Wisher holds the rights. Shaped in CAD, then split, wrapped and rigged in Blender | [CC BY-NC 4.0](../LICENSE-MODEL.md) |
| Generic head | Inside the .blend (`VIEW_Head_and_Neck` and `VIEW_Head_and_Neck_GENERIC_mesh`) | A base mesh from MPFB, the MakeHuman add-on for Blender; the objects carry MPFB's own properties | MakeHuman/MPFB base meshes are published as CC0. Not checked against the licence text of the exact MPFB version used |
| Sample blank | `samples/sample_mask_blank.stl` | An ellipsoid generated from nothing by `tools/make_sample_model.py` | [MIT](../LICENSE) |
| Viewer sidebar, build scripts, tests, tools | `viewer/`, `build_scripts/`, `tests/`, `tools/` | Written with AI coding assistants (OpenAI Codex for the early stages, Anthropic Claude from scene 06 onward) under Luke Wisher's direction | [MIT](../LICENSE) |
| Screenshots and renders | `assets/screenshots/`, `assets/renders/` | Captured from the viewer running on the neutral release model (generic head) | [CC BY-NC 4.0](../LICENSE-MODEL.md) |
| Measuring guide sheet | `assets/diagrams/face-measurement-guide.png` | Rendered in Blender from the generic head, with dimension lines placed from the model's guide points, by `tools/measuring_guide/`. No real person is shown | [CC BY-NC 4.0](../LICENSE-MODEL.md) |
| Documents | `README.md`, `docs/`, `viewer/START_HERE.md` | Written with AI assistance under Luke Wisher's direction | [CC BY-NC 4.0](../LICENSE-MODEL.md) |
| Models loaded with **Replace with new model** | Only in your own .blend | Whatever file you chose | Yours. They are never committed, and `tools/make_release_copy.py` removes a loaded model from a release copy |

## What non-commercial means here

You may make a mask from the hand model for yourself, change the model, and share your changes, as long as you credit Luke Wisher, link to the licence and say what you changed. You may not sell the model, files made from it, or masks printed from it, or use them in paid work, without permission. Ask through the repository's GitHub page for commercial use.

## Inspiration

The mask is inspired by Angine de Poitrine. This is a fan-made project and is not affiliated with, or endorsed by, Angine de Poitrine. The name is used only to credit the inspiration; it is not part of the project's name, the model or the licence.

## Personal data

- The release model holds no measurements of a real person: `tools/make_release_copy.py` resets all ten measurements to the generic head's own values, resets every print and sidebar option to its default, and removes notes, file paths and earlier working scenes.
- Face measurements, face scans and photos of a person are personal data. Never commit them or post them in an issue. A face scan loaded into the viewer stays in your own .blend, and the release tool removes one and stops if it cannot.
