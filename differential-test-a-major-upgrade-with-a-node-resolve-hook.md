---
stack: [nodejs, esm, zod, testing, dependencies, upgrades]
kind: playbook
last_verified: 2026-11-13
---

# Differential-test a major dependency upgrade: load the real modules under each version with a Node resolve hook and diff the outputs, including the SQL a recording fake client receives

**One-liner:** to check that a major upgrade (zod 3.25.76 to 4.6.6 here) changes nothing you rely on, run one case script twice against two real installs and `diff` the output. A `module.register()` resolve hook sends every `zod` import to the install you choose, so both runs use your real code. For the write path, call the exported function with a fake client that only records, so the comparison covers the exact SQL and parameters.

*Playmoir social track, 2026-11-13. 95 cases matched between 3.25.76 and 4.6.6; an independent session's 3,673-input run found only one difference.*

## The recipe

1. **Two installs:** the project's current one, and a new one in a scratch directory.
2. **A resolve hook** registered with `module.register()` that sends every `zod` and `zod/*` specifier to `nextResolve(spec, { parentURL: <dir with that version's node_modules> })`. The code under test is unchanged.
3. **One case script**, run twice, printing **one JSON line per case**. Then `diff`.
4. **Prove which version loaded.** zod 4 schemas carry `_zod`; check it in each run so a wrong resolve cannot pass quietly.
5. **For the write path,** import the real `applyOp(fakeClient, op)` and pass a client whose `query(text, values)` only records. Comparing the recorded SQL and params catches what a return value hides: a PATCH that suddenly gained `col = undefined` would have nulled user data.
6. **Then boot the real entry point** from a scratch working directory (so `dotenv` cannot load the real `.env`) with a dead `DATABASE_URL` and a throwaway signing key, and probe requests that write nothing.

## What it found

- 95 hand-written cases identical across the two versions.
- A separate 3,673-input run found one difference: `.int()` refusing integers past 2^53.

## Why it works

A schema library's behaviour spreads over thousands of edge cases that unit tests cover thinly. Running the same inputs through both versions turns "I believe it's compatible" into a diff you can read, and recording the downstream effect (the SQL) tests what actually matters.

## Related

- [an-advisorys-affected-range-can-cover-an-older-major-reproduce-it.md](./an-advisorys-affected-range-can-cover-an-older-major-reproduce-it.md): why the upgrade was needed.
- [framework-major-upgrade-as-its-own-project.md](./framework-major-upgrade-as-its-own-project.md)
- [monorepo-stale-dist-zod-strip.md](./monorepo-stale-dist-zod-strip.md)
- [negative-control-before-trusting-a-probe.md](./negative-control-before-trusting-a-probe.md)
