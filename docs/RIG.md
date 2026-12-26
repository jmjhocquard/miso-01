# The rig

96 joints. `L` is his left, on your right when he looks at you. One unit is 18.1 cm; he is 15.75 cm from his toes to the top of the stalk.

| Part | Joints |
|---|---|
| `ground`, `miso` | The table, and where he stands on it |
| `pelvis`, `belly`, `chest`, `torso` | Leaning, turning, squash and stretch |
| `face` | Everything on the face hangs on it: `socket`, `eye`, `pupil`, two lids for each eye, brows, cheeks, eight points round the lips, `mouth`, `tongue` |
| `stalk_1` to `stalk_8`, `ladle`, `bean` | One chain. The bean lies in the ladle or leaves it |
| `shoulder`, `delt`, `delt2`, `upper`, `bend1`, `bend`, `bend2`, `fore`, `twist`, `wrist`, `hand`, three fingers and a thumb of two joints each | One arm |
| `leg`, `foot`, `toes` | A foot stands on the table by itself; the leg follows |
| `bowl`, `broth`, `float_0` to `float_7` | The bath and what swims in it |

## Pose him in Blender

Open `miso-01.blend` in Blender 5.3. Every move is an action of the skeleton **MISO rig**; choose one in the Action Editor. Markers in an action name what happens there.

To pose him by hand:

1. Choose the action *Pose by hand, in the bath* or *Pose by hand, on the table*.
2. Set the property `controls` of the skeleton to 1 (Object properties, Custom Properties).
3. Move the handles in the bone collection *Controls*.

| Handle | |
|---|---|
| `ctl_hand` | Places a hand; the arm follows |
| `ctl_elbow` | Where the elbow points |
| `ctl_foot` | Places a foot |
| `ctl_look` | Turn it: where he looks |
| `ctl_lids` | Opens and closes the lids |
| `ctl_stalk` | Turn it: bends the stalk with the ladle |

Body, stalk and fingers can also be turned directly. The handles do not stop at the limits below: a pose set by hand can go further than his body should.

## How the limbs move

The limbs were the hardest part, because a bulb has neither shoulders nor hips. They were built again from nothing for this version. In earlier ones the arms looked put on, could turn backwards, and the legs stood under him like the feet of a table.

- **One surface.** Belly, shoulder, arm, hand, leg, foot and toes are one closed mesh of quads. The limbs are drawn out of the bulb, and the weights fade over a wide area, so a shoulder is a swelling and never a joint you can see.
- **The shoulder slides.** Its joint moves on the surface of the bulb: up with a raised arm, to the front when a hand goes to the belly. Two helpers, `delt` and `delt2`, take a third and two thirds of the swing, so the skin turns like a root and not like a ball in a socket.
- **The elbow is a curve.** `bend1`, `bend` and `bend2` lie on an arc between the upper arm and the forearm. The arm keeps its thickness when it folds.
- **Poses are mixed the way an arm feels them**: raise, side, bend and roll, wrist. They are never mixed as points in space. So the way between two poses is one that an arm can go.
- **Limits come from his body.** How far an arm goes up, back and across, how far the elbow bends and the forearm turns was measured on the shape: before the belly folds, before the forearm meets the body. Every limit is soft; a movement runs into it slowly.
- **What touches gives way in the right order.** When an arm meets the belly or the bowl, the elbow goes aside first and the hand stays where it was going.
- **Hands on the rim** lie on the clay with the palm. When he leans, they slide along it. When the bowl moves, they move with it. Each finger stops by itself where it meets the wall.
- **The stalk goes round him.** When the ladle works between him and the wall, the bends of the stalk are solved again until it lies beside the cheek and the ladle is where it was.
- **What swims makes room.** Tofu, leek and seaweed are pushed by his belly, his arms, the ladle, the bean and by each other, and slip along the wall. Their whole way is drawn smooth and pushed clear in turns until it is both, so a piece begins to move before something arrives, as if the water pushed it. A piece that has no way out goes under the arm and comes up again behind it. The seaweed is thin: where it has to, it slides below the others.
- **Feet roll over the joint of the toes.** The toes stay on the ground while the heel comes up.

`scripts/anim/check.py` measures every clip against these limits, see [technical notes](TECHNICAL.md#checks).

## Moves

70 clips at 24 frames a second, 8,696 frames, six minutes. 68 are in the library; `HopOut` and `HopIn` join them.

| | |
|---|---|
| Every day (7) | Soak, LookAround, Poke, Itch, Relax, SettleIn, Stand |
| Sleep (7) | Drowsy, Yawn, FallAsleep, Sleep, SleepTalk, WakeUp, MorningStretch |
| Feelings (11) | Happy, Excited, Surprised, Shy, Sad, Confused, Worried, Relieved, Satisfied, Laugh, Grumpy |
| On the move (10) | JumpOut, DiveIn, Stroll, Hop, BigJump, ChaseSpoon, BathSpin, PeekIn, RockBowl, Row |
| Balance (5) | OneLeg, Tiptoe, Trip, TipOver, FallBack |
| Hands (8) | Greet, Point, ComeHere, Applause, Peekaboo, Count, ThumbUp, Whisper |
| Cooking (5) | Stir, Serve, Smell, Taste, Season |
| Ingredients (5) | PickBean, CatchBean, DropBean, TossBean, Nibble |
| Playful (6) | Dance, Celebrate, Sneeze, Splash, Bubbles, Drizzle |
| Presentation (4) | HeroPose, Turntable, Bow, Goodbye |
