---
stack: [tauri, electron, webview2, javascript, dom, debugging]
kind: gotcha
last_verified: 2026-12-17
---

# A window that opens blank with no error is often a script that never stops, not a page that isn't served

**One-liner:** an app whose window is a web page (Tauri, Electron, WebView2, or a plain site) opens blank, with no error and no tabs, because a script loops for ever while the page is still loading. Nothing is painted until that script ends. The usual cause is a click handler that is *called* while the page is drawn instead of *registered* for a click, where the called function draws the page again. It looks exactly like a page that isn't being served, so people chase the build, the config and the dev server.

*A small Tauri desktop app, 2026-12-17. Each row of the table below was run in Chrome 159 with made-up pages.*

## Symptom

- The window opens with its background colour and nothing else. No console error. The app itself says it is running.
- **A test banner does not show either.** If it is added on `DOMContentLoaded` or at the end of the page, its code never gets its turn. "My banner didn't show, so the HTML isn't served" is the wrong conclusion.
- Developer tools may not open or answer: the page's thread is busy.

## Tell the two apart in a minute

1. **Look at the processor.** A page that isn't served costs nothing. A looping one keeps its own process (`msedgewebview2` with `--type=renderer`, or the browser's renderer) at about 100% of one core, with memory climbing. Measured here: 102% of a core and 1 GB for an empty window.
2. **Take the scripts out.** Comment out the page's own `<script>` tags, or open the page with an empty script. If the headings and tabs appear, the page is served and the fault is in the script.
3. **If you can't run it, read it:** follow every function that runs at load, from the top of the script, and write down who calls whom. A loop is a name that comes back: `draw -> openItem -> draw`.

## Cause: called, not registered

```js
function draw() {
  menu.innerHTML = items.map(toButton).join('');
  // WRONG: runs openItem for every button, now
  menu.querySelectorAll('[data-item]').forEach((el) => openItem(el.dataset.item));
}
async function openItem(id) {
  draw();                      // and that starts it all again
  show(await load(id));
}
draw();
```

The line reads like wiring up buttons, which is why it survives a review. The same mistake in other clothes: `el.onclick = openItem(id)`, `addEventListener('click', openItem(id))`, and in React `onClick={openItem(id)}`.

## Why there is no error

Endless calls normally end in "Maximum call stack size exceeded". Whether you see it depends on one word:

| The called function | Buttons | Result |
|---|---|---|
| plain | 2 | Error in the console, the page still opens |
| `async` | 1 | Error in the console, the page still opens |
| `async` | 2 or more | **Blank for ever, no error** |

In an `async` function the overflow does not stop the caller: it turns into a rejected promise, and `forEach` goes on to the next button, which starts the same descent again. Every level does that, so the work doubles with each level and never ends in practice. So "no error in the console" does not rule out endless recursion.

## Fix

Register the function, so it waits for the click:

```js
menu.querySelectorAll('[data-item]').forEach((el) =>
  el.addEventListener('click', () => openItem(el.dataset.item)));
```

One line; nothing else has to change. Then check three things: the page opens, nothing has run before the first click, and a click still works the second time (drawing again must wire up the new buttons).

To find it in unfamiliar code, search for handlers inside loops and after `innerHTML`: `forEach((x) => name(`, `onclick = name(`, `addEventListener('click', name(`. A call with its brackets where a function is expected is the suspect.

## Don't chase first

The dev server, `frontendDist` or the build output, the content security policy, missing permissions or features, graphics drivers. They can blank a window too, but a page that failed to load has nothing to compute, so the processor is idle. Check the processor first.

## Related

- [negative-control-before-trusting-a-probe.md](./negative-control-before-trusting-a-probe.md): the banner that could never have shown is a probe without a control.
- [webview2-react-render-traps.md](./webview2-react-render-traps.md): blanks that last a moment and come from drawing, not from a loop.
