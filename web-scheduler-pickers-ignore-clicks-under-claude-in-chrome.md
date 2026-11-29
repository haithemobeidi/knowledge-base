---
stack: [claude-in-chrome, browser-automation, javascript, instagram, tiktok, youtube, social]
kind: gotcha
last_verified: 2026-11-13
---

# Social-studio schedulers ignore plain clicks: scroll the picker, click by role, read the date back before you press Schedule

**One-liner:** the web schedulers of Instagram, TikTok Studio and YouTube Studio each break a different assumption of a click-by-coordinate agent. TikTok's time list only accepts an option scrolled into view inside its own container; Instagram's calendar can shift under a coordinate click and set the wrong day; YouTube's time box needs a click by ref, select-all, then typing. The defence is the same everywhere: pick by element (role or text), then **read the value back from the page** before the irreversible button. Platform behaviour below is as observed in November 2026, and these UIs change often.

*Playmoir social track, 2026-11-03 to 2026-11-13: loading and scheduling videos and image posts through Claude in Chrome. The Instagram wrong-date case was caught by reading the date button back before Schedule. The minimized-window behaviour was seen on one Windows machine.*

## What happened

Scheduling nine videos, then a batch of posts, through the user's own Chrome. Clicks that looked right did nothing, or did something else. The worst: a coordinate click on "17" in Instagram's calendar set **Tue Nov 24**, because the calendar had shifted under the click. Nothing looked wrong on screen until the date button's text was read back.

## The mechanism, per surface

**Instagram (web, create dialog)**
- A Reel's Accessibility section holds only auto-generated captions, and "Share to" is empty: no alt text and no Threads switch. An image post has an alt-text input and a Threads switch. Plan alt text and cross-posting per post type.
- Scheduling is the "Schedule content" switch, then a date and a time. Click the switch's **input**; its label does not toggle it.
- The date is a calendar. Pick the day by its `[role="gridcell"]` text with `.click()`, then read the date button's text back.
- The time is three `role="spinbutton"` inputs (Hours, Minutes, AM PM). Their real values live in `aria-valuenow` / `aria-valuetext`; `.value` reads empty.
- **Escape anywhere in the create dialog asks to discard the post.** Do not use it to close a popup.

**TikTok Studio**
- "Replace" swaps the video file but resets the caption to the file name and the schedule to "Now". Re-enter both after a replace.
- The time picker (`.tiktok-timepicker-option-item`) only accepts a value that is **scrolled into view inside its own list**. Set the list container's `scrollTop` so the option sits inside it (for the hour column, `scrollTop` = the option's `offsetTop` minus 80 worked), then dispatch `pointerdown`, `mousedown`, `pointerup`, `mouseup`, `click` on the element, or click its coordinates once it is visible. A coordinate click on an option outside the visible part does nothing, and clicking the input toggles the picker open and closed. By hand, the picker moves only by clicking the visible bottom value (hours) or top value (minutes), about one step per second.
- The date picker's `span.day.valid` takes a plain `.click()`.
- To catch a hidden file input without opening the OS file dialog, override `HTMLInputElement.prototype.click` before pressing the button.

**YouTube Studio**
- It cannot replace a file: a changed video is a new upload and the old draft stays.
- The time box needs a direct click before typing. A triple-click on its coordinates did not take the typed time; clicking the textbox **by ref**, Ctrl+A, then typing did.
- After typing the time and Enter, the first click on Schedule only closes the time dropdown. A ref click on the Schedule button can fail where a coordinate click works. Confirm with the "Video scheduled" share dialog.
- The upload dialog's AI question lists four uses (a fake person, altered real footage, a realistic made-up scene, AI music as the main focus). "Related video" is not in the upload dialog: set it on the video's details page after scheduling, then Save.

## The rules

1. **Pick by element, not by position.** Role, text or class, with `.click()`. Calendars and lists move under a coordinate.
2. **Read every value back before Schedule**: the date button text, the spinbuttons' `aria-valuetext`, the caption field. A wrong date is only visible if you read it.
3. **Prove "nothing went live early" from the profile grid**, not from the absence of an error.
4. **Prove a crop from geometry:** the preview `<video>` element's bounding-box ratio (0.563 means 9:16) showed the Original crop held.
5. **A minimized Chrome window still works for DOM reads, refs and JS** (`screenX === -32000`, `outerWidth` 160), but CDP screenshots time out and `resize_window` does not restore it. Run the flow on refs and JS, or ask the user to un-minimize.

## Related

- [claude-in-chrome-traps.md](./claude-in-chrome-traps.md): choosing the right browser, blocked output, dialogs.
- [hidden-tab-timers-slow-to-one-a-minute.md](./hidden-tab-timers-slow-to-one-a-minute.md): why a hidden or covered window slows long page scripts.
- [chrome-allows-one-automatic-download-per-page.md](./chrome-allows-one-automatic-download-per-page.md)
