---
stack: [process, multi-agent, git, release]
kind: playbook
last_verified: 2026-11-28
---

# A release gate keyed to the exact commit breaks when several AI sessions share one checkout

**One-liner:** if "the tests passed on this commit" is the release gate, any other session's docs-only commit moves HEAD and any other session's uncommitted file dirties the tree, so the gate cannot hold. What worked: announce a commit hold for the release window, prove the app paths are unchanged since the tested commit, record the results on the new HEAD and say so on the release, and commit with exact paths.

*Playmoir Android (track `android`), 2026-11-28, a release cut while other track sessions worked in the same checkout. Procedure as practised; it is a playbook, not a measured result.*

## The problem

The gate says tests and checks passed on commit X, and the release is built from X. With several sessions in one folder:

- someone commits a docs-only change, so HEAD is no longer X;
- someone has an uncommitted file, so the working tree is no longer X.

Nothing was wrong with the app, yet the gate's literal condition is false.

## What worked

1. **Announce a commit hold** for the release window, to the other sessions.
2. **Before building, prove the app is unchanged:** `git diff <tested-sha>..HEAD -- <app paths>` must be empty. Docs commits in between are then irrelevant to the build.
3. **Record the results on the new HEAD** and say on the release which commit was tested and which was built, and why they are equivalent.
4. **Commit with `git commit --only <paths>`** (or exact paths after staging), so another session's staged files are left out of your commit.

## Caution

`--only` takes the **working-tree content** of the named paths. If another session has also edited one of those files, its hunks ride your commit. Use it on files only you touched, and read `git show --stat HEAD` before pushing.

## Related

- [git-commit-pathspec-takes-the-working-tree.md](./git-commit-pathspec-takes-the-working-tree.md): the pathspec behaviour behind the caution, and the staging half of the shared-index problem.
- [parallel-writers-minting-ids-collide.md](./parallel-writers-minting-ids-collide.md): the same shared-checkout setting, colliding on IDs.
