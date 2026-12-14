---
stack: [design, icons, ui, mocks]
kind: pattern
last_verified: 2026-12-14
---

# Small marks for a set of states: make them differ by outline, and drop the part they all share

**One-liner:** six mood faces at 18 px looked alike because the ring around each face was most of the ink and was the same on all six. A part every mark shares says nothing and costs the pixels the difference needs. Remove it, or pick a family whose members differ by silhouette. And keep the word beside the mark: that is the only part the research firmly supports.

*Found 2026-12-14 choosing marks for six named feelings (Thrilled, Hyped, Relieved, Curious, Reflective, Frustrated) shown as a chip: a mark of about 18 to 22 px and the word. Two families were mocked side by side, at real size and enlarged, in a 30 px button; the owner chose the non-face signs.*

## What the mock showed

- **A ringed face at 18 px:** the ring sits inside the box and takes the strongest stroke. The eyes and mouth were left a circle about 8 px across. The owner: "curious is harder to see in the button".
- **Making it bigger was the wrong fix.** The face at the button's full height made the ring bigger too, and the row of six read as six coins: "HUGE, too prominent". "Bigger" had meant "takes more of the same box".
- **Dropping the ring worked.** A soft disc of the state's colour (a fill, no stroke) still says "round face", and the eyes and mouth drawn across it came out about twice the size at 22 px in the same button. Then give each face one feature no other has (a filled grin, star eyes, one raised brow, slanted brows).
- **Signs needed none of that.** A spark, a bolt, waves, a keyhole, a moon and a storm cloud are six different outlines; they were readable at 18 px on the first draw, after removing two details of about 3 px (a companion star, a small bolt).

## The rules

1. **Differences in the outline, not inside it.** At chip size the silhouette is what the eye gets. A set that shares a container and differs by inner strokes will look like one icon in six colours.
2. **A shared part is a cost.** Ring, badge, frame: if every member has it, it carries no information. Replace it with something that costs no stroke (a tint, the chip's own shape) or drop it.
3. **"Bigger" usually means a bigger share of the same box.** Grow the meaningful part inside the footprint before growing the footprint.
4. **Faces are for moods.** States of thought (curious, reflective) have no dependable face; stock emoji reach for a prop (a hand on the chin, a monocle). Two of the six drawn faces kept collapsing into "bored" or into each other.
5. **Always the word beside the mark.** It carries an unfamiliar symbol and settles an ambiguous face, and it is what a screen reader reads.
6. **Judge at the real size and enlarged, both families at once.** Details under about 3 px vanish at real size and look fine at 4x.

## What the research does and does not say

- **No study was found** comparing faces with non-face symbols in a labelled mood picker. The choice is a taste call; say so.
- **Emoji faces are read inconsistently.** Miller et al. 2016 (ICWSM, "Blissfully Happy" or "Ready to Fight"): only 4.5% of the emoji tested had consistently low variance in how their sentiment was read; one grin read as "blissfully happy" in one platform's art and "ready to fight" in another's. Stock emoji with no label, so a ceiling on the risk, not a measure of custom labelled marks.
- **Interest has no dependable face.** It was left out of the classic list of universally recognised expressions, and a prototypical facial expression of interest "has so far proved elusive" (Geneva emotion group). Real faces, not drawings.
- **A visible label carries an icon** (Nielsen Norman Group, "Icon Usability": labels visible without interaction; universal icons are rare). Abstract icons are slower to grasp at first and the gap narrows with use (McDougall, de Bruijn & Curry 2000, abstract only).
- **Faces pull attention** in lab search tasks (Langton et al. 2008, photographs of faces): consistent with six large faces feeling loud, untested for small drawn ones.
- **Shipping apps split:** Apple's State of Mind uses abstract shapes plus words, How We Feel colour plus words, Daylio faces. None published a reason.

Related: `measure-the-rendered-mock-not-its-css.md`, `headless-edge-scratch-profile-syncs-your-account.md` (how the side-by-side captures were taken, and the trap in it).
