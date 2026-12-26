# What he does next

`web/src/toy/player.ts` decides which one move is on and how the next one begins. There is never more than one move, and there is no moment without one.

## Three places

Every move begins and ends in one of three places, in the same pose to within a millimetre:

| Place | Rest | |
|---|---|---|
| `bath` | `Soak` | In the bowl, hands on the rim |
| `table` | `Stand` | Beside the bowl, on his feet |
| `bed` | `Sleep` | In the bowl, head on the rim |

A move that begins somewhere else gets the way there first: `HopOut` before something on the table, `HopIn` before something in the bath. If he is more than half way through a move that changes the place, he counts as already there.

## Rules

1. **The last wish counts.** A move that was asked for while files are still coming is dropped when another one is asked for.
2. **He takes over from the pose he is in.** At the end of a move the next one starts at once. In the middle of one, both poses are mixed for .3 to .7 seconds. The longer the way, the longer it takes, and a long way is taken as a hop, so that he does not slide or pass through the wall of the bowl.
3. **What happens in a move happens once.** Splashes, drops and steam are marks at a frame. They fire when the time passes them, not when somebody pulls the time line over them, and never after the move has been left.
4. **Then he rests**, unless the move repeats.

## Who asks

| | |
|---|---|
| `visitor` | A click, a touch, a key, a choice in the Studio |
| `page` | The part of the page that is being read |
| `whim` | He himself. After 7 to 13 quiet seconds he does something that fits the part. Not when he was asked for less movement |

## Always on top

Breathing is part of the moves. Gaze is added on top of them: his eyes, then his head, follow the pointer while he rests. The broth, the steam and the drops are calculated live and do not know which move is on; they only see where he is.
