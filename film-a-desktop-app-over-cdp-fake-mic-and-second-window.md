---
stack: [tauri, webview2, chrome-devtools-protocol, video, voice, marketing]
kind: howto
last_verified: 2026-12-11
---

# Filming a Tauri app over the debugging port: fake the microphone in the page, and pick a second window by its URL

**One-liner:** to film a voice feature with no human, override `navigator.mediaDevices.getUserMedia` in the page so it returns a MediaStream built from an AudioContext that plays a speech-synthesis WAV: the app's real recorder, waveform and local speech-to-text all run, and the voice never reaches the video (the music track does). To film a Tauri app's second window (a recap overlay), remember it is its own CDP page target: open it through its command and choose the target by URL, and never open an overlay that grabs a screen frame.

*Playmoir, social track, 2026-11-28, while filming app videos. Both are recipes that worked on the real app; the synthetic voice file was a Windows System.Speech render.*

## 1. A voice feature with no one speaking

1. Generate a WAV of the line with the platform's speech synthesis (on Windows, `System.Speech`).
2. In the page, replace `navigator.mediaDevices.getUserMedia` with a function that returns a `MediaStream`: play the WAV through an `AudioContext` into a `MediaStreamAudioDestinationNode` and return that node's `stream`.
3. Use the app normally. Its real recorder, its waveform and its local transcription all run on the fake stream, so the film shows the real feature working.
4. The voice itself is not in the screen capture, so the video carries its own music track.
5. **Keep the WAV out of git.** Inlined as base64 in a step file it was about 350 KB.

The same fake microphone tests a voice feature, not only films it: Playmoir's tester drove the real recorder, encoder and transcriber end to end over CDP this way (2026-12-08). For the no-speech path, feed it a silent source (a WAV of silence, or an oscillator at gain 0) and check the app says it heard nothing instead of saving an empty note.

## 2. A second window is its own page target

A Tauri app's second window (here a recap overlay) is a separate CDP page target, not a tab of the main one.

- Open it by calling its command from the main page (`__TAURI_INTERNALS__.invoke(...)`), then list the targets and pick the one whose URL matches (here `?mode=recap`).
- **Never open an overlay that grabs a screen frame** while filming: it would capture the user's real desktop.

## Related

- [film-an-animated-html-page-into-video.md](./film-an-animated-html-page-into-video.md): the frame-by-frame recipe over Chrome's debugging port; this article is its sibling for a running app.
- [tauri-multiwindow-dev-hmr-stranding.md](./tauri-multiwindow-dev-hmr-stranding.md): every Tauri window is its own client.
- [record-and-transcribe-on-android.md](./record-and-transcribe-on-android.md)
