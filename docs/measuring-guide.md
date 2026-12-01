# Measuring guide

The viewer needs ten measurements of the wearer, in millimetres. Allow about 15 minutes.

## What you need

- Calipers that open to at least 160 mm, with a depth rod. Large outside calipers or a sliding head caliper also work for the widths.
- A short straight edge, such as a steel rule.
- A mirror, or a second person.

## Rules that keep the numbers honest

- Measure straight-line distances. Do not wrap a tape around the head.
- Keep the head level and the face relaxed.
- Touch the skin without pressing into it.
- Take each measurement twice and use the average. If two readings differ by more than about 5 mm, take a third.

## Where each measurement sits on the model

![Generic head in the viewer with fifteen coloured guide points, each labelled with its measurement number and name](../assets/screenshots/measurement-points-v0.1.0.png)

*Actual capture, v0.1.0. In the viewer, click **Head + measurement points**, then **Show / hide point names**.*

## The ten measurements

Sidebar names are in bold. "Front to back" means the distance straight back into the head, not along the skin.

| | Sidebar name | What to measure | Guide points |
| --- | --- | --- | --- |
| 1 | **Cheekbones** | Widest part of the cheekbones, straight across. This is just in front of the ears. | Blue |
| 2 | **Temple width** | Between the flat sides of the forehead at eyebrow height. | Purple |
| 3 | **Eye socket** | Between the outer bony edges of the two eye sockets, level with the corners of the eyes. Feel for the bone a few millimetres outside each eye corner. Do not measure between the eye corners themselves. | Green |
| 4 | **Face height** | From the brow line between the eyebrows straight down to the bottom of the chin. | Yellow |
| 5 | **Nose projection** | From a side view, how far the tip of the nose stands forward of the cheek beside the base of the nose. | Pink |
| 6 | **Head width** | Widest part of the head, just above the ears. | Orange |
| 7 | **Head depth** | From the brow between the eyebrows straight back to the furthest point on the back of the head. | Yellow and grey |
| 8 | **Bridge depth** | Front to back, from the tip of the nose to the deepest point of the nose bridge between the eyes. | Pink and turquoise |
| 9 | **Socket setback** | Front to back, from the brow between the eyebrows to the outer bony edge of the eye socket (the same spot as measurement 3). | Yellow and green |
| 10 | **Brow to tip** | Straight down from the brow line between the eyebrows to the level of the nose tip. Measure the vertical drop, not along the slope of the nose. | Yellow and pink |

## How to take the depth measurements

**8 Bridge depth.** Rest the end of the caliper body on the tip of the nose with the caliper pointing straight back and level. Slide the depth rod out until it touches the deepest point of the bridge between the eyes. Read the depth.

**9 Socket setback.** Hold the straight edge level across the brow so it touches between the eyebrows. Measure straight back from the straight edge to the outer bony edge of one eye socket. Repeat on the other side and average the two.

**5 Nose projection.** Lay the straight edge across the face so it rests on the cheeks either side of the base of the nose. Measure from the straight edge forward to the nose tip. If the lips stop the straight edge from reaching the cheeks, hold it level with the base of the nose and estimate from a side photo instead.

## Which measurements matter most

In the model, the hands come within a few millimetres of the forehead, brows, eye sockets, nose bridge and upper cheeks. The cheekbones near the ears, the chin and the sides of the head are well clear. So:

- Measurements 3, 5, 8, 9 and 10 shape the surface the mask sits on. Take the most care over these.
- Measurements 1, 2, 4, 6 and 7 mainly set the overall size of the head.

## What the boxes accept

The viewer refuses numbers outside these limits, and also numbers that are too far from the generic head for the model to reach. If a number is refused, a message at the bottom of the Blender window names it.

| Measurement | Box accepts (mm) | Generic head (mm) |
| --- | --- | --- |
| 1 Cheekbones | 90 to 200 | 138.4 |
| 2 Temple width | 80 to 200 | 124.0 |
| 3 Eye socket | 70 to 160 | 100.0 |
| 4 Face height | 80 to 200 | 127.9 |
| 5 Nose projection | 10 to 60 | 24.1 |
| 6 Head width | 110 to 200 | 141.4 |
| 7 Head depth | 150 to 260 | 192.2 |
| 8 Bridge depth | 8 to 50 | 18.3 |
| 9 Socket setback | 5 to 50 | 22.3 |
| 10 Brow to tip | 35 to 95 | 55.0 |

## The older five-measurement diagram

![Illustrated guide showing a face from the front and side with five coloured measurement arrows](../assets/diagrams/face-measurement-guide-concept.png)

*CONCEPT: an illustration made early in the project, not a capture of the software. It shows measurements 1, 2, 4 and 5 correctly. Its measurement 3 is drawn between the corners of the eyes; the viewer now uses the bony edges of the eye sockets instead. It does not show measurements 6 to 10.*
