# Roadmap

| Milestone | Status | Done when | Depends on |
| --- | --- | --- | --- |
| Fit preview (v0.1.0) | Verified | Ten measurements resize the head; recess, smoothing and wrist trim preview correctly; 33 checks pass | |
| Printable export | Verified (v0.2.0) | Each hand, with recess and trim applied, exported as a closed STL at 1:1 in millimetres and checked for closed geometry; 3MF still to do | Fit preview |
| Wall-thickness and collision checks | Verified (v0.2.0, v0.3.0) | Thin walls reported and marked in red; overlap between the two hands measured at every check | Printable export |
| Print options | Verified (v0.3.0) | Join at the index fingers, strap slots, nostril gap, hollow shell; each tested and confirmed manifold in a slicer | Printable export |
| Stronger one-piece mask | Verified in software (v0.6.0) | **Bridge at the join** adds a bridge of adjustable size behind the fingertips. Its strength is unknown until printed | Printed fit test |
| Split parts for small beds | Planned | The bed check reports the problem; cutting is left to the slicer | |
| Drain holes for the hollow shell | Verified (v0.6.0) | Two holes per hollow, out through the side facing the wearer. Not tried on a resin printer | Print options |
| Printed fit test | Printed (November 2026), not yet recorded | A fit-test shell and the final mask were printed and worn; the measured result still has to be written into the validation record | Printable export |
| Use your own sculpture | Verified (v0.5.0) for STL with a generated blank | **Replace with new model** loads a file, works out its units, centres it on the face and seats it; recess, checks and exports then work on it. Still to do: try real sculptures and the other file types | Printable export |
| Face scan in place of measurements | Verified (v0.6.0) with a stand-in scan | A scan is loaded, lined up by eye and used as the head. Still to do: a real phone scan, and automatic lining-up | |
| macOS and Linux launchers | Planned | Launch scripts tested on each system | Access to those systems |
| Licence | Done | MIT for the code; CC BY-NC 4.0 for the hand model, images and documents | |
