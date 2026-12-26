---
stack: [process, multi-agent, testing, chrome-devtools-protocol]
kind: gotcha
last_verified: 2026-12-25
---

# When AI sessions share one running dev app, the app is shared state like the git index

**One-liner:** two sessions on one checkout also share the one running dev app. A session that drives it through its debug port for a screenshot can disturb another session's automated test run: one 1.5 s device-metrics override produced a layout blip inside a run of about 45 journeys. Ask the app's owner before driving the app through its debug port, and if it already happened, report the exact second so the overlapping journeys can be re-run.

*Playmoir, social track, 2026-11-28 (a marketing session screenshotting while another session's test run was in progress).*

## What happened

A session set a CDP device-metrics override for about 1.5 s to take a screenshot at a given size. In the same app another session was running an automated test of about 45 journeys, and a layout blip showed up in it. The app was not at fault; the test had been touched from outside.

## The rule

1. **Treat the running app like the index:** one driver at a time, with the owner's say.
2. **Ask first.** Before attaching to a debug port another session may be using, ask the session that owns the app.
3. **If you already did it, say when.** Report the exact second, so the other session can re-run only the overlapping journeys instead of distrusting the whole run.

## The user is a driver too

Same rule, third party (Playmoir desktop, 2026-12-02): a session ran a timed capture over CDP (hover a cover, move off, screenshot every few hundred ms) while the founder, back from a break, was using the same app. Real mouse moves and the script's synthetic ones interleaved; a screenshot showed a game the script never pointed at, and the run had to be thrown away. The founder had not known a test was running. Before any measurement that depends on where the pointer is or what is on screen: say so in chat and wait for "hands off", or run it while the user is away; and read every capture for something the script did not do before trusting it.

## A second incident: typing over a restored draft (2026-12-11)
A tester agent typed into Home's composer while it showed an "Unsaved draft found" banner; the draft autosave then overwrote the user's own unsent text with the test's. Tester briefs must say: before typing into any composer, check for a restored draft, and start a fresh entry or stop and report it.

## A third incident: a helper killed it by image name (2026-12-13)

A tester subagent, clearing its own hung Node helper, ran `taskkill /IM node.exe`. The project's Vite dev server and the Tauri dev harness are `node.exe` too: both died mid-walk, the app window was left on "localhost refused to connect", and the owner had to relaunch (in that project the owner starts the dev app, so no session could put it back).

**The rule, now in the tester's standing instructions** (`claude-project-template/global/agents/tester.md`): stop only processes you started, by PID. Never `taskkill /IM`, `Stop-Process -Name` or `pkill` by name: an image name is shared with the app under test, the user's own browser and every other session's helpers. Record the PID when you start a helper; a hung one is killed by that PID or reported.

## The editor is a driver too: a hot reload between two writes breaks the app in the user's hands (2026-12-14)

The owner had the dev app open and was using it while the session edited. A refactor changed what a hook RETURNS (an object with a `head` field became the head itself, or null) in one write, and updated the component that reads it in the next. Between the two, hot reload ran the new hook under the old consumer: `Cannot read properties of null (reading 'head')`, the error boundary fired, twice, in the app the owner was looking at. A later edit that added a `useCallback` to a hook gave a "change in the order of Hooks" error the same way. Nothing was wrong once both writes had landed, and a type check between them would not have caught it either: the check runs on the files as a whole, the reload runs on each save.

**The rule:** with a live hot-reloading app, order the writes so every intermediate state renders. Change the CONSUMER first, so it tolerates both shapes (or land the hook and its consumer in one write); never the hook first. If it happened anyway, say so: the owner may have seen an error screen and should know it was the edit, not their data.

**Three more cases of the same rule, each hit once more the same day:**
- *Several edits to one file are several reloads.* Adding `memo(` to a component in one edit and its import in the next left a file that could not run in between. A change that touches several places in one file goes in as ONE write: a scripted splice that asserts each anchor is found exactly once, then writes the whole file.
- *Order across files by what still runs.* Remove a prop from the component that reads it only after the parent has stopped passing it (or the other way round for a prop being added: the child accepts it first); add an export before the file that imports it; create new files before wiring the one line that mounts them.
- *A changed hook list cannot be ordered around.* Adding a `useRef` and a `useEffect` to a custom hook while its screen was mounted tripped Fast Refresh's hook-order check and put the screen's error boundary up. Reload the page right after such an edit, and tell the owner the error was the edit. Merging two effects into one does it too (the count went down, not up; 2026-12-19): React's message is "Should have a queue. You are likely calling Hooks conditionally", and five checks run after the edit all read as "the fix broke the screen" until the card's text was read. A driver that checks a screen after a hook edit reads the error card's text before it concludes anything.

## A tester that "starts clean" undoes the user's own test (2026-12-14)

The owner was trying a new feature by hand (a feeling tapped on a game) when a tester agent was sent to walk the next change on the same game. Its brief said the game should start with no entries; it found one, took it off, and reported that at the end. That entry was the owner's own in-progress test, a minute old.

**The rule, for every brief that touches real data:** record the starting state; delete or undo only what you created (a marker in the text, here `TESTER7`, makes that checkable); anything that was there before you is reported, never removed, even when the walk as written cannot start from it. Use another game, or stop and say so.

## A probe reads the owner's live settings, and the owner is a second user of the machine (2026-12-20)

A test script that drives the owner's running dev app sees the app as the owner last left it. Two things followed from that in one session:

- **A setting changed between two runs.** The owner switched a new option off, by choice, between one run of a 20-check probe and the next. Three checks then failed with the app entirely correct: they were measuring labels the owner had hidden. Worse, the opacity-only checks around them still passed, on elements that were `display: none` (see [negative-control-before-trusting-a-probe.md](./negative-control-before-trusting-a-probe.md)). A probe pins every setting it depends on at its start (read it, set what the check needs) and puts back exactly what it found at its end. "What it found" includes flags the owner re-armed on purpose.
- **The owner was using the machine.** A tester walking the main window over the debug port, with page reloads, on-purpose crashes and per-frame sampling, ran while the owner was in a match of an online game: "pause testing". No window was opened and no focus was taken; the reloads on the second screen and the load were enough. Stop every tester and probe at the owner's word and leave the app untouched until they say to resume; on resuming, first read back (without input) what the interrupted run may have left changed. Before a walk of more than a couple of minutes, say so in one line. A quiet walk reloads nothing it does not have to, does not switch modes, and does not run a heavy build beside itself.

## The user answers the test's dialogs (2026-12-20)

LLM Hub: a session drove the owner's visible app over its debug port to prove that, after a folder key was closed, the agent's permission box would ask again and wait. Twice the box "answered itself" within seconds with **yes**, and the key came back. That looked like a serious bug (a security prompt approving itself), and the session spent about half an hour on it: read the waiting code (sound: each box has its own id, only the window answers it), tried to log the window's calls (the hook did not take), reproduced it twice. The owner, at the PC, then asked "should I be clicking approve or no?": they had been answering the boxes the script was waiting on. Hands off, the box waited 30 s untouched and Deny held.

**The rule:** before driving an app the owner can see, say so and ask for hands off; a dialog that seems to answer itself is a person until shown otherwise, so ask "did you click it?" before reading code. A box answered in less time than a human reads it is still a human if one is at the screen.

## The installed app, and the agent working inside it (2026-12-25)

LLM Hub on the user's laptop. A session closed the app by name to start its own build, and it was the user's own open window. Later it told the user to restart the app to pick up a fix, while the app's local agent was in the middle of a job for them: "bruh it was working lol you stopped it", and "i didn't know you were doing anything".

**The rule:** before closing, replacing or suggesting a restart of an app the user has open, check who started it and whether anything inside it is still working, say in one line what you are about to do, and wait for a yes. "Restart it when you like" is not enough when the user cannot see that a restart ends the job. If a build has to wait for that, it waits.

## Related

- [git-commit-pathspec-takes-the-working-tree.md](./git-commit-pathspec-takes-the-working-tree.md): the shared index half of the same setting.
- [parallel-writers-minting-ids-collide.md](./parallel-writers-minting-ids-collide.md): shared ledger IDs.
- [negative-control-before-trusting-a-probe.md](./negative-control-before-trusting-a-probe.md): why a disturbed run is not a verdict.

## A test that writes uses a made-up record (2026-12-25)
A session checked a new "Finished" switch on a real game and the switch, built from a mock's line, also cleared that game's reminder. The owner's own reminder was gone, and it read to them as "the sync is broken". "The data is expendable" covers what a test adds; it does not cover quietly changing the state somebody is living with. Create a throwaway record and flip, edit and delete that one. And before building a line of a mock that REMOVES something of the user's, check it against what the shipped app does: the shipped rule was to hide the reminder, never clear it.
