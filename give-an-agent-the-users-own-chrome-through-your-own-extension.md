---
stack: [chrome-extension, mv3, playwright, mcp, cdp, agents]
kind: technique
last_verified: 2026-12-22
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

## The extension must check the server too (2026-12-20)

The check above runs one way: the program refuses anything that is not the extension. The extension refused nothing: it scanned its ports, connected to whatever answered `/hello`, and obeyed it (list tabs, take one, full CDP in the tabs it held, and, until removed, a site's cookies). Any local program binding a free port first, or code inside an agent sandbox that can serve on the host's loopback, could pose as the agent's bridge and skip every approval the app applies to the agent's tool calls. A second opinion's security review found it; reading `background.ts` confirmed it.

The fix that held (LLM Hub, pause A, 2026-12-21):

- **Chrome Native Messaging in place of the port scan.** Chrome starts a small host program over stdin and stdout, and only for an extension id the host's manifest lists (`allowed_origins`); there is no port to answer on. Registering it is a JSON manifest plus one registry value (`HKCU\Software\Google\Chrome\NativeMessagingHosts\<name>`, default value = the manifest's path) or a file in `~/.config/google-chrome/NativeMessagingHosts/` on Linux. Copy the host to a folder of its own first: a host Chrome is running locks its file, which would block rebuilding it in place. Framing is a 4-byte length in native byte order, then JSON; Chrome takes at most 1 MB a message from the host.
- **A mutual proof between the host and the app.** The app writes its ephemeral loopback address and a fresh key to a file only it and the host can read (not inside any agent sandbox). Each side proves the key with an HMAC-SHA256 of the other's fresh challenge, labelled by who answers (so an answer cannot be played back the other way), compared in constant time; the key itself never crosses. The app answers first, so a host that finds a stale address (the app crashed, a stranger took the port) gives nothing away. Tested: the real host against the live app; a fake host was hung up on; a fake app at a stale address was refused and sent nothing.
- **Drop the riskiest ability outright.** Raw cookies for a script were the shortest path to an account takeover and nothing the user did needed them.

**Done since (2026-12-22):** the agent's bridge is a client of the app, and the browser tools run in a second sandbox that opens no project. The agent's own sandbox holds only a thin line to the app, which lets a call through with a ticket for exactly that tool and those arguments, left by an approved step, used once, and dead when the reply ends (not by a clock: a whole batch waits until every box in it is answered).

**Blocking the cookie commands is not enough.** The network reports carry them too: `Network.requestWillBeSentExtraInfo` and `Network.responseReceivedExtraInfo` hold the raw `Cookie` and `Set-Cookie` headers. Strip those headers from every event you pass on.

## Traps

- **Chrome paints only the tab in front,** so `Page.captureScreenshot` on a background tab never finishes (5 s timeout, hidden and normal Chrome alike). Make the tab active for the capture, then put the old one back.
- **A resting MV3 worker finds your program late.** Alarms fire every 30 s at best; also look on `tabs.onActivated`. Probe with `fetch` first: a refused WebSocket shows up as an extension error. Once connected, a ping every 20 s keeps the worker awake.
- **Approve the address, not the tab number.** The user agrees to a URL; check that the tab is still there when you take it.
- **Testing:** load the unpacked extension into a scratch profile with `--remote-debugging-pipe --enable-unsafe-extension-debugging` and `Extensions.loadUnpacked`. It works in `--headless=new` too, so no window appears. Build the test copy with a Native Messaging host name of its own: Chrome on Windows finds hosts only in the registry, never in the scratch profile, so a shared name would repoint the user's real extension. Remove the key at exit.
- **The user's profile is signed in everywhere, and page text can try to steer the model.** Ask for each tab, and ask every time for cookies, scripts and uploads. Chrome's "started debugging this browser" bar cannot be hidden.

Related: `host-a-coding-agent-in-your-app-over-acp.md`, `claude-in-chrome-traps.md`, `mv3-service-worker-fetch-bridge.md`.
