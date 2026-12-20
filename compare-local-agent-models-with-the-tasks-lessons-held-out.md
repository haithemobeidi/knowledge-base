---
stack: [llm, local-models, coding-agents, testing]
kind: technique
last_verified: 2026-12-20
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

## Related
- [[a-rule-in-an-agents-instructions-loses-to-a-long-chat-put-it-in-the-message]]: the per-message lesson note both models followed.
- [[llm-prompt-rewriter-keeps-hedges]]: another model comparison, run on real messages and read by hand.
- [[host-a-coding-agent-in-your-app-over-acp]]: the agent setup these runs used.
