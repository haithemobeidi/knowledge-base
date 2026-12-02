---
stack: [gemini, llm, latency]
kind: gotcha
last_verified: 2026-12-01
---

# Gemini 3 Flash (preview) thinks at "high" by default: a short summary can take 30 seconds unless you set the level

**One-liner:** `gemini-3-flash-preview` runs with thinking "On (high)" when the request sets no `thinkingConfig`, so even a small job (a 2-3 paragraph story from eight one-line notes) spends most of its time reasoning before it writes. Set `thinkingConfig.thinkingLevel` ("minimal" or "low") for latency-sensitive calls, log each call's duration, and judge the output before and after. Newer Flash models default lower.

*Playmoir, 2026-12-01: the founder saw "The story so far" take almost 30 seconds for eight sessions. The code had no `thinkingConfig` anywhere and made one non-streamed `generateContent` call. Not measured yet: the server logged no durations. Google's thinking page was read directly.*

## The mechanism

- Google's thinking page lists a default per model: `gemini-3-flash-preview` "On (high)", a newer Flash "On (medium)", the flash-lite models "On (minimal)". Levels: minimal, low, medium, high.
- Thinking comes before the answer, so streaming the response does not help on its own: nothing arrives until the thinking ends.
- Thinking length varies per run; a run that thinks long can also eat the output budget (on the same call, a story was once cut off at an 8,000-token cap).

## What to do

- Set the level per call by what it needs: "low" or "minimal" for summaries and rewrites, higher only for real reasoning.
- Log the duration of every model call on the server, so "slow" is a number, not a guess.
- If the result can be made in the background (generated after the session, shown later), the latency may not need fixing at all: decide that first. That was the founder's call here.

## Related

- [gemini-api-prepay-credits-depleted-every-key-returns-402.md](./gemini-api-prepay-credits-depleted-every-key-returns-402.md)
- [instrument-before-patching.md](./instrument-before-patching.md)
