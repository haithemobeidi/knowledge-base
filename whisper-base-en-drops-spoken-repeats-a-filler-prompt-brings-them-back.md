---
stack: [whisper, whisper.cpp, rust, speech-to-text]
kind: gotcha
last_verified: 2026-12-11
---

# Whisper base.en drops spoken repeats; a filler-style initial prompt brings them back

**One-liner:** Whisper learned from tidied transcripts, so it writes "hello, hello, hello" as "Hello". An `initial_prompt` written in a disfluent style ("Umm, let me think like, hmm...") tells it this transcript keeps disfluencies: the repeats come back for about 3% more time, and clean speech comes out unchanged. Beam search (5) also restores them, for about 10% more.

*Playmoir desktop voice notes, 2026-12-08: whisper-rs 0.16, model `base.en`, measured on a real recorded take, greedy vs prompt vs beam 5.*

## Why
The initial prompt is decoded as if it were the text before the audio, so its style carries forward. A prompt of tidy prose biases the model toward tidy prose. One that contains fillers and false starts biases it toward writing what was actually said.

## The fix
Set `initial_prompt` to a short disfluent line, not to the app's vocabulary. Keep greedy decoding: the prompt costs about a third of what beam 5 does for the same result. Check on your own takes, with a clean reading and a repetitive one: the prompt is a style hint, not a guarantee.
