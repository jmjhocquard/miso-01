# What he does next

The figure in the page is a small state machine (`web/src/stage/states.ts`, tested in `web/tests/states.test.ts`). It only decides. Fades, bones and soup are done elsewhere.

| State | Clips | Rank |
|---|---|---|
| loading | none | 9 |
| rest | Soaks, Rocks himself | 0 |
| attention | Greets | 2 |
| interaction | Sinks, Tests the water, Loses the bean | 3 |
| displacement | Makes room, Comes closer, Turns away, Hops | 3 |
| presentation | Serves | 3 |
| reaction | Startles | 5 |
| return | a hop back to his place | 8 |

**Who may ask.** A visitor (6), the story of the page (4), his own whims (0). A wish starts at once if it outranks the state he is in; otherwise it is kept until he is free. Only the last wish is kept. While he is loading, nobody can ask.

**Rules**
- Every clip begins and ends in the same pose, so any clip can follow any other without a fade. Only an interrupted clip is faded, in .28 seconds.
- A fright cannot be interrupted during its first .6 seconds, and no clip ever starts again on top of itself: a visitor who asks for it again gets it once more when it is over.
- If he is interrupted away from his place, he first hops home (state return) and then does what was asked. He never slides.
- Whims come only while he soaks undisturbed: after 26, 48 and 60 seconds. There are none for visitors who asked for reduced motion. For them each scene shows one held moment instead, the one that tells the clip (`still` in `web/src/data/clips.ts`). The page without 3D uses pictures of the same moments.
- A clip that is chosen by hand on the time line of the studio is set at once, and the soup is calmed so that it does not take the jump for a blow.
