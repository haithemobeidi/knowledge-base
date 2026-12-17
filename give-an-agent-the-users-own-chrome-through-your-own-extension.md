---
stack: [chrome-extension, mv3, playwright, mcp, cdp, agents]
kind: technique
last_verified: 2026-12-16
---

# Give an agent the user's own Chrome with a small extension of your own and Playwright's tab control

**One-liner:** Microsoft's Playwright Extension (`packages/extension` in microsoft/playwright, Apache-2.0) has a core that makes a set of Chrome tabs look like a browser over the DevTools protocol. Keep that core, replace its connect page with your own connection, and `@playwright/mcp --cdp-endpoint ws://…` drives the user's signed-in tabs with all its tools.

*Built and tested 2026-12-16 for LLM Hub on Windows with Chrome, `@playwright/mcp` 0.0.87 and extension source 0.7.0: 20 end-to-end checks in a throwaway Chrome, then through a real agent.*

## When the stock extension is enough

Install it and run `@playwright/mcp --extension`. Write your own only if you need what it lacks: it opens a connect page for each connection, and it cannot tell the agent which tabs the user has open.

## The shape

```
agent ── MCP ── bridge (Node) ── 127.0.0.1 ── extension worker ── tabs
                  └─ @playwright/mcp --cdp-endpoint ws://127.0.0.1:<port>/cdp/<secret>
```

- **Reuse:** `clientSession`, `ownedTab`, `tabRegistry`, `tabGroupManager`, `cdpPolicy`, `channel`, `chromeListeners`. `ClientSession` already answers the browser-level commands Playwright sends on connect, so the bridge only passes messages through: one extension socket per Playwright connection, plus one control socket for your own requests.
- **The bridge is an MCP server that wraps Playwright's:** pass every message on, add your tools to the `tools/list` answer, and answer those calls yourself. Ours: list open tabs, take a tab, give it back, cookies for a site.
- **After taking a tab, select it.** Playwright appends it to its list and stays on the old one. It also opens an empty tab of its own when it starts with none; close that one.

## Who may connect

Any web page can reach a port on 127.0.0.1. Accept the extension's sockets only from `Origin: chrome-extension://<id>` (a `key` in the manifest fixes the id), and put a random secret in the path Playwright uses, refusing any request there that has an origin.

## Traps

- **Chrome paints only the tab in front,** so `Page.captureScreenshot` on a background tab never finishes (5 s timeout, hidden and normal Chrome alike). Make the tab active for the capture, then put the old one back.
- **A resting MV3 worker finds your program late.** Alarms fire every 30 s at best; also look on `tabs.onActivated`. Probe with `fetch` first: a refused WebSocket shows up as an extension error. Once connected, a ping every 20 s keeps the worker awake.
- **Approve the address, not the tab number.** The user agrees to a URL; check that the tab is still there when you take it.
- **Testing:** load the unpacked extension into a scratch profile with `--remote-debugging-pipe --enable-unsafe-extension-debugging` and `Extensions.loadUnpacked`. It works in `--headless=new` too, so no window appears.
- **The user's profile is signed in everywhere, and page text can try to steer the model.** Ask for each tab, and ask every time for cookies, scripts and uploads. Chrome's "started debugging this browser" bar cannot be hidden.

Related: `host-a-coding-agent-in-your-app-over-acp.md`, `claude-in-chrome-traps.md`, `mv3-service-worker-fetch-bridge.md`.
