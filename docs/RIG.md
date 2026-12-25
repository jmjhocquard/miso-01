# The rig

Open the `.blend` in Blender 5.3, select `MISO_rig` and switch to Pose Mode. `L` is his left, on your right when he looks at you. The bones of the skeleton and the mechanism are in hidden bone collections; you only need the controls.

| Control | What it does |
|---|---|
| `CTRL_root` | Moves everything, soup included |
| `CTRL_bowl` | Moves the bowl with him in it. `rock_x` and `rock_y` (in degrees) tilt it on the edge of its foot ring: the point of contact stays on the floor by itself |
| `CTRL_body` | The bulb inside the bowl: rise, sink, turn, lean. Scale it along its height to squash and stretch; the width follows, so the volume stays |
| `CTRL_shoulder_L/R` | Lifts or lowers a shoulder |
| `CTRL_hand_ik_L/R` | Places a hand. The arm follows, and `CTRL_elbow_L/R` says where the elbow points |
| `CTRL_upper_fk`, `CTRL_fore_fk`, `CTRL_hand_fk`, each `_L/R` | Turn the arm joint by joint instead, with `ik` at 0 |
| `CTRL_bend` | Bends the stalk as one piece |
| `CTRL_ladle`, `CTRL_bean` | The ladle at the end of the stalk, and the bean in it |
| `CTRL_gaze` | Where he looks |
| `CTRL_face` | `blink`, `squint`, `droop` for each eye. `lids_follow` lets the lids go with the gaze |
| `CTRL_mouth` | `open`, `smile`, `wide` |
| `CTRL_pod_1`, `CTRL_pod_2` | The green pod on the rim |
| `CTRL_broth`, `CTRL_shore`, `CTRL_float_0` to `5`, `CTRL_drop_0` to `4` | The soup: level and waves, the waterline around him, tofu, leek and seaweed, drops. The clips fill these from a simulation, see [technical notes](TECHNICAL.md#soup) |

**Properties of a hand** (`CTRL_hand_ik_L/R`): `ik` 1 or 0; `space` decides what the hand stays with (0 the bowl, 1 his body, 2 the world); `curl_1` and `curl_2` bend the fingers at the root and at the middle; `spread`; `thumb`, `oppose`. There is no button that carries a pose over from `ik` 1 to 0: switch where he rests, or pose the arm again.

## What to know before you pose him

- **He is a bulb in a rigid bowl.** Nothing bends the bowl and nothing passes through it. At rest his stem stands on the floor of the bowl. He can rise by about .10 and sink by about .06 (one unit is 18.1 cm; at rest he is 17 cm tall, ladle included).
- **A hand on the rim is already closed.** More curl drives the fingertips through the wall. Bend the fingers further only while the hand is in the air.
- **When he turns, the hand has to walk.** Hand and rim stay together, the shoulder goes with the body. Beyond about 20 degrees the straight way from one to the other leads through his belly: move the hand along the rim. `arms.py` works out how far.
- **His left elbow hangs.** At rest the forearm lies low, so the shoulder does not look like a handle. It rises by itself where a movement needs the room (`HANG` in `arms.py`).
- **Lean with care.** The soup reaches the lip at a lean of about 11 degrees even without waves. The clips stay below 8.
- **Do not scale controls** other than `CTRL_body` along its height.

## Clips

Eighteen actions, 24 frames per second, 99.5 seconds together. Each begins and ends in the same pose, so any clip can follow any other.

| Clip | Frames | |
|---|---|---|
| Soak | 192, loops | Breathes, notices you |
| Sink | 96 | Down to the lids |
| Startle | 72 | Out of the soup and back |
| MakeRoom | 168 | Walks the bowl to the side, from edge to edge |
| Closer | 156 | Comes forward the same way |
| Hop | 108 | Both edges at once |
| Greet | 96 | One hand |
| Dip | 132 | Tests the water with a finger |
| Rock | 156 | Rocks himself towards sleep |
| TurnAway | 144 | Turns his back, for a while |
| Serve | 120 | Offers the bean |
| LostBean | 120 | Loses it, catches it, tosses it back |
| Wonder | 132 | Something moved in the soup. It was him |
| Nap | 192 | Nods off, wakes up, denies it |
| Stretch | 120 | One arm up, and a yawn |
| Groove | 120 | Rocks the bowl to music nobody else hears |
| Cheer | 96 | One hand and the ladle up, then notices you |
| Sulk | 168 | Turns his bowl away, lets everything hang, looks over his shoulder |

## The strings of the pose lab

The playground poses him with 27 strings. They are not a second rig: each string is one control of this one, moved through its range in Blender in a few steps, and the way of every bone was written down (`strings.py`). The page plays these ways back one after the other. The five movements of the body share the room between him and the rim, so more of one leaves less for the others. `strings_check.py` pulled every string to both ends, mixed the fourteen that move bowl, body and hands 3,600 times at random, and measured arms against bowl and body with the same limits as the clips. There are no morph targets; faces are made by lids, eyeballs and four bones in the lips.
