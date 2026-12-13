---
stack: [process, multi-agent, git]
kind: gotcha
last_verified: 2026-12-12
---

# `git commit -- <path>` commits the working tree, not your staging — a folder pathspec sweeps in a concurrent session's edits

**One-liner:** giving `git commit` paths switches it into `--only` mode, which ignores the index and records the *current working-tree content* of every tracked file the pathspec matches. "Stage exact files, never `git add -A`" doesn't protect you if the commit line then names a folder: any tracked file under it that another session has modified, staged or not, rides your commit.

## The near miss

Playmoir, 2026-09-30. Two sessions share one checkout on purpose (per-track rule set in `PROTOCOL.md`). A mock session staged its six new files by exact path, then committed with a directory pathspec for brevity:

```
git add docs/design/prototype/landing-motion.html docs/design/prototype/screens/landing-motion*.{css,js}
git commit -m "…" -- docs/design/prototype/landing-motion.html docs/design/prototype/screens/
```

`git show --stat HEAD` showed only the six files, so nothing leaked. It was clean only because no other session happened to have a modified tracked file under `screens/` at that moment. The staging discipline did nothing here; luck did.

## The mechanism (git's own docs, git 2.50)

`git-commit(1)`, `--only`: *"Make a commit by taking the updated working tree contents of the paths specified on the command line, disregarding any contents that have been staged for other paths. This is the default mode of operation of git commit if any paths are given on the command line."*

And in the description: listing files as arguments means *"the commit will ignore changes staged in the index, and instead record the current content of the listed files."*

So a pathspec on `commit` acts as a second, silent `git add` over everything it matches. A directory, a glob, or `.` matches files you never looked at.

## The fix

1. **Never give `git commit` a directory or glob in a shared checkout.** Stage exact files, then `git commit -m "…"` with *no* pathspec: the index is then the only source.
2. If you must use a pathspec (to commit a subset while other things are staged), list **exact files**, the same list you staged.
3. **Before pushing, run `git show --stat HEAD`** (or `git log --stat origin/main..HEAD`) and read the file list. It's the only check that sees what actually went in.

## The earlier half: staging is shared too

The index is also shared by every session in the checkout. `git add` and `git rm` write it the moment they run, so a file staged early rides **whichever session commits next**. It happened three times between 2026-09-21 and 09-26, including a `git rm .npmrc` from one session landing in the other's wrap commit. The rule adopted: **nothing enters the index until the commit moment; stage the exact paths and commit in the same command.** To attribute a commit that swept in someone else's file without rewriting pushed history, add a `git notes` entry naming the real owner and push `refs/notes/commits` (other clones only see notes if they fetch `+refs/notes/*:refs/notes/*`).

## Your own hunks of a file other sessions also edited

*Playmoir, 2026-11-20 (android) and 2026-11-28 (steamos): up to five sessions in one checkout, each writing its own lines into the same shared docs (the ledger, the file index, the lessons queue).*

`git add <file>` and `git commit -- <file>` (or `--only <file>`) both take the **whole working-tree file**, so they carry every other session's uncommitted lines in it. It happened: staging the whole shared index swept another session's rows into a commit (caught before the push). `git add -p` is interactive, so an agent cannot use it. Build the index entry yourself:

1. Take the committed version: `git show HEAD:<file> > tmp`, and apply **only your change** to `tmp`.
2. Write it as a blob: `git hash-object -w tmp` (prints the blob id).
3. Put it in the index: `git update-index --cacheinfo 100644,<blob>,<file>`.
4. Commit **with no pathspec**, so the index is the only source: `git commit -m "…"`.

This also works when your lines and another session's sit in the same hunk (both appended at the end of the file, Playmoir 2026-11-29), where hunk-level staging cannot separate them: HEAD plus only your change is still exact. The working copy is untouched and keeps everyone's edits; only your lines go into the commit. Check with `git show --stat HEAD` and `git diff HEAD -- <file>` (what remains should be the other sessions' lines only). If HEAD moved while you worked, rebuild the blob from the new `HEAD:<file>`. When `git diff <file>` shows only your own lines, `git commit --only <file>` is fine.

The rules those sessions agreed afterwards:

- **Read `git diff <file>` before committing any shared doc**, and commit only your own hunks.
- **Never leave anything staged**: stage and commit in one command.
- **Never reset, amend or rebase** in the shared checkout; other sessions' work is in the same index and the same branch.
- **Announce a push first** and name the other sessions' commits riding along; a push publishes the whole branch.

## Related

- [parallel-writers-minting-ids-collide.md](./parallel-writers-minting-ids-collide.md): the same one-checkout, two-sessions setting, colliding on ledger IDs instead of files.
- `claude-project-template/global/PROTOCOL.md` → Parallel tracks, rule 5 ("The tree is not yours alone").

## The opposite slip: a silenced `git add` that staged nothing

Found 2026-12-12 (Playmoir). A commit line of the form `git add -- a b c d 2>/dev/null; git commit -m "..."` listed one path that no longer existed (a file just moved with `git mv`). `git add` refuses the WHOLE list when one pathspec matches nothing ("fatal: pathspec ... did not match any files") and stages none of the others. With its error thrown away and a `;` instead of `&&`, the commit ran anyway and recorded only what was already in the index: the lone rename from the earlier `git mv`. The result was a commit that did not build, under a message describing the whole change, and it was pushed before anyone read it.

- Never redirect `git add`'s errors, and chain with `&&` so a failed add stops the commit.
- A moved file is one path now: name the new path only (the old one is gone, and the rename is already staged by `git mv`).
- Read `git show --stat HEAD` (or `git status --short` before committing) every time; the file list is the check, the message is not.
- When it has happened and the history is shared, do not amend or reset: commit the rest at once, and say in that message that the two commits are one change, so a bisect skips between them.
