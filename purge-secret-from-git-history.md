---
stack: [git, security]
kind: howto
last_verified: 2026-12-19
---

# Purge a leaked secret from git history

**When:** you committed something you shouldn't have — an API key, `.env`, private key, a DB dump with tokens/PII — and it's now in git history (possibly already pushed).

## The two-part truth

1. **Removing it from history is necessary but NOT sufficient.** Once a secret has been pushed — especially to a public/shared remote, or anywhere indexed/cached/forked — treat it as compromised and **rotate/revoke the credential.** That's the real fix; history rewriting only stops *future* exposure of the same blob.
2. **The remote is your backup until you force-push.** Do the rewrite locally, verify, THEN force-push. If anything looks wrong, re-fetch from origin (still has the old history) before pushing. The force-push is the only point of no return.

## Recipe (`git-filter-repo` — the modern tool, not `filter-branch`)

`git-filter-repo` is a single Python script, not bundled with git:
```bash
pip install git-filter-repo            # or: brew install git-filter-repo
# if the `git filter-repo` subcommand isn't on PATH, call the module directly:
python -m git_filter_repo --version
```

Investigate first:
```bash
git ls-files <path>                    # is it currently tracked?
git log --oneline --all -- <path>      # which commits touched it
git remote -v                          # is it pushed anywhere?
```

Working tree must be clean (or pass `--force`). Remove the file from ALL history:
```bash
python -m git_filter_repo --path "<path/to/secret>" --invert-paths --force
```
- `--invert-paths` = remove the named path, keep everything else.
- Rewrites every commit that contained it → **all commit SHAs from that point change.**

filter-repo **removes the `origin` remote** on purpose (so you don't push to the wrong place by reflex). Re-add it:
```bash
git remote add origin <url>
```

Verify, then force-push:
```bash
git log --all --oneline -- "<path>"          # empty = purged from history
ls "<path>"                                   # filter-repo also drops it from the worktree
git push --force-with-lease origin main       # --force-with-lease beats --force (won't clobber unexpected remote changes)
# the remote re-add can reset branch tracking:
git push origin main && git branch --set-upstream-to=origin/main main
```

## A value inside a file (keep the file), and GitHub's two blockers

When the file must stay and only a value in it goes (an email address in a recorded log, a token in a fixture), replace the text instead of removing the path. Do it in a fresh mirror, so the working copy is untouched until the result is proven:

```bash
git clone --mirror <url> scrub.git && cd scrub.git
printf 'regex:[A-Za-z0-9._%%+-]+name@example\\.com==>someone@example.com\n' > ../replace.txt   # the real value goes here
git filter-repo --replace-text ../replace.txt --force
git log --all --oneline -S'name@example'                  # 0 lines: no commit adds or removes it
git grep -c 'name@example' $(git rev-list --all) | wc -l   # 0: no revision of any file holds it
git rev-parse main^{tree}                                  # equals the working copy's HEAD^{tree} if you already fixed it there
```

`--replace-text` touches file contents only (not commit messages: check those with `git log --all --format=%B | grep`). A commit whose only change was the in-place fix becomes empty and is dropped. Keep `filter-repo/commit-map` (old id, new id) in the project if notes cite commit ids.

Then push **only branches**: `git push --force <url> refs/heads/main:refs/heads/main ...`. GitHub stops two things:

- **A ruleset that blocks force-pushes** (`push declined due to repository rule violations`) refuses `main` while other branches go through. Switch it off for that one push and back on at once, and read it back: `gh api -X PUT repos/<o>/<r>/rulesets/<id> -f enforcement=disabled`, push, `-f enforcement=active`, then `gh api repos/<o>/<r>/rulesets/<id> --jq .enforcement`.
- **`refs/pull/<n>/head`** cannot be pushed or rewritten by anyone: a pull request keeps the old commits reachable on GitHub. Only GitHub Support can purge them (and its cached views).

Afterwards every other clone must take the new history (`git fetch && git reset --hard origin/main` when nothing there is unpushed), and the local copy should drop the old objects (`git reflog expire --expire=now --all && git gc --prune=now`). Delete any backup bundle you made: it still holds the value. *(LLM Hub, 2026-12-19: a real email address in a spike's recorded output, 138 commits, two branches; the ruleset and the PR ref both met.)*

## Prevent the repeat

- Add a `.gitignore` rule — but **scope it** so you don't ignore legit files. (Don't `*.sql`-ignore your migrations; use `backup-*.sql` / `*.dump` for the dumps.)
- Secrets belong in env / a secrets manager (Fly secrets, Doppler, 1Password), never in committed files. Keep a `.env.example` with placeholders only.

## Notes

- **Solo repo:** force-push is safe. **Shared repo:** coordinate — everyone else must re-clone (their history is now divergent).
- **GitHub caches commits by SHA** for a while after a force-push, and forks keep their own copies → another reason rotation, not just purging, is the real mitigation.
- filter-repo expires reflogs + gc's, so local recovery after the rewrite is hard *by design*. The remote (pre-push) is your safety net.

## Text that never enters git: PR descriptions and comments

A git-hook guard (pre-commit, commit-msg, pre-push) never sees what you type on GitHub. On LLM Hub (2026-11-24) all three hooks passed while a pull request's description named the private term they exist to block. Editing the description afterwards only hid it: GitHub keeps every revision in the description's "edited" history, visible to anyone who can see the PR, until each revision is deleted (PR → "edited" menu → pick the revision → delete). Confirmed with GraphQL `userContentEdits` on the PR. So: run the same checker over PR titles, bodies and comments **before** posting (an agent writing them must do this by hand), and after a fix, delete the old revision, not just the text.

---
*Captured from the Playmoir pre-paywall security pass, 2026-06-29 (purged a DB dump carrying expired Google OAuth tokens + PII from 539 commits).*
