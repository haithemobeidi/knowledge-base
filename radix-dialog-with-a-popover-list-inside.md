---
stack: [react, radix-ui, cmdk, css, web]
kind: gotcha
last_verified: 2026-12-15
---

# A searchable list inside a Radix dialog: the wheel is cancelled, the layers compete, and the exit needs keyframes

**One-liner:** A popover portaled out of a Radix `Dialog` (a combobox list) cannot be wheel-scrolled, because the dialog's scroll lock treats it as "outside"; stop the wheel event on the popover's content. The same pairing has three smaller traps: the popover's z-index competes with the dialog's instead of nesting, a closing dialog only stays mounted for a CSS *animation*, and cmdk opens on its first item unless told the chosen one.

*Playmoir desktop, 2026-12-14, the redesign's Add game dialog: a platform picker (Radix `Popover` + cmdk) inside a Radix `Dialog`. Versions read: `@radix-ui/react-dialog` 1.1, `react-remove-scroll` 2.7, cmdk 1.1.*

## 1. The wheel does nothing over the list

**Symptom.** The list opens above the dialog, typing filters it, the arrow keys move through it, and the mouse wheel does nothing. Because the keys work, it ships unnoticed. A tester caught it by sending trusted wheel events and reading `scrollTop` (stayed 0; the list had `scrollHeight` 1852 in a 244 px box) and by a capture listener showing `defaultPrevented: true` on every wheel.

**Mechanism.** Radix's `Dialog` wraps its **Overlay** in `RemoveScroll` and hands it the content as a *shard*. `react-remove-scroll` lets a wheel event through only when its target is inside the lock's own React tree or inside a shard **by DOM containment**. A popover portaled to `<body>` is a React child of the dialog's *content*, which is a sibling of the overlay, and is not inside the content's DOM. So it is "outside", and the lock's document-level listener calls `preventDefault()`.

**Fix.** End the event before it reaches the document:

```tsx
<Popover.Content
  onWheel={(e) => e.stopPropagation()}
  onTouchMove={(e) => e.stopPropagation()}
>
```

React's `stopPropagation` stops the native event at React's listener (the portal's container), so the lock on `document` never sees it. Give the scrolling list `overscroll-behavior: contain`, or the wheel chains to the page behind the dialog once the list hits its end. Measured after the fix: the list scrolls to its end and the page behind does not move.

Nesting the content inside the overlay (Radix's "scrollable overlay" pattern) also works, but then the overlay's fade is an ancestor's opacity over the glass panel (see `webview2-react-render-traps.md`, Trap 11).

## 2. The popover's z-index competes with the dialog's

A portaled popover is a sibling of the dialog in `<body>`, not a child, so its z-index is compared with the dialog's directly. Raise the dialog's layer and the popover silently ends up underneath it, unclickable (this happened once in the same app and went sixteen days unnoticed). Keep the two numbers next to each other in one stylesheet. Radix copies the content's computed `z-index` onto its positioning wrapper, so set it on the content's own class.

## 3. A closing dialog stays mounted only for an animation

Radix's `Presence` delays the unmount only while a CSS **animation** (keyframes) runs on the closing element; a `transition` on `[data-state='closed']` is not waited for and the dialog vanishes at once. So both directions are keyframes: the entrance with `fill-mode: backwards` (never `both`, which would outrank the closed state's rule), the exit with `forwards` (or it flashes back for a frame before the unmount). With motion turned off through near-zero durations, `animationend` still fires and the unmount still happens.

## 4. cmdk opens on the first item, not the chosen one

cmdk highlights the first item only when the root has no value. Pass `defaultValue={chosen}` to `<Command>` and the list opens with the chosen item lit (the keyboard starts there). It does not scroll to it: do that in the popover's `onOpenAutoFocus`, on the list's own `scrollTop` (never `scrollIntoView`, which scrolls every scrollable ancestor):

```tsx
onOpenAutoFocus={() => {
  const list = listRef.current;
  const on = list?.querySelector<HTMLElement>('.is-on');
  if (list && on) list.scrollTop += on.getBoundingClientRect().top - list.getBoundingClientRect().top - (list.clientHeight - on.offsetHeight) / 2;
}}
```

cmdk 1.x keeps the case of item values (older versions lowercased them); still use the loop's own variable in `onSelect`, not the string cmdk hands back.

## Also from this dialog

- **Esc order is free.** Radix only lets the topmost layer answer Escape, so the list closes first and the dialog second. Call `e.stopPropagation()` in each layer's `onEscapeKeyDown`, or the same key also reaches a screen's own window-level Escape handler (the page behind went "Back" as its dialog closed).
- **A focus ring drawn twice.** An app-wide `html[data-ui] :focus-visible { outline: … }` outranks a component's plain `outline: none` (one more attribute in the selector), so a field with its own ring draws both. The opt-out needs the same scope: `html[data-ui] .field:focus-visible { outline: none }`. Found in a tester's screenshot, not by any step that measured it: ask the tester for screenshots and look at them.
- **A dialog that grows is a dialog that shifts.** Centred with `translate: -50% -50%`, any content that appears later (a row of pills for one choice) moves the whole sheet. Keep the late content in the layout from the start, `visibility: hidden` and `inert` until it applies.
