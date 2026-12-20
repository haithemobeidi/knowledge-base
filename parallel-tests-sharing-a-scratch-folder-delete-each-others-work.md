---
stack: [testing, rust, cargo]
kind: gotcha
last_verified: 2026-12-20
---

# Tests that share a fixed scratch folder delete each other's work when they run in parallel

**One-liner:** `cargo test` runs tests on several threads by default. Two real-system tests that create, use and finally remove the same folder clash: whichever finishes first removes the folder under the other. Symptom: each passes alone, together one fails, and its own log says the work was done. Give each test its own folder, named for the test.

*LLM Hub, 2026-12-20: two ignored tests drove a coding agent inside a sandbox in `Vibe Projects\_room-lab`. Run together, the build test failed with "the Rust build did not work in the room" although the agent's transcript showed `cargo run` printing the expected line and a commit made. The other test had finished first (its `ok` came before the failure in the log) and its cleanup deleted the folder. With a folder per test, all four ran together and passed.*

## Notes

- `--test-threads=1` hides the clash instead of fixing it, and makes slow real-system tests slower still.
- When a test checks for files an agent or a subprocess reports having made, read that transcript before blaming the agent: "done but missing" points at something removing the files.
- A helper that several tests share should take the folder name (or a suffix) from its caller, so a new test cannot reuse an old one's folder by accident.

## Related
- [[windows-agent-sandbox-microsoft-execution-containers]]: the sandbox these tests exercised.
