---
stack: [llm, agents, local-models, prompting, qwen-code]
kind: gotcha
last_verified: 2026-12-17
---

# A rule in an agent's instruction file loses to a long chat: put the rule in the message

**One-liner:** a local coding agent ignored "check the lessons first" when it was one rule among others in its instruction file, followed it when it was the first section worded as an order for its first tool call, and still ignored it in a long chat full of its own earlier guesses. A one-line note added to every user message made it follow the rule every time. Test a rule where it will be used, in a long chat, not only in a fresh one.

*LLM Hub, Qwen Code 0.30.3 with Qwen4-35B-A3B (Unbound, NVFP4) on Basalt, 2026-12-17. Task: a real bug that a Knowledge Base lesson describes; scored by hidden checks. Without the lesson the model solved it 0 of 5 times; with it, 13 of 13.*

## What was measured

| Where the pointer to the lessons was | Opened the lessons | Solved |
|---|---|---|
| In the user's message ("lessons are in lessons/, look there first") | 8 of 8 | 8 of 8 |
| One section near the end of `QWEN.md`, "when something is broken, read the list first" | 0 of 3 | 1 of 2 |
| First section of `QWEN.md`, "your FIRST tool call is read_file on ...", fresh chat | 5 of 5 | 5 of 5 |
| Same file, in a copy of the user's own 100K-token chat, at the moment they asked | 0 of 3 | 0 of 3 |
| Same chat, plus a one-line note appended to the message by the app | 3 of 3 | 3 of 3 |

In the long chat the model carried on with what it had been doing (blaming the web view, swapping in test pages), exactly as it had for the user. The same chat also went back to an old habit the instruction file had just corrected (a background `sleep` to wait), so this is not about one rule.

## The rule

- **What must happen every time goes in the message.** The app can append a short note to every message it sends the agent, marked as coming from the app, not from the user: "[Note from the app: if this is about something broken ..., your first tool call is ...]". About 70 tokens per message.
- **Keep the instruction-file version too**, first in the file and worded as an order ("your FIRST tool call is"), not as advice. It covers runs where the app's note is missing.
- **Make the rule conditional on the situation it is for.** Worded "if this is about something broken", it read the lesson list in the bug hunt and left it alone in three building tasks.
- **Test it in a copy of a real long chat:** cut the user's session file just before the message, point its paths at a copy of the project, and send the same message with and without the change.

## Related

- [a-window-that-opens-blank-with-no-error-is-often-a-script-that-never-stops.md](./a-window-that-opens-blank-with-no-error-is-often-a-script-that-never-stops.md): the lesson the agent needed.
- [replayed-chat-history-makes-a-model-take-on-another-models-identity.md](./replayed-chat-history-makes-a-model-take-on-another-models-identity.md): another case of chat history outweighing instructions.
