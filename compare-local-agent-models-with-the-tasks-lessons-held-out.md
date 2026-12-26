---
stack: [llm, local-models, coding-agents, testing]
kind: technique
last_verified: 2026-12-25
---

# To compare local agent models on a task, hide what an earlier model learned about it

**One-liner:** a second model tried on a task the first one already struggled through can simply read the answer: the lessons written from the first try, their one-line summaries in the index, and the first try's code. Move all of it aside, reversibly, before the second model starts; give a debugging prompt as the symptom only; and run each model's attempt in its own clean copy so the diffs can be compared.

*LLM Hub, 2026-12-20: Muse Glimmer 1.5 (dense 30B) against Qwen3.8 Flash-Next 125B (mixture of experts), both on Basalt as the Hub's local agent (Qwen Code), on a YouTube Shorts skipper the 125B had built and debugged earlier, then on a real two-bug fix in a clone of the Hub.*

## What to hide

- **The lessons and their index lines.** One README one-liner held the whole trick ("A Shorts helper that skipped on the `<video>`'s `ended` event never ran: YouTube sets `loop`…"). Removing the files is not enough: the agent's lesson list and the README carry the summaries.
- **The earlier attempt.** The 125B's extension sat in the agent's default workspace, which the agent reads without asking.
- **Anything a search would find.** After hiding, grep the Knowledge Base for the task's words (here `shorts`, `autoscroller`); unrelated hits can stay (two marketing articles about Shorts views did).

## Hiding without losing anything

Move the files to a holding folder outside both the Knowledge Base and the agent's workspace, keep a copy of the original README, drop only the lines naming the moved files, and track the restore as an open item. Never commit the Knowledge Base while files are out: the deletion shows in `git status`, and another session's wrap could commit it. To restore, first check the current README equals the original minus the removed lines (nobody wrote meanwhile), then move the files back and copy the original README over.

## Running the comparison

- **Symptom-only follow-ups.** "The video started again" (not "a looping video never fires `ended`") tests whether the model can find the cause. Glimmer found it from that one line.
- **One clean clone per attempt.** `git clone` the project into the workspace, remove its `origin` so nothing can be pushed, let model A work, save `git diff` outside the workspace, reset, then model B on the same prompt.
- **Measure the fixes, not the claims.** Both models said "fixed" and both typechecked; laid out in a real browser, one fix doubled the height of lists ([[react-markdown-show-single-line-breaks-without-blank-lines-in-lists]]).
- **Read the transcripts too.** Both models followed the same "if something is broken, read the lesson list first" note; the 125B opened two articles (and searched the user's whole Documents folder for them, which raised an approval prompt), Glimmer judged from the one-liners and said none fitted.

## Score time to a right answer, not tokens per second (2026-12-25)

A 95B model writing about 35 tokens a second was nearly dropped for being half as fast as a 35B writing about 75. The user's objection: three tries with the fast one can cost more than one with the slow one. Three coding tasks with hidden checks, up to 3 tries each, 12 minutes a try:

| | Slow 95B | Fast 35B |
|---|---|---|
| Right first time | 3 of 3 | 1 of 3 |
| Never right in 3 tries | none | 1 |
| Total time | 29.6 min | 24.6 min, one task still wrong |

On everyday jobs (find files, tidy a folder) the fast one got 16 of 16 in seconds. So the answer was both: fast for everyday, slow for hard work. Decide the tries, the time limit and the hidden checks before the first run, and never stop a slow model's test early on speed alone. One run per task is a small sample: a repeat of one task went the other way.

**Check the power mode before measuring on a laptop.** Ours sat in power-saver on the charger; performance mode wrote 13 to 19% faster and read prompts 45% faster. And tell the user when the tests end: their own chats slow the model down, and the tests slow their chats.

## Related
- [[a-rule-in-an-agents-instructions-loses-to-a-long-chat-put-it-in-the-message]]: the per-message lesson note both models followed.
- [[llm-prompt-rewriter-keeps-hedges]]: another model comparison, run on real messages and read by hand.
- [[host-a-coding-agent-in-your-app-over-acp]]: the agent setup these runs used.
