---
stack: [chrome-extension, javascript, dom, content-script]
kind: gotcha
last_verified: 2026-12-16
---

# A content script that guesses names from capitals freezes the tab, re-maps its own fakes, and outlives every reload

**One-liner:** building a PII-obfuscation Chrome extension produced four traps that only show up on real pages: capital-guessing turns "Settings" into a person, a greedy multi-word regex swallows the word before a name, an unbounded search for an unused fake name hangs the tab once the pool is full, and the fake values re-match their own regexes so the MutationObserver and React chase each other until the page crashes — plus the mapping outlives extension reloads, so stale junk never leaves. (PII Guard, 2026-12-16, Windows 11, Zendesk agent pages.)

## 1. Capital-guessing is the root bug, not the loop

The first version treated any capitalized word as a person's name. On a real page "Settings" became "Vera" and "Privacy Policy" became "Carol Fletcher"; one Wikipedia article added 270 "names". Every downstream symptom (pool exhaustion, lag, junk mapping) descends from this. Emails and phone numbers are regex-reliable; names are not. Match names against a real list (built-in common names plus user-added custom names stored in `chrome.storage`) and never by capitalization alone. Some real names will still slip through, so the tool needs a human look before sharing — say so in the popup.

## 2. A greedy multi-word regex swallows the word before the name

`/\b[A-Z][a-z]+(?:\s+[A-Z][a-z]+){0,2}\b/g` matched "Contact James Smith" as one token, and because "Contact" is not a name the whole match was skipped — real names went unmapped while the code looked correct. Fix: inside each match, walk the words and replace only the contiguous runs of name words, leaving non-name words in place.

## 3. Unbounded pool search hangs the tab

`while (used.has(candidate)) idx = (idx + 1) % pool.length` terminates only if some pool entry is free. With 26 fake first names and a busy ticket page, the pool fills and the loop never exits: the tab freezes so hard the console won't open. Bound the probe to one pass over the pool, then fall back to a deterministic numbered value (`Erin 2`). Stress-test with both pools pre-exhausted; a loop like this is invisible in unit tests with one name.

## 4. Fakes re-match their own regexes: idempotency or crash

"Liam Merritt" and "(555) 0168-2043" match the same name/phone regexes as the originals. Without a guard, every observer pass re-obfuscates them, React re-renders the changed text, the observer fires again, and the page spins until it crashes. Guards that worked: a module-level `usedFakes` set consulted before replacing (fake values are added when recorded), a `WeakSet` of processed text nodes, and seeding that set from the saved mapping on load. Re-running the obfuscator on its own output must be a no-op — assert that in a test.

## 5. The mapping outlives every reload, including the extension's

`chrome.storage.local` survives extension reloads and code fixes. A map filled by the capital-guess era (1,300+ junk entries) keeps freezing new pages even after the script is fixed, because the trigger data is the saved list. "Clear mapping" in the popup is the escape hatch; without it, reloading the extension changes nothing. Related: the off-switch restores originals only for nodes the script saw, and the mapping stores every original unencrypted in the browser — inherent to consistent fakes, but say it in the UI.

## 6. Lag fixes that held on heavy SPA pages

- Pre-filter text nodes: skip any node without `[A-Z0-9@+(]` — most page chrome dies there.
- Keep the used-fakes set at module level and update it incrementally; rebuilding it from the whole map per text node is O(map) per node.
- Debounce the MutationObserver (batch added nodes, flush ~250 ms); React churn otherwise walks the tree per mutation.
- Observe `childList` only; text-node writes don't need `characterData`.

## 7. The agent's browser is not the user's browser

The MCP browser tool ran a separate instance: navigating to the user's Zendesk ticket landed on the sign-in page, so the live DOM could never be inspected from there. When a page needs the user's session, either have them log into the agent's browser window or ask for a console dump — don't guess the selectors.

## Related

- [[claude-in-chrome-traps]]: driving the user's own Chrome instead of a separate instance.
- [[zendesk-agent-drafts-and-api-writes]]: the Zendesk pages this extension was built for.