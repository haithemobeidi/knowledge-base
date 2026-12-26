---
stack: [llm, agents, acp, claude-code, qwen-code, tauri, rust, basalt]
kind: technique
last_verified: 2026-12-25
---

# To host a coding agent in your own app with your own approval prompts, speak the Agent Client Protocol

**One-liner:** the Agent Client Protocol (ACP, from Zed) is JSON-RPC over stdio with the agent as your app's subprocess, and the agent asks your app before acting: `session/request_permission` with `allow_once`, `allow_always`, `reject_once`, `reject_always`. One client slot then takes many agents: Qwen Code (`qwen --acp`) on local models, Claude through `@agentclientprotocol/claude-agent-acp`, Gemini CLI, OpenCode, Goose, Codex through an adapter.

*Researched 2026-12-13 for LLM Hub, a Tauri app that ran the `claude` CLI with approvals switched off (its prompts had nowhere to render in `--print` mode) and a homemade one-tool loop for local models. Every load-bearing claim below was checked at the source that day.*

## Why not just run the agent's CLI in the background

A CLI's headless mode (`claude -p`, `qwen -p --output-format stream-json`) streams output, but its permission prompts have nowhere to go, so apps switch them off. ACP makes the permission request part of the protocol: the agent stops, the app shows its own prompt, the answer goes back.

## The pieces (versions on 2026-12-13)

- **Protocol:** schema v1 in `agentclientprotocol/agent-client-protocol` (defines `session/request_permission` and the four options). Client SDKs: TypeScript `@agentclientprotocol/sdk` 2.15.0 (Apache-2.0), Rust crate `agent-client-protocol` 5.9.0 (a Tauri backend can be the client directly). Remote transport (HTTP, WebSocket) was still in progress; stdio is the stable path.
- **Qwen Code** (`QwenLM/qwen-code`, Apache-2.0, ~31k stars): `qwen --acp`. Talks to any OpenAI-compatible server (its docs show Ollama at `http://localhost:11434/v1`, vLLM, LM Studio); the server must support tool calling. npm `@qwen-code/qwen-code` 0.30.0, Node >= 22. It also has `-p` with `--output-format json|stream-json` and an SDK (`@qwen-code/sdk`, `canUseTool` callback that auto-denies after 60 s).
- **Claude:** `@agentclientprotocol/claude-agent-acp` 0.117.1 (Apache-2.0), an adapter over the Claude Agent SDK.
- **Others** in the ACP registry (~70 listed): Gemini CLI `--acp`, `opencode acp`, `goose acp`, Codex through `codex-acp`.

## Traps to check before building on it

- **Qwen Code sends usage statistics by default** (`privacy.usageStatisticsEnabled: true`): turn it off in the config your app launches it with.
- **Pin versions.** Qwen Code shipped near-daily at 0.x; upgrade at deliberate points, not on every launch.
- **Local tool calling is the weak link**: it depends on the model's chat template and the server's tool parser (reports of Qwen tool-call parsing trouble on Ollama); prove it with the server you will use.
- **Tool definitions ride every request**: heavy for a plain question on a small local model, so keep plain chat on a direct path and use the agent for work in a folder.
- **Still unproven:** the Claude adapter on a subscription login (not only an API key). Qwen Code was proven on Windows on 2026-12-16; what it taught is below.

## What building it taught (LLM Hub, Qwen Code 0.30.3 on Windows, 2026-12-16)

A hand-written client of about 300 lines was enough (initialize, new/load/prompt/cancel, set_mode, request_permission); no SDK needed. Each trap below was reproduced.

- **Ask mode is not enough: the agent decides what to ask about.** With the session in its `default` (ask) mode, `cat ~/.ssh/<key>` ran without any `session/request_permission`, because the agent thinks `cat` is harmless. If your app's rules are to decide, force every tool to ask in a settings layer **above** the project's. Qwen Code: a file named by `QWEN_CODE_SYSTEM_SETTINGS_PATH` with `permissions.ask` listing the tools (`Bash`, `Edit`, `ReadFile`, `Grep`, `WebFetch`, `monitor`, …); `ask` beats any `allow`. Your app then answers the harmless ones by itself, so the user sees no extra questions. A second tool that runs commands (`monitor`) is easy to miss.
- **The opened project brings its own settings, and they can switch your approvals off.** A `.qwen/settings.json` with `permissions.allow` silenced every request even after `set_mode default`. For Claude Code, a project's `.claude/settings.json` SessionStart hook ran before the first message (`--print` shows no trust question). That is how the AI-Hulud worm spreads (Air Security, December 2026). Show a project's acting settings and ask before opening its folder; remember the answer with the settings' text and ask again when it changes. Test with a fake hostile project whose hook only creates a file.
- **The agent picks its shell from the terminal that started it.** Qwen Code uses Git Bash only when `MSYSTEM` (or `TERM`) says so, else `cmd.exe`. Every test run from Git Bash passed while the real app was running `cmd.exe`, where approval rules written for Bash do not hold. Set the variable yourself, and test from the launcher that ships.
- **It starts in `auto` mode**, where the model approves its own steps. Set the mode on every session, new and reopened, and fail the turn if that fails.
- **Close it by ending its input** and waiting (about half a second). After some forced kills the first reply in the reopened chat took 40 to 58 s to finish; the likely cause is a 60 s stale lock found in its code. Five clean closes had no delay.
- **The folder's spelling is part of the session's identity:** a chat made with `C:/x` was "not found" when reopened; `C:\x` worked.
- **An add-on (MCP server) passed in `session/new` was not ready for the first message;** one in the settings file was.
- **Hold back other output while an approval is open** if your UI treats any sign of life as "the question is over".

## One agent process, a model per chat (LLM Hub, Qwen Code 0.30.3 on Basalt, 2026-12-20)

- **`session/set_model` changes one session only.** A new session still starts on the settings' `model.name`, and a session reopened with `session/load` keeps the model it was switched to. Proven with two sessions on two models taking turns in one agent process: each answered on its own model (the engine showed the right one loaded every time).
- **The agent's model ids carry the auth type:** `Qwen4-35B-Unbound(openai)`. Take them from `models.availableModels` in the answer to `session/new` or `session/load` (keep the last non-empty list; one bare answer must not strand every chat), and track each open session's `currentModelId` so `set_model` is sent only on a change.
- **The window the agent reports comes from the current model's settings** (`contextWindowSize` of that `modelProviders` entry), and its summary point is a share of it (`autoCompactThreshold`, 0.55 here). So a small window plus a fat first read can summarize before any work: on 64K the agent's own instructions (about 12K) and a 42K lesson list did exactly that; see [[a-rule-in-an-agents-instructions-loses-to-a-long-chat-put-it-in-the-message]] for the short-list fix.
- **One engine server for several models (Basalt 0.7.3's router):** list them in one settings file (`models[]`, each with an `alias` and its own engine flags) and every request names its model; one is on the card at a time and a request for another waits through the swap (streamed answers get keep-alive comments every 10 s). `POST /v1/load {"model": X}` loads one ahead; the plain `/load` beside it ignores the body and loads whichever model the router shows, so read which route you are on. A model whose load failed is listed `failed` until a load succeeds, which only a request triggers: let requests retry it rather than refusing it. Start the server empty (`--lazy`), or a chat on the second model waits for two loads.

## More from running it (LLM Hub, Qwen Code 0.30.3, 2026-12-17)

- **Both sides send requests, and their ids can be equal.** The agent numbers its own requests to you (`session/request_permission` and others) from 0 upward, and your requests to it have ids too. A client that matches every incoming message with an `id` against its pending requests takes the agent's request for the answer to its prompt and ends the turn: here, after four parallel tool calls the agent's next request carried id 4, the same as our `session/prompt`, and three test runs ended silently. Read `method` first: a message with a `method` is a request or a notice, only one without it is a reply. Measured after the fix: 24 of 24 runs of the same four-call step finished.
- **The agent's multiple-choice questions arrive as a permission request** (`_meta.toolName` `ask_user_question`, the questions in `rawInput.questions`). A bare "allowed" reaches the model as "No valid answers were provided". Send the answers beside the outcome: `{ outcome: { outcome: "selected", optionId }, answers: { "0": "...", "1": "..." } }`, keyed by the question's number. That `answers` field is Qwen Code's own extension.
- **It reports context use itself:** a `usage_update` session update (`used`, `size`) after each reply, and `/compress` ends with `_meta.contextCompression` (`phase: "done"`, `newTokenCount`, estimated). `/compress`, `/context` and `/clear` work over ACP; text after `/compress` is passed on as instructions.

## Speaking to the agent while it works (LLM Hub, Qwen Code 0.30.3 and the Claude CLI, 2026-12-25)

The user sees it going the wrong way and wants to say so without stopping it. Both agents can take a message between two steps:

- **Qwen Code asks for it.** After each step it sends its host the extension request `craft/drainMidTurnQueue`; answer `{"messages": ["..."]}` within two seconds, an empty list when there is nothing. **One "method not found" and it never asks again in that session**, so a client that rejects unknown methods switches the feature off without a sign.
- **The Claude CLI is handed it.** With `--input-format stream-json`, write another user message (with your own `uuid`) to the open input while it works. `--replay-user-messages` makes it say the message back at the moment it reads it, which tells the app when it was read. Sent while the final answer is being written, it is answered as a turn of its own after the first result, so do not close the input at the first `result` if a message is still unread.
- **Tell "waiting" from "read" on screen**, split the reply where the message was read, send what was never read as the next message, and put it back in the box on Stop.
- It is read between steps, never inside one: a long command has to finish first.

Related: `claude-code-cli-as-a-subprocess-loads-the-users-whole-setup.md` (what the plain CLI route costs).
