# What he does next

The figure in the playground is a small state machine (`web/src/stage/states.ts`, tested in `web/tests/states.test.ts`). It only decides. Fades, bones and soup are done elsewhere.

| State | Clips | Rank |
|---|---|---|
| loading | none | 9 |
| rest | Soaks, Rocks himself, Nods off | 0 |
| attention | Greets | 2 |
| interaction | Sinks, Tests the water, Loses the bean, Wonders, Stretches, Sulks | 3 |
| displacement | Makes room, Comes closer, Turns away, Hops, Grooves | 3 |
| presentation | Serves, Cheers | 3 |
| reaction | Startles | 5 |
| return | a hop back to his place | 8 |

**Who may ask.** A visitor (6) and his own whims (0). A wish starts at once if it outranks the state he is in; otherwise it is kept until he is free. Only the last wish is kept. While he is loading, nobody can ask.

**Rules**
- Every clip begins and ends in the same pose, so any clip can follow any other without a fade. Only an interrupted clip is faded, in .28 seconds.
- A fright cannot be interrupted during its first .6 seconds, and no clip ever starts again on top of itself: a visitor who asks for it again gets it once more when it is over.
- If he is interrupted away from his place, he first hops home (state return) and then does what was asked. He never slides.
- Whims come only while he soaks undisturbed: after 26 seconds he rocks himself, later he wonders, tests the water, nods off, stretches, loses the bean and grooves, always after a pause of up to a minute. There are none for visitors who asked for reduced motion, and none when *Let him react* is switched off.
- With *Loop*, a clip that has played through starts again instead of going back to the bath. *Neutral* puts him at the first frame of the bath and holds him there.
- A clip that is chosen by hand on the time line is set at once, and the soup is calmed so that it does not take the jump for a blow.
- **Posing is outside of all this.** While the strings of the pose lab hold him, no clip has any weight. Leaving the pose lab starts the bath from its first frame.
