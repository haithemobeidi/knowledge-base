---
stack: [zod, npm, security, advisories, nodejs, dependencies]
kind: gotcha
last_verified: 2026-11-13
---

# An advisory's "affected < X.Y" range can cover an older major the advisory never names: reproduce on your installed version before ruling

**One-liner:** GHSA-mrhx-c7xc-m3w5 names only zod 4's `$ZodArray`. Zod 3.25's `ZodArray._parse` has the same flaw, so a capped `z.array(...).max(5000)` was no protection: a 10 MB body of bad elements ran a 200 MB heap out of memory. The fix existed only in the next major (4.6.6), so "patch it" meant a major upgrade. Before ruling "not affected" or "needs a major bump", reproduce with your real inputs on your installed version.

*Playmoir social track, 2026-11-13. Reproduced on the server's installed zod 3.25; the control below shows the cost is validation.*

## What happened

The advisory's text and range named zod 4. The installed version was 3.25, and a reader could conclude "not affected". Reading the 3.25 source (`v3/types.js`) showed `ZodArray._parse` adds the `.max()` issue **and still parses and records every element**, so a size cap on the array does not bound the work.

## The reproduction

- A body of about 10 MB of invalid elements, sent to a route validated by a capped array, ran a **200 MB heap out of memory**.
- **Control:** the same body under an unchecked key cost 1 ms. That proves the cost is validation, not `JSON.parse`.

## The rules

1. **An advisory's named class is not its full reach.** If the code path is the same in the older line, test the older line.
2. **Reproduce with your real input shape and your real limit**, not the advisory's example.
3. **Include a control** that isolates the suspect stage (here, parse vs validation).
4. **Check where the fix exists before planning.** Here only the next major had it, so the exposed side (the server) took a major upgrade and the clients were scheduled separately. Verify such an upgrade the way [differential-test-a-major-upgrade-with-a-node-resolve-hook.md](./differential-test-a-major-upgrade-with-a-node-resolve-hook.md) does.

## Related

- [negative-control-before-trusting-a-probe.md](./negative-control-before-trusting-a-probe.md)
- [framework-major-upgrade-as-its-own-project.md](./framework-major-upgrade-as-its-own-project.md)
- [pre-launch-security-audit-playbook.md](./pre-launch-security-audit-playbook.md)
