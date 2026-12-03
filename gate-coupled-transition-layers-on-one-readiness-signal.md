---
stack: [react, animation, ui, transitions]
kind: gotcha
last_verified: 2026-12-02
---

# Two layers of one transition must wait on the same readiness signal, or on none

**One-liner:** a hero's text and the full-window art behind it swap together when you point at a game. Making only the text wait until it was "ready" (its logo measured) while the art kept following the pointer let the two show different games on a fast sweep: art from one game under words from another, for as long as the waits differed. The fix was to revert; the founder had not noticed any problem with the original, which swapped both on the same event and let each finish loading in its own time.

*Playmoir desktop redesign, Home's hover recall, 2026-12-02: tried and reverted within the hour.*

## The mechanism

Each layer had its own pipeline: the art layer waited for its image to decode, the text layer (after the change) for its row and its logo's ink measurement. On a slow sweep both finish long before the next target and nothing shows. On a fast one, target B's text is still pending when C arrives: the text stack drops B and waits for C, while the art stack has already started B's fade. For a moment the screen pairs C's words with B's picture, or the old words with the new picture.

## The rule

- Coupled layers swap on **one** signal. Either both switch on the target change (each fills in as it loads), or both wait for a single "everything for this target is ready", computed in one place and handed to both.
- A readiness gate on one layer is a new source of desync, however reasonable it looks on its own. Test a gate with the fastest input you can produce, not a deliberate one.
- Prefer removing the *cause* of a pop (reserve the space a late element will take: a fixed-height logo slot) over delaying a whole layer.

## Related

- [crossfade-luminance-gap-and-view-transitions.md](./crossfade-luminance-gap-and-view-transitions.md): the other way a cross-fade between two pictures misbehaves.
- [verify-motion-frame-by-frame.md](./verify-motion-frame-by-frame.md): how to see the pairing frame by frame instead of arguing about it.
