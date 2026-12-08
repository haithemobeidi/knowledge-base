---
stack: [css, web, ui]
kind: gotcha
last_verified: 2026-12-06
---

# `visibility: visible` on a descendant shows it even inside a `visibility: hidden` ancestor

**One-liner:** unlike `display` and `opacity`, `visibility` is inherited and can be **overridden** by a child: a descendant set to `visibility: visible` renders even when an ancestor is `hidden`. An app that hides inactive screens by visibility (to keep them laid out and measurable) leaks any part that sets `visible` explicitly; in Playmoir the captures stack showed through other screens.

*Playmoir desktop 2.0, 2026-12-06, found by the tester walking every screen after a style that "made sure" the stack was visible.*

## Fix

Never set `visibility: visible` to undo a local hide; remove the rule that hid it instead (`visibility: hidden` only under a condition, otherwise inherit). If something must be force-hidden, use `visibility: hidden` and let the default `inherit` do the rest. Check a new screen-hiding scheme by grepping for `visibility: visible` in its descendants.
