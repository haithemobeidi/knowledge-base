---
stack: [claude-code, cli, llm]
kind: gotcha
last_verified: 2026-12-13
---

# The `claude` CLI run by your app loads the user's whole Claude Code setup: make it lean with flags

**One-liner:** an app that runs `claude --print` as its Claude backend gets everything the user has installed: every skill, every claude.ai connector, plugins, hooks and the global `CLAUDE.md`. That costs ~35k tokens before the first word, lets a matching skill hijack a general question, and with `--dangerously-skip-permissions` lets a chat act through Gmail or Drive unapproved. Strip it per chat with `--disable-slash-commands`, `--strict-mcp-config`, `--setting-sources`, `--tools` and `CLAUDE_CODE_DISABLE_CLAUDE_MDS=1`: a plain chat drops to ~5k.

*Found 2026-12-13 in LLM Hub (Tauri app, Claude via the CLI as a subprocess): asked "what's the best agent harness", the reply opened with "The claude-api skill loaded but it covers building on the API…". Measured on CLI 2.1.346 with one short question on Haiku 5.5.*

## What gets loaded, measured

| Setup | Tokens at start | Tools | Connectors | Skills |
|---|---|---|---|---|
| Default (what the app ran) | ~35k | 29 | 6 | 74 |
| `--disable-slash-commands --strict-mcp-config --setting-sources project,local` | ~29k | 27 | 0 | 0 |
| + `CLAUDE_CODE_DISABLE_CLAUDE_MDS=1` | ~28.5k | 27 | 0 | 0 |
| + `--tools "WebSearch,WebFetch"` (a plain chat) | **~5.2k** | 2 | 0 | 0 |

Claude Code's built-in tools are most of the weight (~25k). A coding chat needs them; a plain chat does not.

## The flags

- `--disable-slash-commands`: no skills or commands. A skill whose description says "load for any question about LLMs or agents" otherwise answers questions it was never meant for.
- `--strict-mcp-config` with no `--mcp-config`: no MCP servers, including the claude.ai connectors the user enabled in the web app.
- `--setting-sources project,local` for a chat in a project folder: the project's settings and hooks load, and its `CLAUDE.md`/`AGENTS.md` with them (dropping `project` dropped the project's instructions too: tested). For a chat run from the **home folder**, use `local` only: there `<cwd>/.claude/settings.json` *is* the user's own settings file, so "project" brings the user setup back under another name. A project's own start hook can add a lot (one added ~7.5k).
- `--tools "WebSearch,WebFetch"` (or `""` for none): only those built-ins. The option is variadic: a prompt written after it is read as a tool name ("was read as a value of --tools"); pass the prompt on stdin or after `--`.
- `CLAUDE_CODE_DISABLE_CLAUDE_MDS=1` (environment): no instruction files at all. **Undocumented**, found by searching the CLI binary for `CLAUDE_CODE_*` names; if an update drops it, only the global instructions come back.
- `--bare` would do most of this in one flag, but it requires `ANTHROPIC_API_KEY`: a subscription login does not work.

## Measuring it yourself

Run `claude --print --verbose --output-format stream-json --no-session-persistence --model <small model> -- "<question>"` with the flags under test, in the folder the app would use:

- the `system`/`init` event lists `tools`, `mcp_servers`, `slash_commands` and `plugins`;
- the `result` event's `usage` gives the starting context: `input_tokens + cache_creation_input_tokens + cache_read_input_tokens` for a one-request answer.

To prove what is **in context**, ask "does your context contain <phrase>? YES or NO" with `--tools ""`. With tools on, the model may go and read the file, answer YES, and the usage triples (three requests): that proves nothing about what loaded.

Organization-managed plugins stay loaded whatever the flags; they are small.
