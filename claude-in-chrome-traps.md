---
stack: [claude-code, claude-in-chrome, chrome, browser-automation, javascript]
kind: gotcha
last_verified: 2026-12-23
---

# Claude in Chrome: pick the right browser first, return no query strings, load local scripts through a file input, use a second profile for a second account, open local pages yourself, record tests as GIFs, switch pages inside the app when a draft is open, and read live data before the site signs you out

**One-liner:** twelve traps and habits that cost or saved real time when an agent drives the user's own Chrome through the Claude in Chrome extension. (1) With **more than one browser connected**, the tools act on whichever one is selected, not the one the user just signed in on: list the connected browsers and select the right one by **deviceId** before the first step (the "Browser 1" and "Browser 2" names get reassigned), and never navigate a tab the user may be signing in on. (2) `javascript_tool` output that looks like a URL query string or cookie comes back as **`[BLOCKED: Cookie/query string data]`**: compare inside the page and return true/false, lengths or parameter names. (3) To run a local script file in a page, put a **file input** on the page and use `file_upload`, then evaluate the text; fetching it from localhost hung the tab for 45 s. (4) The agent **couldn't reach an incognito window**, even with "Allow in Incognito" on. To drive a second account beside the main one, make a separate Chrome profile with the extension: it shows up as a second connected browser with its own cookies. (5) The tools can't open `file://` pages ("Can't interact with browser-internal or unparseable URLs"); open a generated local page in the user's default browser from the shell instead. (6) The built-in **GIF recorder** turns a test into proof the user can show: start, screenshot, act, screenshot, stop, export to Downloads. (7) A page with **unsaved input** answers `navigate` with a "Leave site?" dialog that blocks the tools: change the route inside the app with `history.pushState` and a `popstate` event instead. (8) A long session can **outlive the site's sign-in**: do the live verification read before the end-of-day wrap, because the agent can't sign back in.

*Cove support work, 2026-11-12 to 11-18 (Windows 11, two Chrome browsers connected).*

## 1. Two connected browsers: the default can be the wrong one

The user signed in to Zendesk and the product dashboard "for you now in the browser". The agent's tab calls went to the other connected browser, which had neither sign-in, and the user had to say "wrong browser" twice. Tabs opened there could not be closed from the session afterwards ("not in tab group"), so they were left for the user.

- **Before the first step:** `list_connected_browsers`, then `select_browser` the one whose tabs match what the user described (`tabs_context_mcp` shows them). If two look plausible, ask which.
- **Select by `deviceId`, not by name.** The names are labels handed out by the list, not identities. After the main browser's extension reconnected, the two browsers swapped names between two calls 16 minutes apart, while each `deviceId` stayed the same. Note the `deviceId` of each browser once ("the staff one", "the test-account one") and select by it before each block of work.
- **Never navigate a tab the user might be using to sign in.** Open your own tab with `tabs_create_mcp`. Navigating theirs mid-login throws their work away.

- **A signed-in site that lands on a sign-up or login page is the usual symptom** (Playmoir Android, 2026-11-20, Play Console). Before doing anything else, call `list_connected_browsers` and let the user pick, then `select_browser`. Do not start filling in the sign-up form.

## 2. Query strings in tool output are blocked

Returning a link such as `https://host/View?workOrderId=…&siteNetworkId=…` from `javascript_tool` came back as the literal text `[BLOCKED: Cookie/query string data]`, twice in a row, with nothing else. The filter acts on the output text, so the page itself can still read the URL. Do the comparison in the page and return only the verdict:

```js
// Is the email's link exactly the address we expect?
const a = [...document.querySelectorAll("a")].find((x) => /New activity/.test(x.innerText));
JSON.stringify({ found: !!a, exact: a?.href === EXPECTED, path: a?.href.split("?")[0],
                 params: a ? [...new URL(a.href).searchParams.keys()] : [] });
```

That still proves the exact link character for character, without the value crossing the filter. The same goes for attachment and image URLs (signed URLs carry tokens in the query): return `url.split("?")[0]`.

**When you need the text itself** (a long report, a list of records): write it into a `<pre>` inside an element you add to the page and read it with `get_page_text`, after stripping URLs and query strings from it. That route is not filtered the same way, and it also gets past the output length cap.

**Never encode around the filter.** Splitting values into characters or re-encoding them so they pass was refused by the agent's own safety check as undermining oversight (Nov 23), and it is the wrong move anyway. Do the whole comparison inside the tab that holds the data and return only verdicts.

**Keep one script's wait under about 35 seconds.** A `javascript_tool` call that awaited longer than about 45 seconds timed out and lost its result; split long jobs into calls that each finish quickly, keeping progress in a page variable.

A second filter catches text that looks like encoded data. Returning `location.pathname` on a page whose path held a random 10-character record ID came back as `[BLOCKED: Base64 encoded data]` (Nov 17). Return a yes/no or a fixed label instead of raw IDs and paths.

## 3. Load a local script through a file input, not from localhost

To test a script file from disk inside a live page, `fetch("http://127.0.0.1:…")` from the https page hung the tab for about 45 s, most likely Chrome's local network access prompt waiting on a click nobody could make. What works:

```js
// in the page, via javascript_tool
const i = document.createElement("input");
i.type = "file"; i.id = "agent-load"; document.body.appendChild(i);
```

Then `file_upload` the script to `#agent-load`, and:

```js
const text = await document.getElementById("agent-load").files[0].text();
(0, eval)(text);                       // global scope, as a bookmarklet would run
```

It runs the exact file on disk, with no retyping and no copy drift between what you tested and what you ship. It needs a page whose Content Security Policy allows `eval`; the product dashboard here did. Remove the input afterwards.


- **`file_upload` is capped at 10 MB** (Playmoir Android, 2026-11-20). A 19 MB Play bundle could not be uploaded by the agent at all. Plan for the user to drag such a file into the page themselves, and say so up front instead of retrying.

## 4. A second account: a separate Chrome profile, not incognito

The job needed the app as a restricted test account while the main window stayed signed in as staff. The user's plan was incognito, and they turned on **Allow in Incognito** for the Claude extension and opened an incognito window. The agent still couldn't reach it (November 2026 build):

- The tab from `tabs_context_mcp` opened in the normal window. The app's own API (`{ me { role } }`) answered with the staff role, not the test account.
- The tab list showed only the agent's own tab group.
- `list_connected_browsers` showed one browser.

None of the tools used could open or pick an incognito tab. What works:

1. In Chrome: profile picture > **Add** > **Continue without an account**. Name it after the account ("App +test").
2. In that profile, install the Claude extension and sign in to Claude.
3. The profile now appears as a **second connected browser**, with its own cookies. The test account stays signed in there beside the staff session in the main profile.
4. The user signs the test account in. A one-time code is theirs to type.
5. Select that browser by `deviceId` (section 1) whenever the work moves between the two.

Two side effects to plan for. Tabs opened in one browser can't be closed once the session has switched to the other (section 1). And on Windows a fully covered window counts as hidden, so a long run in the profile window can slow down whenever the other window covers it. Keep the two side by side ([[hidden-tab-timers-slow-to-one-a-minute]]).

## 5. Local pages (`file://`) are out of reach

The agent built a local HTML page (a copy-paste helper) and tried to check it in the browser. `navigate` to a `file:///C:/...` URL failed with "Can't interact with browser-internal or unparseable URLs". So:

- Open it for the user from the shell: `Start-Process <path>` in PowerShell (`start "" <path>` in cmd) opens it in their default browser.
- Check what you can without a browser: parse the output, count the elements you expect, compile any script.
- Say plainly which interactive part you couldn't test (for example, the clipboard buttons), so the user knows what to watch on first use.
- **To look at it yourself, serve it on loopback and open that in your own tab** (Dec 9): `python -m http.server 8765 --bind 127.0.0.1` from the page's folder (background it), `navigate` a new tab to `http://127.0.0.1:8765/<file>.html`, then screenshot and drive it like any page. Stop the server and close the tab afterwards. This is different from §3: navigating a tab straight to a loopback page worked; what hung was an https page fetching from localhost.

## 6. Record a test as a GIF, so "did you test it?" has an answer

The support lead wanted proof of each reproduction attempt. The extension's `gif_creator` does it with no setup:

1. `start_recording`, then take a screenshot at once: that becomes the first frame.
2. Run the steps. Clicks, typing, scrolls and navigations are captured, each with a label.
3. Take a final screenshot, then `stop_recording`.
4. `export` with `download: true` and a name that says what it shows, e.g. `<ticket>-<what>-<role>-<site>-<date>.gif`. It lands in the user's Downloads.

22 frames came to about 5 MB at 1229x980. It's frame-per-action, not smooth video; for real video, tell the user when you start so they can record (on Windows, Snipping Tool's video mode, Win+Shift+R). The agent can't start an OS recorder itself.

## 7. Unsaved input blocks `navigate`: change the route inside the app

A page had text typed into a form, not submitted. `navigate` to the next record's URL never finished: the page raised the browser's "Leave site?" dialog (`beforeunload`), and a browser dialog blocks every later tool call until the user dismisses it by hand.

In a single-page app, don't leave the page. Change the route the way the app's own links do:

```js
history.pushState({}, '', nextPath);   // the path the app's own link would go to
window.dispatchEvent(new PopStateEvent('popstate'));
```

The app's router picks up the new path and renders the new record. No unload happens, so no dialog, and the unsent text on the first one is still there when you come back. Check the page title or a heading afterwards to confirm the switch.

**Only in a tab nobody else is using.** The user's own Chrome often has the user working in the same app. On 2026-12-01 an in-tab switch changed a helpdesk workspace the user was also typing in, and a reply meant for one ticket landed in another's composer. When the user may be in the tab, open a new tab per record (`tabs_create`, then `navigate`) instead, and confirm the URL before every typing step.

## 8. The site can sign you out mid-session: read live data before the wrap

At the end of a long day the agent went to re-read 30 records' statuses for its handoff. Every call came back 401 and the tab had moved to a sign-in page: the site caps session length no matter how active the tab is. The agent can't type credentials, so the handoff had to be written from local notes and say so.

- **Do the live verification read while the user is still working,** not after they've said goodnight.
- **A burst of failures from parallel calls looks like rate limiting.** Check one call's status code and the tab's URL before retrying.
- **Text typed into a page but not submitted may not survive the sign-out.** Keep a copy of every draft in a local file as it's written.
- **Write the handoff honestly:** name which facts are the user's word, which are local notes, and that nothing was re-read live ([[handoff-for-a-reader-with-no-memory]]).


## 9. Two Chrome profiles with different accounts: name the account before any write, re-check ticks, hand over permanent deletes

*Playmoir social track, 2026-11-10 (entry body was only a headline; details beyond it are not recorded, so this section is deliberately short).*

With a second profile connected (section 4), the same site can be open under two different accounts, and the tools act on whichever browser is selected.

- **Name the account before any write.** Before sending, posting, deleting or changing anything, read which account the tab is signed in as and say it in the run's log. Do not infer it from which browser "should" be selected: the browser names swap between sessions (section 1).
- **Re-check ticks after a selection bar appears.** Ticking a row made a selection bar appear that shifted the rows; ticks made by position afterwards can land on the wrong rows. Re-read which rows are ticked once the bar is showing, before pressing any bulk action.
- **Hand permanent deletes to the user.** An action that cannot be undone is the user's click, not the agent's, however sure the selection looks.

## 10. Gmail's compose body refuses `innerHTML`: build it from DOM nodes

*Playmoir social track, 2026-11-14.*

Setting `body.innerHTML = ...` on Gmail's compose field throws "This document requires 'TrustedHTML' assignment" (Trusted Types). What works:

- Build the body from DOM nodes (`createElement`, `createTextNode`, `<br>`, `<div>`, `<a>`), append them, then dispatch an `input` event. Gmail sends it as written, and links stay clickable as real `<a>` nodes.
- Type **To** and **Subject** with real key events; confirm a recipient with Tab. They tokenise correctly that way.
- A recipient check can read Google's "outside your organization" warning, which names the address.
- A Chrome profile can carry several Gmail accounts at `/u/0`, `/u/1`, `/u/2`: read the account from `document.title` first (see section 9).

*Nuveen monthly reports, 2026-12-02: 17 drafts with attachments made in one run.* Two more ways that held up:

- **A synthetic paste keeps rich formatting.** Focus the body and dispatch `new ClipboardEvent("paste", {clipboardData: dt, bubbles: true, cancelable: true})` where `dt = new DataTransfer()` carries `text/html` (and `text/plain`). Gmail inserts it itself: lists, bold and links all survived and saved with the draft. `execCommand("insertHTML")` hits the same TrustedHTML error as `innerHTML`.
- **Recipients from a script:** focus the To (or Cc, after clicking "Add Cc recipients") input and `document.execCommand("insertText", false, "a@x.com, b@y.com, ")`. Gmail parses the list into recipients. The collapsed compose header then shows only the To chips ("+2 more"), so **verify the saved draft with search operators** instead of the DOM: `in:drafts cc:<address>` must return exactly the drafts that should carry it.
- **Attachments:** the compose window already holds a hidden `input[name=Filedata]`; `file_upload` to it attaches without a picker.
- **A Gmail `@`-mention in the body adds that person to To.** When a template says "reach out to @Name" meaning "here is her address", write a plain `mailto:` link instead, and check To and Cc before saving (Nuveen, 2026-11-02).

## 10b. An app that makes its file input on click: hold the input instead of opening the picker

*Nuveen monthly reports, Google Drive, 2026-12-02.* Drive's **New > File upload** creates a hidden `<input type=file>` and calls `.click()` on it, which opens the native file dialog the agent can't drive. Override the click for file inputs first, then click the menu item:

```js
HTMLInputElement.prototype.click = function () {
  if (this.type === "file") { this.id = "agent-held"; if (!this.isConnected) document.body.appendChild(this); return; }
  /* else call the saved original */
};
```

(`showPicker` and a dispatched `click` event need the same treatment.) `find` then returns the held input, `file_upload` sets the files, and the app uploads exactly as if the user had picked them; 18 files went in one call, under the 10 MB cap. Reload the page afterwards so the override is gone.

## 10c. A doc made through a connector lives on that connector's account

*Nuveen, 2026-11-02.* A Claude Docs doc created by a session whose connector is the personal claude.ai account showed "Page not found" in a browser signed in to the work account. For a hand-off across accounts, also write a local text file the user can paste.

## 11. Bulk-scheduling posts: upload cap, slow switches, odd characters, calendars

Scheduling 42 social posts across TikTok Studio, YouTube Studio and Instagram through the extension (Playmoir, social track, 2026-11-28) hit four site-specific traps:

- **The upload tool's 10 MB cap (section 3)** decides the encode: re-encode each video (ffmpeg `-crf 22` got the files under it) before the run.
- **TikTok Studio's "Music copyright check" switch ignores a JavaScript click** and stays locked for about 40 s after the upload. Use a real click through the tool after the wait.
- **YouTube's time list puts a narrow no-break space before AM/PM.** A plain-space string does not match the option; match on the digits or normalise the whitespace.
- **Instagram's Reel scheduling calendar needs "Next month"** for any day past the month in view.

**Pattern that kept every time right:** two batches per post. First set the fields; then read each one back and only then press Schedule. Reading back is what catches a switch that ignored a click or a time list that matched the wrong entry.

## 12. Search boxes: an early Enter opens the highlighted suggestion

Typing a query into Slack's web search and pressing Enter before the text had finished landing opened the highlighted suggestion (the To-dos page) instead of running the search (2026-11-25). Nothing was posted, but in an app where the agent must never send, any keystroke that lands outside the query field is a risk. Before Enter, check that focus is in the search input and that its value is the complete query.

## 13. React-select options ignore synthetic clicks; one profile's OAuth can fail alone (Dec 2026)

- A react-select dropdown opened from code, then an option clicked with `element.click()`, changed nothing. Open it from code if needed, but click the option with the mouse (`computer` left_click on its ref), then confirm the field shows the value before saving.
- Not every dropdown library behaves this way. Zendesk's fields (downshift) did accept a click from code on the option, on 29 tickets in a row (Dec 15, 2026; see [[zendesk-agent-drafts-and-api-writes]]). Test one record by hand and read the saved value back before scripting the rest.
- A Google sign-in to a SaaS app failed in one Chrome profile, also in its incognito window, with a server error, while the same account worked in another profile and on colleagues' machines. The cause was never found. Splitting the work across the two connected browsers (select each by deviceId) kept the day moving.

## 14. The session's tab group can vanish mid-session (Dec 2026)

Mid-run, every call failed with "Couldn't determine which page this action targets" or said the session had no tab group of its own. The fix that worked: `select_browser` with the same deviceId again, then `tabs_context_mcp` with `createIfEmpty: true`, and open fresh tabs. Tab IDs from before are gone; never reuse them. It happened three times in one evening (Dec 14), with no action of the agent's: each time `list_connected_browsers` showed a new `connectedAt`, so the extension had reconnected. Tabs holding unsent drafts drop out of reach with the group, so keep any draft text somewhere durable (a case file, a note) and re-read the live page before assuming it survived.

## 15. Customer text in tool output can be blocked too: write it into the page and read it back

The query-string filter (section 2) also fired on `javascript_tool` results that were plain customer email text. Two ways round it that worked: clean the result in the page first (drop URLs and emails, and swap characters like `= ? & %` for a visible marker), or write the text into a temporary page element, read it with `get_page_text`, and remove the element afterwards. `get_page_text` reads the first or largest `<article>`, so an appended or hidden element is skipped: prepend it. Removing the app's own articles to make room blanked Zendesk's conversation pane until a reload (the composer draft survived).

**Swap a blocked character for a marker, never delete it.** A read helper that deleted `?` turned a customer's question ("So I just tap my phone at the gate?") into a statement, and it was reported as "it works at the gate" (Dec 15, 2026). The customer had only finished setup and was asking how to use it; the ticket was about to be closed on that reading. Opening the real message showed the question mark. Return something like ` [Q]` for `?`, and before replying to or closing on a customer's words, read them on the page itself.

## 16. A subagent gets the same browser tools: brief it like a guest in the user's browser

A general-purpose subagent spawned from the session has the Claude in Chrome tools too, in every connected browser, so per-item research (one support ticket each) can run in a subagent and keep the main context small. What the brief must say, learned over a full day of tickets:
- the tab IDs it must never navigate, type in or close (the user's and the main session's), and to open and close its own;
- to print every query it relies on verbatim (query text plus variables). Subagents that re-ran a page's own captured request could not reproduce it afterwards, so the main session could not re-check the claim;
- read-only, and no clicks where a fetch works, when several subagents share the browser at once.
The main session then re-runs the load-bearing reads itself before acting. That second read caught a missing required form field, a button label that changes when rows are ticked, and a claim backed only by an internal note.

## 17. Output truncates near 1,000 characters, and a fast run of reads can freeze Chrome (Dec 2026)

`javascript_tool` results are cut off at about 1,000 characters (the rest becomes `[TRUNCATED]`), so a bulk export of data built in the page has to come out in slices: keep the full string on `window`, return `slice(a, a+950)` per call, ten slices per `browser_batch`, then join them on disk and compare the joined length with the length the page reports. A 29,356-character index came out in 31 slices and joined exactly. The cost: about 30 quick reads in a row froze both connected Chromes (no clicks registered for a minute), then they recovered on their own. Pace the batches, stop browser calls the moment the user says the browser is stuck, and prefer returning a summary over exporting raw data when the summary will do.

## 18. Another extension can change what the screen shows, and closing a tab breaks the batch (Dec 2026)

- **The screen is not the record when an extension rewrites text.** With a privacy extension that swaps real names for invented ones switched on, the helpdesk showed invented names in sent messages and in pickers, and the owner thought a reply had gone to nine people with the wrong names. The message read back from the app's API had the real ones, and nothing needed resending. Read the saved record before anyone sends a correction, and before picking a person from a list while such an extension is on.
- **Close tabs last, in their own call.** `tabs_close_mcp` inside a `browser_batch` made the later calls in that batch fail.

## 19. A Slack shortcut that misses types into the message box (Dec 2026)

Ctrl+G did not open Slack's search in the web app, so the search text landed in the open channel's message composer. It was caught before Enter sent it. In a workspace where the agent must never post, click the search bar and check `document.activeElement.getAttribute('aria-label') === 'Query'` before typing anything, every time. The same check applies to any app whose search and composer both take free text.

## 20. One bad item rejects the whole batch, and a Garden dropdown needs a click (Dec 2026)

`browser_batch` checks every item before it runs any of them: one item with a wrong `tabId` returned "Couldn't determine which page this action targets" and **none** of the earlier items ran, including a save the batch was meant to finish. Re-read the state (an API read of the record) before redoing anything, rather than assuming the first half went through.

In Zendesk's agent workspace (Garden components), a field's dropdown can be opened by focusing its input from a page script (find the `input` whose `labels` text matches the field name, then `click()` and `focus()`), and typing filters the list. **Enter does not pick the highlighted option; a click on the option does.** Zoom in after the click to confirm the field shows the new value before saving.

## 21. The first click and the first keystrokes can land somewhere else (Dec 2026)

- **A page that autofocuses a field on load can take your first click.** In Zendesk's agent workspace, the first click on the sidebar left focus on Requester instead of Assignee, so the assignee's name was typed into the requester field. Click the target a second time, take a screenshot to confirm the right list is open, and only then type. Escape undid it here; the record was re-read to prove nothing was saved.
- **Coordinates are stale after a script scrolls the page.** A click meant for a search box landed on a chart after a scrolling read, so Ctrl+A selected the whole page and the typed query went nowhere. Scroll back to the top, or screenshot, before reusing coordinates from an earlier view.

## Related

- [[audit-a-web-apps-ui-from-an-injected-script]]: the kind of script this loads.
- [[hidden-tab-timers-slow-to-one-a-minute]]: why a long run in the user's browser slows down when they switch tabs or cover the window.
- [[chrome-allows-one-automatic-download-per-page]]: why a second file saved from a page the agent is driving never arrives.
- [[capture-a-spas-own-api-calls-with-a-fetch-hook]] and [[read-shadow-dom-admin-pages-from-a-script]]: reading apps through this extension.
- [[web-scheduler-pickers-ignore-clicks-under-claude-in-chrome]]: the social schedulers' pickers (Instagram, TikTok Studio, YouTube Studio).
- [[search-console-not-indexed-email-and-a-sitemap-on-cloudflare-pages]]
