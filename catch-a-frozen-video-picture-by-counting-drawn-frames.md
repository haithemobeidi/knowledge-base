---
stack: [javascript, video, testing, dom]
kind: technique
last_verified: 2026-11-29
---

# Catch a frozen video picture by counting the frames it draws

**One-liner:** to tell from a script whether a playing video is really drawing, count `requestVideoFrameCallback` callbacks over a window and compare with how far `currentTime` moved. A healthy 60 fps YouTube Short gave about 91 callbacks in 1.5 s; a frozen picture gives about none while `currentTime` keeps moving, because the sound keeps the clock running. An agent can test video health on a live page this way, without judging screenshots.

*AutoScroller, 2026-11-29: used to test every way the extension skips a Short (the Next button, its end-of-video routine, two clicks 30 ms apart, click plus scroll, click plus ArrowDown) against a reported "picture stuck, sound plays" freeze. All drew normally, so the freeze was not reproduced that way.*

```js
const drawing = (v, ms = 1500) => new Promise((done) => {
  let frames = 0, handle;
  const t0 = v.currentTime;
  const count = () => { frames++; handle = v.requestVideoFrameCallback(count); };
  handle = v.requestVideoFrameCallback(count);
  setTimeout(() => { v.cancelVideoFrameCallback(handle); done({ frames, moved: v.currentTime - t0 }); }, ms);
});
```

Read it as: frames near the fps times the window and `moved` near the window, healthy; frames near 0 with `moved` near the window, a frozen picture; both near 0, paused or stalled.

Run it on a visible tab. A hidden tab draws nothing, so it would read as frozen (not tested; Chrome also stops decoding the video track of some hidden-tab video while the sound plays, which is one of the freeze's suspects).

## Related
- [[a-looping-video-never-fires-ended]]: the Shorts loop; AutoScroller built this test while chasing a freeze in its skips.
