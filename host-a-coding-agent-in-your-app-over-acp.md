---
stack: [llm, agents, acp, claude-code, qwen-code, tauri, rust]
kind: technique
last_verified: 2026-12-13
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
- **Unproven when written:** the Claude adapter on a subscription login (not only an API key), and Qwen Code's shell on Windows. Prove both with a no-UI spike before designing screens.

Related: `claude-code-cli-as-a-subprocess-loads-the-users-whole-setup.md` (what the plain CLI route costs).
