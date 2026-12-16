---
stack: [chrome-extension, javascript, dom, content-script]
kind: gotcha
last_verified: 2026-12-16
---

# A content script that guesses names from capitals freezes the tab, and the obvious fixes still leak

**One-liner:** an extension that swaps names, emails and phones for fakes on any page fails in two ways: it hangs (a "numbered fallback" for an exhausted name pool runs out too) and it leaks quietly (it writes to the page only when the saved map grew, so every repeat and every reload shows the real data). The leaks matter more, because the page looks fine. (PII Guard, 2026-12-16, Chrome 159, Windows 11.)

**Corrected twice the same day.** The first version recommended the numbered fallback that hangs, blamed a React/observer loop that the code could not produce, and said the off switch works. The second gave an everyday-word rule so broad that "Thanks, John" stayed visible. If you built from either, recheck sections 1, 3, 5, 6 and 7. Everything below was run in Chrome or Node against the real code.

## 1. Capital letters do not mark a name, and a list needs measuring

"Settings" became "Vera", "Privacy Policy" became "Carol Fletcher", and one Wikipedia article added 270 "names". Match against name lists plus names the user adds.

**Measure the list; do not judge it by how long it looks.** A hand-written "large, international" list of 166 first names and 155 surnames was missing Mary, Jennifer, Sarah and Karen. The [1990 US Census name files](https://www2.census.gov/topics/genealogy/1990surnames/) give the share of people per name, so coverage is one sum:

| List | Women | Men | Surnames |
|---|---|---|---|
| Hand-written | 6% | 54% | 18% |
| Census top 1,000 + 1,000 + 5,000, plus the hand-written one | 92% | 99% | 80% |

Those shares are for the US. Add names from the places your users' customers come from.

**Name lists contain everyday words, and a big list has hundreds.** "He" is also a surname, so "He called about the bill" became "Tamsin Oldacre called about the bill". Find them by script: a listed name whose lowercase form is a lowercase entry in a spelling dictionary (LibreOffice `en_US.dic`) is an everyday word. That flagged 851 names. Then three rules:

- **Take the common first names back out.** The dictionary also has "john", "maria", "peter", "frank" and "mike", so the plain filter left about 15% of men and 8% of women visible whenever the name stood alone. The 300 most common female and male first names always count, except a short hand-written set of true words (Mark, Grace, Rose, Will, Bill, May).
- **A true word counts beside another name, or where a name goes:** after a greeting, sign-off, "From:" or "Mr.", and before "wrote", "called" or "'s". Read the text around the word and allow punctuation between. Checking only the capitalized run misses "Thanks, Mark", "From: Mark" and "hi Mark".
- **Some never count alone:** he, sun, so, an, in, do. Otherwise "He called" matches the rule above.

A listed first name followed by an unlisted capitalized word takes that word as the surname. Otherwise "Jonathan Smithers" becomes "Liam Smithers" and the surname leaks. The cost is that "Grace Period", "Austin Building" and "Mark As Spam" get replaced too. For a privacy tool that is the right way to be wrong.

Still visible: all-lowercase names, rare names, and "ask Mark about it". Say so in the popup.

**Names the user adds** arrive as full names. Split them into words, let them override the everyday-word rule, and turn the page off and on again after a change: a plain rescan skips any text that already holds a fake.

## 2. A run of capitalized words is not one name

The regex takes "Customer James Smith" as one match. Skipping the match because "Customer" is an ignored word leaves the real name on the page; replacing it whole eats the word. Walk the words inside the match and replace only the name words.

## 3. The freeze: a numbered fallback is a second pool that also runs out

```js
do { candidate = pool[n % pool.length] + ' ' + (n % 100); n = (n + 7) % 1000003; } while (used.has(candidate));
```

It looks bounded and is not. With 26 names it can make 1,300 numbered values, so the 1,327th name loops forever. Real pages got there on the second of seven public pages tried. A bigger pool only moves the limit: with 110 names it hung at the 1,215th full name. Use a suffix that only ever grows (`fakeFor` below). Test with the fallback exhausted, not just the pool.

## 4. The fake names must not be on the detection list

One list used for both breaks twice. Faking a person as "James Hale" marks "James" as a fake, so a real James is then skipped: after 40 full names, 66 of the 109 listed first names were left visible. And after a reload, 171 of 399 fakes were detected as real names and faked again. Keep the two lists disjoint, and drop any fake word the user adds as a real name. Then names need no "is this already a fake?" guard at all.

If a script generates the lists, have it fail when a fake word is on one.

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

**Tabs share the map but not their memory.** Two tabs that learn names at the same time can give two people the same fake: 43 of 400 in a test with 576 possible fakes. Replacing the map with the other tab's copy also loses entries, and 63 of 400 fakes changed on reload. When another tab saves, merge its entries and add its fakes to the used set; an empty map means "clear". A middle initial gives 26 times as many fakes, and the same test then had no clash. It is less likely, not impossible.

## 10. Frames and form fields

A content script runs only in the top page by default. `"all_frames": true` adds embedded pages. Frames written inline (`srcdoc`), which is how many sites show an email body, also need `"match_origin_as_fallback": true`. Form fields hold their text in `value`, which this never touches, so a name in a ticket's subject or requester box still shows in a screenshot.

## 11. Lag

The cost was rebuilding the used-fakes set from the whole map for every text node: 2,000 nodes took 2.0 s with 5,000 entries and 9.2 s with 20,000. Keep one set and add to it. 10,000 nodes then took 10 ms with 22,000 entries. Skipping text with no capitals or digits helps little (0 to 46% of nodes on seven pages). Save the map only when it grew: with `all_frames`, every frame runs its own timer.

## A core that passes every check below

The lists are samples; replace them with real ones (section 1). Loading, saving and the popup are left out. On load, fill `usedFakes` from the saved map before calling `start()`.

```js
// Samples, lowercase. Section 1 says where the real lists come from.
const FIRST = new Set(['james', 'john', 'mark', 'jonathan', 'grace', 'mary']);
const LAST = new Set(['smith', 'white', 'young', 'jones', 'he']);
const EVERYDAY = new Set(['mark', 'grace', 'white', 'young', 'he']);   // listed names that are also words
const NEVER = new Set(['he', 'sun', 'mon', 'sat', 'so', 'an', 'in', 'do', 'see', 'my', 'no', 'to', 'all', 'new']);
let custom = new Set();             // every word of every name the user added, lowercase
// Fake words are on no list above, so a fake is never detected as a name.
const FAKE_FIRST = ['Zorin','Velka','Tamsin','Orrel','Brisa','Caddo'];
const FAKE_LAST = ['Quillon','Marrowby','Fennick','Oldacre','Tressick','Wexcombe'];

let map = {};                       // original -> { type, fake }, saved
const usedFakes = new Set();        // seeded from the map on load, and from other tabs' entries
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
const fakeName = (h, n) => `${FAKE_FIRST[h % FAKE_FIRST.length]} ${String.fromCharCode(65 + ((h >>> 5) % 26))}. ${FAKE_LAST[(h >>> 12) % FAKE_LAST.length]}${n > 1 ? ' ' + n : ''}`;
const fakeEmail = (h, n) => `person${(h % 9000) + n}@example.com`;
const fakePhone = (h, n) => `(${200 + ((h + n) % 800)}) 555-01${String((h >>> 10) % 100).padStart(2, '0')}`;

const EMAIL = /[\w.%+-]+@[\w.-]+\.[A-Za-z]{2,}/g;
const PHONE = /(?<![\d+])\+\d[\d\s().-]{6,16}\d(?!\d)|(?<!\d)(?:\(\d{3}\)|\d{3})[\s.-]?\d{3}[\s.-]?\d{4}(?!\d)/g;
const WORD = String.raw`\p{Lu}(?:\p{L}|['’-](?=\p{Lu}))+`;          // O'Brien, Muñoz, Mary-Jane
const CAPS = new RegExp(String.raw`(?<!\p{L})${WORD}(?:\s+${WORD})*`, 'gu');

const TITLE = /(?:^|[^\p{L}])(?:mr|mrs|ms|dr)[\s.]*$/iu;
const BEFORE = /(?:^|[^\p{L}])(?:hi|hello|hey|dear|morning|afternoon|evening|thanks|thank you|regards|cheers|sincerely|best|from)[\s,.:!-]*$/iu;
const AFTER = /^\s+(?:wrote|said|says|called|asked|replied|mentioned|emailed)\b/i;
const OWNS = /^['’]s\b/;
// An everyday word standing alone is a name only in a place where names go.
function standsAsName(word, before, after) {
  if (NEVER.has(word)) return false;
  if (TITLE.test(before) || AFTER.test(after)) return true;
  return FIRST.has(word) && (BEFORE.test(before) || OWNS.test(after));
}
function hideNames(run, at, whole) {                   // replace() passes the match, its position and the full text
  const parts = run.split(/(\s+)/);                    // words at even indexes, spaces kept
  const word = (i) => parts[i].toLowerCase(), listed = (i) => FIRST.has(word(i)) || LAST.has(word(i)) || custom.has(word(i));
  let shift = 0;                                       // how much shorter or longer the fakes have made this run
  for (let i = 0; i < parts.length; i += 2) {
    if (!listed(i)) continue;
    let end = i;
    while (end + 2 < parts.length && listed(end + 2)) end += 2;
    if (end === i && end + 2 < parts.length && (FIRST.has(word(i)) || custom.has(word(i)))) end += 2;   // "James Okafor": take the unlisted surname
    if (end === i && EVERYDAY.has(word(i)) && !custom.has(word(i))) {
      const start = at + parts.slice(0, i).join('').length - shift, stop = start + parts[i].length;
      if (!standsAsName(word(i), whole.slice(Math.max(0, start - 20), start), whole.slice(stop, stop + 20))) continue;
    }
    const name = parts.slice(i, end + 1).join(''), fake = fakeFor(name, 'name', fakeName);
    shift += fake.length - name.length;
    parts.splice(i, end - i + 1, fake);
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
function setCustom(names) {                            // "Grace Obi" must hide "Grace" and "Obi"
  custom = new Set(names.flatMap((n) => n.toLowerCase().split(/\s+/)).filter(Boolean));
  stop(); start();                                     // a plain rescan skips text that already holds a fake
}
```

## Checks before calling it fixed

Run them in a real page with the real extension. A stand-in for the page in Node passed all of the first nine while names were still leaking, because its samples were the ones the code was written for. `puppeteer-core` with `enableExtensions: [folder]`, `pipe: true` and a throwaway `userDataDir` loads it in the installed Chrome, popup and storage included.

1. The same name and email twice on one page: both hidden.
2. Reload with the map kept: still hidden.
3. 20,000 different names: finishes, and every fake is unique.
4. Running it on its own output changes nothing, including after a reload.
5. Off restores the page and throws nothing.
6. The site changes a text node in place: the new text is hidden, with about two callbacks per change.
7. A node added and removed at once: no error, and later nodes are still handled.
8. Text in a `contenteditable` and a `textarea` is untouched.
9. "Settings", "Privacy Policy", "Mark as read" and "White Paper" are unchanged; "Contact James Smith" keeps "Contact".
10. "Thanks, John", "From: Mark", "hi Mark", "John wrote:", "Mr. Young" and "JAMES SMITH" are hidden; "He called" and "Sun 14 Dec" are not.
11. A full name added by the user is hidden on the open page, including in text that already holds a fake.
12. Two tabs open on different names at once: no shared fakes, and no fake changes after a reload.
13. A name inside a normal frame and an inline `srcdoc` frame: both hidden.

## The agent's browser is not the user's browser

A separate automation browser lands on the sign-in page of a site the user is signed in to. Ask them to sign in there, or to paste what you need. Do not guess selectors.

## Related

- [[claude-in-chrome-traps]]: driving the user's own Chrome instead of a separate instance.
- [[zendesk-agent-drafts-and-api-writes]]: the Zendesk pages this extension was built for.
- [[mv3-service-worker-fetch-bridge]]: the other Manifest V3 lesson.
