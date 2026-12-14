---
stack: [llm, chat, ollama, multi-provider]
kind: gotcha
last_verified: 2026-12-13
---

# A model given another model's replies as chat history takes on that model's identity: label them

**One-liner:** when an app lets a chat switch models and replays the conversation to the new one, every earlier `assistant` turn reads as the new model's own words. Switched from Claude mid-chat, a local Qwen answered "I'm Claude Code, not Qwen". Name the model in its system prompt, say earlier replies may be other models', and prefix each reply another model wrote with `[Reply from <model>]`.

*Found 2026-12-13 in LLM Hub (one chat: Claude Sonnet, a local qwen4, Claude Opus, then `qwen4-unbound` greeted with "hi qwen"). The app's local system prompt never named the model; the history carried "hi claude" and Claude's replies as plain `assistant` turns.*

## Why it happens

Chat APIs (Ollama's `/api/chat`, OpenAI-style `messages`) have one `assistant` role. A transcript where "the assistant" was greeted as Claude and talked about its Claude tooling is, to the next model, a transcript of itself being Claude, and it stays in character. Nothing in the request says otherwise.

## The fix

1. **Store the author with every message**: provider and model, not just the text. Without it no fix is possible.
2. **The system prompt names the model now answering**: "You are qwen4-unbound:latest, … Earlier replies in this conversation may have been written by other models (Claude, or another local model): each of those starts with a [Reply from …] label and is not yours."
3. **Label other models' turns** when building the request: `[Reply from Claude Opus 5]\n<text>`. A turn by the same model stays as it is; a turn saved before the author was recorded counts as its own (no evidence either way).
4. **Compare authors exactly.** If display names are used, make sure the local model's display name equals its id (or store the id).

Test it with the transcript that failed: build the request and assert each label, so a later change to the history mapping cannot quietly undo it.

## Related

The reverse direction (a resumed Claude session that never saw the local turns) needs the missed turns replayed to Claude with their authors: the same rule, store the author.
