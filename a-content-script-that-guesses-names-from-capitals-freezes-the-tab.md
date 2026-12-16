---
stack: [chrome-extension, javascript, dom, content-script]
kind: gotcha
last_verified: 2026-12-16
---

# A content script that guesses names from capitals freezes the tab, and the obvious fixes still leak

**One-liner:** an extension that swaps names, emails and phones for fakes on any page fails in two ways: it hangs (a "numbered fallback" for an exhausted name pool runs out too) and it leaks quietly (it writes to the page only when the saved map grew, so every repeat and every reload shows the real data). The leaks matter more, because the page looks fine. (PII Guard, 2026-12-16, Chrome 159, Windows 11.)

**Corrected the same day.** The first version of this lesson recommended the numbered fallback that hangs, blamed a React/observer loop that the code could not produce, and said the off switch works. If you built from it, recheck sections 3, 5, 6 and 7. Everything below was run in Chrome or Node against the real code.

## 1. Capital letters do not mark a name

"Settings" became "Vera", "Privacy Policy" became "Carol Fletcher", and one Wikipedia article added 270 "names". Match against name lists plus names the user adds.

A short list then misses people: 109 common US first names let Priya Patel, Fatima Hassan and Wei Chen through. Use a large, international list. Two rules help:

- A listed first name followed by an unlisted capitalized word takes that word as the surname. Otherwise "Jonathan Smithers" becomes "Liam Smithers" and the surname leaks.
- A listed name that is also an everyday word (Mark, Grace, White, Young) counts only next to another name word. Otherwise "Mark as read" becomes "Alexander as read".

Some names will still get through. Say so in the popup.

## 2. A run of capitalized words is not one name

The regex takes "Customer James Smith" as one match. Skipping the match because "Customer" is an ignored word leaves the real name on the page; replacing it whole eats the word. Walk the words inside the match and replace only the name words.

## 3. The freeze: a numbered fallback is a second pool that also runs out

```js
do { candidate = pool[n % pool.length] + ' ' + (n % 100); n = (n + 7) % 1000003; } while (used.has(candidate));
```

It looks bounded and is not. With 26 names it can make 1,300 numbered values, so the 1,327th name loops forever. Real pages got there on the second of seven public pages tried. A bigger pool only moves the limit: with 110 names it hung at the 1,215th full name. Use a suffix that only ever grows (`fakeFor` below). Test with the fallback exhausted, not just the pool.

## 4. The fake names must not be on the detection list

One list used for both breaks twice. Faking a person as "James Hale" marks "James" as a fake, so a real James is then skipped: after 40 full names, 66 of the 109 listed first names were left visible. And after a reload, 171 of 399 fakes were detected as real names and faked again. Keep the two lists disjoint, and drop any fake word the user adds as a real name. Then names need no "is this already a fake?" guard at all.

## 5. Write when the text differs, not when the map grew

`if (count > 0) node.nodeValue = text`, where `count` is the number of NEW map entries, hides each value once ever. The second mention on the page, and everything after a reload, has `count === 0` and stays real. Compare the new text with the old text instead.

## 6. What the observer does and does not see

- With `childList` only, setting `nodeValue` does not fire it: 50 writes, 0 callbacks. The script cannot loop on its own writes that way, and a framework does not re-render because the DOM text changed.
- `childList` only also misses text the site updates in place, so new names appear unhidden. Add `characterData: true`. Your own write then comes back once; stop it by comparing the node's text with what you last wrote to it. Do not mark nodes as "processed" forever: the same node gets new text.
- A text node can be gone by the time a delayed batch runs. `createTreeWalker(node.parentNode)` then throws and the rest of the batch is lost. Check `isConnected`, and handle a text node directly instead of walking its whole parent.

## 7. The off switch: a WeakMap cannot be listed

`for (const node of originals.keys())` throws, because a WeakMap has no `keys()`. Nothing is restored. Walk the page and look each text node up. Restore only nodes that still hold your text, or you overwrite newer text from the site.

## 8. Never rewrite text someone is editing

Checking only the parent's tag for TEXTAREA and INPUT misses `contenteditable` editors. "Hi James Smith" in a reply box became "Hi Kenneth Jones", which could then be sent to the customer. Skip `isContentEditable`, and tell the user that text in editors stays real.

## 9. The saved map outlives every code fix

`chrome.storage.local` survives an extension reload. While the loop in section 3 exists, a full map freezes every page with a new name, so a code change looks like it did nothing. After changing how names are detected, clear the map once. It also holds every original in plain text: say so, and keep the clear button.

## 10. Lag

The cost was rebuilding the used-fakes set from the whole map for every text node: 2,000 nodes took 2.0 s with 5,000 entries and 9.2 s with 20,000. Keep one set and add to it. 10,000 nodes then took 10 ms with 22,000 entries. Skipping text with no capitals or digits helps little (0 to 46% of nodes on seven pages).

## A core that passes every check below

The lists are samples; replace them with real ones. Loading, saving and the popup are left out. On load, fill `usedFakes` from the saved map before calling `start()`.

```js
// Detection lists and fake pools share no word, so a fake is never detected as a name.
const FIRST = new Set(['James','John','Mark','Jonathan','Grace','Mary']);
const LAST = new Set(['Smith','White','Young','Jones']);
const ORDINARY = new Set(['Mark','Grace','White','Young']);   // also everyday words
const FAKE_FIRST = ['Zorin','Velka','Tamsin','Orrel','Brisa','Caddo'];
const FAKE_LAST = ['Quillon','Marrowby','Fennick','Oldacre','Tressick','Wexcombe'];

let map = {};                       // original -> { type, fake }, saved
const usedFakes = new Set();        // seeded from the map on load
let done = new WeakMap();           // text node -> { original, written }

function hash(s) { let h = 5381; for (const c of s) h = ((h << 5) + h + c.charCodeAt(0)) >>> 0; return h; }

function fakeFor(original, type, make) {
  if (map[original]) return map[original].fake;
  let n = 1, fake = make(hash(original), n);
  while (usedFakes.has(fake)) fake = make(hash(original), ++n);   // n only grows, so this ends
  usedFakes.add(fake);
  map[original] = { type, fake };
  return fake;
}
const fakeName = (h, n) => `${FAKE_FIRST[h % FAKE_FIRST.length]} ${FAKE_LAST[(h >>> 8) % FAKE_LAST.length]}${n > 1 ? ' ' + n : ''}`;
const fakeEmail = (h, n) => `person${(h % 9000) + n}@example.com`;
const fakePhone = (h, n) => `(${200 + ((h + n) % 800)}) 555-01${String((h >>> 10) % 100).padStart(2, '0')}`;

const EMAIL = /[\w.%+-]+@[\w.-]+\.[A-Za-z]{2,}/g;
const PHONE = /(?<!\d)(?:\+\d{1,3}[\s.-]?)?(?:\(\d{3}\)|\d{3})[\s.-]?\d{3}[\s.-]?\d{4}(?!\d)/g;
const WORD = String.raw`\p{Lu}(?:\p{L}|['’-](?=\p{Lu}))+`;          // O'Brien, Muñoz, Mary-Jane
const CAPS = new RegExp(String.raw`(?<!\p{L})${WORD}(?:\s+${WORD})*`, 'gu');

function hideNames(run) {
  const parts = run.split(/(\s+)/);                    // words at even indexes, spaces kept
  for (let i = 0; i < parts.length; i += 2) {
    if (!FIRST.has(parts[i]) && !LAST.has(parts[i])) continue;
    let end = i;
    while (end + 2 < parts.length && (LAST.has(parts[end + 2]) || FIRST.has(parts[end + 2]))) end += 2;
    if (end === i && FIRST.has(parts[i]) && end + 2 < parts.length) end += 2;   // "James Okafor": take the unlisted surname
    if (end === i && ORDINARY.has(parts[i])) continue;                          // "Mark as read"
    const name = parts.slice(i, end + 1).join('');
    parts.splice(i, end - i + 1, fakeFor(name, 'name', fakeName));
  }
  return parts.join('');
}
function hide(text) {
  return text
    .replace(EMAIL, (m) => (usedFakes.has(m) ? m : fakeFor(m, 'email', fakeEmail)))
    .replace(PHONE, (m) => (usedFakes.has(m) ? m : fakeFor(m, 'phone', fakePhone)))
    .replace(CAPS, hideNames);
}

function hideNode(node) {
  const el = node.parentElement, value = node.nodeValue;
  if (!el || el.isContentEditable || el.closest('script,style,noscript,textarea,select,title')) return;
  if (done.get(node)?.written === value) return;       // our own write coming back: stop here
  const written = hide(value);
  if (written === value) return;
  done.set(node, { original: value, written });
  node.nodeValue = written;                            // because the text differs, not because the map grew
}
function scan(root) {
  if (root.nodeType === Node.TEXT_NODE) return hideNode(root);
  if (root.nodeType !== Node.ELEMENT_NODE) return;
  const walker = document.createTreeWalker(root, NodeFilter.SHOW_TEXT);
  for (let n; (n = walker.nextNode()); ) hideNode(n);
}
function restoreAll() {                                // a WeakMap has no keys(): walk the page, look each node up
  const walker = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
  for (let n; (n = walker.nextNode()); ) {
    const rec = done.get(n);
    if (rec && n.nodeValue === rec.written) n.nodeValue = rec.original;
  }
  done = new WeakMap();
}

const observer = new MutationObserver((records) => {
  const roots = new Set();
  for (const r of records) {
    if (r.type === 'characterData') roots.add(r.target);
    else for (const n of r.addedNodes) roots.add(n);
  }
  for (const n of roots) if (n.isConnected) scan(n);
});
function start() { scan(document.body); observer.observe(document.body, { childList: true, characterData: true, subtree: true }); }
function stop() { observer.disconnect(); restoreAll(); }
```

## Checks before calling it fixed

Run them in a real page. A stub for `chrome.storage` and headless Chrome with a throwaway `--user-data-dir` is enough.

1. The same name and email twice on one page: both hidden.
2. Reload with the map kept: still hidden.
3. 20,000 different names: finishes, and every fake is unique.
4. Running it on its own output changes nothing, including after a reload.
5. Off restores the page and throws nothing.
6. The site changes a text node in place: the new text is hidden, with about two callbacks per change.
7. A node added and removed at once: no error, and later nodes are still handled.
8. Text in a `contenteditable` and a `textarea` is untouched.
9. "Settings", "Privacy Policy", "Mark as read" and "White Paper" are unchanged; "Contact James Smith" keeps "Contact".

## The agent's browser is not the user's browser

A separate automation browser lands on the sign-in page of a site the user is signed in to. Ask them to sign in there, or to paste what you need. Do not guess selectors.

## Related

- [[claude-in-chrome-traps]]: driving the user's own Chrome instead of a separate instance.
- [[zendesk-agent-drafts-and-api-writes]]: the Zendesk pages this extension was built for.
- [[mv3-service-worker-fetch-bridge]]: the other Manifest V3 lesson.
