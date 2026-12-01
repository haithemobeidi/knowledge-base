---
stack: [any, design-systems, prototyping]
kind: gotcha
last_verified: 2026-12-01
---

# A mock built from another mock inherits its invented numbers: take limits from the code

**One-liner:** design mocks hard-code plausible numbers (a trial of "3 free recaps", "405 games"), and the next mock built from the first copies them as if they were facts. Before a number goes into user-facing copy in a mock, look it up where the product defines it (a server constant, a config, the shipped string's variable) and write down where it came from; a design shaped around the invented number (three dots for three free tries) breaks when the real one is 100.

*Playmoir, ios track, 2026-12-01: the phone mock copied "3 free AI recaps" from the desktop redesign mock across Settings, the paywall and the guide; the server grants 100 (`TRIAL_GENERATION_LIMIT`), which the shipped apps read. The founder confirmed 100. The desktop's real first-day payoff draws one pip per allowance unit, a design that only works for a small number.*

## Why it slips through

The first mock's number is never checked because it is "just a mock"; the second mock trusts the first because it was reviewed; reviewers judge the look, not the arithmetic. The shipped app reads the real value through a variable, so the mismatch only shows when the mock becomes a spec.

## What to do

- Grep the codebase for the limit before writing it: the server constant, the entitlement snapshot, the string template (`You've used ${used} of ${limit}`).
- Put one constant in the mock with a comment naming its source, and derive every place from it.
- Design the element for the real range (a bar, not a row of pips, when the count can be 100).

Related: `measure-the-rendered-mock-not-its-css.md`.
