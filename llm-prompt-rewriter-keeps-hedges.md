---
stack: [llm, prompt-engineering, ai-features, ollama]
kind: gotcha
last_verified: 2026-12-15
---

# An "optimize my prompt" step turns thinking out loud into orders: tighten, keep the commitments verbatim, read the rewrites

**One-liner:** a local model that rewrites the user's message before it goes to a stronger model will, if told to "optimize" or "enhance" it, drop the hedges and questions and add instructions nobody wrote ("implement…", task headings), so "maybe X?" arrives as "Build X". Make the job *tighten*: list the commitments (hedges, questions, picks, constraints, numbers, names) first and keep them word for word, rephrase everything else freely, add nothing, show the rewrite before it is sent, and judge models by reading their rewrites of real messages, because a count-based check is easy to fool.

Found in LLM Hub's Optimize button, 2026-12-14/15. Verified with a bake-off on 16 of the user's real long messages (8 thinking out loud, 4 direct, 4 mixed) plus one live complaint, each rewrite read by hand; Anthropic's guidance quoted below was checked on the platform.claude.com prompting pages the same day.

## The failure

The old instructions were good-sounding prompt-engineering advice: be literal, spell out implied scope, front-load acceptance criteria, use XML task tags, "if the user is asking to build or fix something, explicitly grant permission to implement". Every rule pushes toward commitment, and a hedge looks like noise to tighten away. On the 16 messages (qwen4:35b-a3b): hedges dropped in 12, questions turned into statements in 9, "implement" or task headings added to all 16, output 2.5× longer. A "don't do anything yet, I'm in game" message came back with a task block.

Anthropic's own current advice is the opposite for a user who thinks out loud (Claude Fable 5 prompting page): "When the user is describing a problem, asking a question, or thinking out loud rather than requesting a change, the deliverable is your assessment. Report your findings and stop. Don't apply a fix until they ask for one." The rewriter was overriding the user's intent before the assistant ever saw it. A rewrite also cannot add the facts that really improve a coding request (file paths, the failing behaviour): a local model without the repo can only invent them.

## The fix

- **Name what is sacred and keep it verbatim:** every hedge (maybe, idk, I think, not sure, what if, might, kinda, or something, give or take), every question as a question, every pick ("B", "go with 2"), every constraint, number and name. Everything else may be rephrased: "keep the meaning, not the wording".
- **List them first.** The model writes a KEEP list quoted from the original, then `REWRITE:`. Making the commitments explicit before rewriting is the "commitment checklist" that cut meaning loss in a Nov 2026 paired audit of rewrite drift (arXiv 2611.37726). Parse only the text after the label; a reply without it is an error, so the list never lands in the input box.
- **Worked failures in the prompt**, not just rules ("maybe the sidebar should collapse? idk" → WRONG "Implement a collapsible sidebar"). The first tighten run dropped a pick ("B if that's the way to do it" lost the B); a rule plus an example fixed it. Same finding as [llm-summarizer-canonicalizes-user-content.md](./llm-summarizer-canonicalizes-user-content.md): the abstract rule alone does not hold. Keep the examples off your test set, or the rerun is rigged.
- **Format the way the target reads best** (Anthropic's guidance): the task and intent up front, short lists for separate points, pasted material (code, logs, errors) unchanged, wrapped in a tag named for what it is, placed before the question. No headings, no bold.
- **Show the rewrite before sending**, with the original kept, and a cheap mechanical warning (hedge words and question marks counted in both, re-checked as the user edits). Swap stylistic tics in code rather than trusting the prompt (em dashes: 14 in 16 tidy rewrites before the code swap).

## Two traps in judging it

- **A preservation-heavy prompt barely shortens anything, and that says nothing about the text.** With "keep every detail" plus a one-line "use few words", Gemma 4 26B cut 3%, and I wrongly concluded the user's messages had little filler. Told to rephrase freely, the same messages shrank 13–14%. Measure what a model does when actually asked to cut.
- **Count checks are fooled.** Qwen dropped "get what I mean, or can you look yourself?" and added a "?" after an "idk" elsewhere, so the question count matched. Read the rewrites; a stronger check compares the rewrite against the model's own KEEP list.

## Which model

Light tidying (typos, sentence breaks) was faithful on all three tested: qwen4:35b-a3b, gemma4:31b, gemma4:26b (26B-A4B: ~0.6 s a rewrite on an RTX 5090, ~17 GB). Real compression split them: **Gemma 4 26B dropped reasons and a whole question and left typos; Qwen 4 35B-A3B kept the reasons and fixed typos** (one slip in 17; ~1 s a rewrite once loaded, ~21 GB, ~50 s cold load). The public faithfulness proxy (Vectara summarisation hallucination, Nov 2026: Gemma 4 26B 5.2% vs Qwen 3.5 35B-A3B 10.5%) pointed the wrong way for this task: test on your own messages.

Honest value check: the user's messages average ~100 tokens against a ~5,200-token request, so trimming saves about 1%. The gain is clarity, not cost.

**A model that cannot turn thinking off (2026-12-20).** Muse Glimmer 1.5 ignores `enable_thinking: false`; its least is `reasoning_effort: low` (none and minimal map to low). At low it kept every hedge in the same 17-message test, rewrote at about 1 s a message, and added a question mark only where the user had asked a question without one. So a rewriter list needs a thinking setting per model, recorded with the test it passed, rather than one "thinking off" switch for all.

## Pick a helper model by its exact name

The Optimize button had silently stopped working first: it chose "the first installed model whose name starts with `qwen4`", written when only `qwen4:35b-a3b` existed. A later install, `qwen4-unbound` (40 GB, over the card's 32 GB), shares the prefix, and Ollama's `/api/tags` lists newest first, so every rewrite now loaded a model that spilled to the CPU, and the `catch` that swallowed the failure made it look like the button did nothing. Match helper models by exact id, give no "whatever is installed" fallback (an untested model may drop hedges), and show the reason when the call fails.
