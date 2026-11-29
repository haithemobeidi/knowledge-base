---
stack: [gemini, google-ai-studio, billing, server, monitoring]
kind: gotcha
last_verified: 2026-11-03
---

# The Gemini API is prepay by default: when the credits run out every key returns 402 and every AI feature fails silently

**One-liner:** since 2026-03-23 (per Google's AI Studio billing documentation) new Gemini API projects are prepay by default. When the prepaid credits run out, **every key returns HTTP 402 "Your prepayment credits are depleted"**. In Playmoir's server all AI features failed for every user, and nobody knew until the failure was found by accident. Set auto-reload and alert on upstream 402s.

*Playmoir social track, 2026-11-03. Found by accident while recording a video of the app; the founder had not known the project was on prepay. Source: aistudio.google.com/docs/billing. The date and the default come from that page as read then; recheck it.*

## What happened

AI recaps and other server-side AI calls stopped working for all users. The server held the upstream error, but nothing surfaced it: callers got a generic failure and the feature looked broken or empty.

## The mechanism

- A prepay account draws down credits. At zero the API refuses with 402, whatever the key.
- A new or rotated key does not help: the balance belongs to the project's billing, not to the key.
- If the app folds upstream errors into a generic "AI unavailable", a billing stop looks the same as an outage you cannot fix in code.

## The rules

1. **Turn on auto-reload** (or move off prepay) when creating the project, and know which billing mode every provider key is on.
2. **Alert on upstream 402s specifically**, apart from 5xx and 429. A 402 needs a person, not a retry.
3. **Log the class of failure** (billing vs rate limit vs outage), so one look says which.
4. When "everything AI broke at once for everyone", check billing before code.

## Related

- [silent-refusals-make-clean-logs-meaningless.md](./silent-refusals-make-clean-logs-meaningless.md): failures that leave nothing to read.
- [gemini-search-grounding-terms-forbid-reshaping-answers.md](./gemini-search-grounding-terms-forbid-reshaping-answers.md): another Gemini API terms trap.
