# Ta-Da! (It Rose Sideways)

[![make.fun](https://make.fun/badge/u-bryanphan-one-image-a-friendly-robot-trying-to-bake-8cfae706.svg)](https://make.fun/bounty/u-bryanphan-one-image-a-friendly-robot-trying-to-bake-8cfae706?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-one-image-a-friendly-robot-trying-to-bake-8cfae706)
[![rank](https://make.fun/badge/u-bryanphan-one-image-a-friendly-robot-trying-to-bake-8cfae706/heruruben-hub/robot-baking-bread-20261227/rank.svg)](https://make.fun/bounty/u-bryanphan-one-image-a-friendly-robot-trying-to-bake-8cfae706/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-one-image-a-friendly-robot-trying-to-bake-8cfae706)
[![reward](https://make.fun/badge/u-bryanphan-one-image-a-friendly-robot-trying-to-bake-8cfae706/heruruben-hub/robot-baking-bread-20261227/reward.svg)](https://make.fun/bounty/u-bryanphan-one-image-a-friendly-robot-trying-to-bake-8cfae706?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-one-image-a-friendly-robot-trying-to-bake-8cfae706)

A tiny teal kitchen robot, dusted head-to-toe in flour, hoists its first
sourdough overhead like a trophy. The loaf has other ideas: one shoulder
slumps while the other side towers into a whole extra hill, complete with
a bursting bubble ear, three fat scoring slashes and curling steam. The
robot — apron on, wooden spoon in the pocket, flour handprint on the
apron, cheeks pink, pupils up at its masterpiece — could not be prouder.
A glowing arched oven, a tipped flour sack, flour footprints and an
abandoned rolling pin tell the rest of the story without a single caption.

## How it is made

`main.py` draws the whole 1024×1024 scene from scratch with the Python
standard library only — no image files, no PIL. Shapes (ellipses, rounded
rectangles, capsules and Catmull-Rom-smoothed blob silhouettes for the
loaf) are rasterised as signed-distance fields with a one-pixel smooth
edge for anti-aliasing, then encoded as a PNG with `zlib` and `struct`.

## Run

```sh
python3 main.py            # writes /output/entry.png
python3 main.py out.png    # optional explicit output path
```
