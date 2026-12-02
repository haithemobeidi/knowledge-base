---
stack: [tiktok, social-media, marketing, ffmpeg]
kind: playbook
last_verified: 2026-12-01
---

# A TikTok post with 0 views: read the page's own evidence, compare the same file on another platform, then look at the account

**One-liner:** when a TikTok post sits at 0 views, TikTok's public video page already carries the evidence (its embedded page JSON: play count, music, resolution, privacy and review flags), and TikTok Studio's per-post Checks (Music copyright check, Content check lite) give a For You eligibility read before you post. Compare every field against the posts that did get views before guessing at a cause. In one account, the only two posts whose music was added in Studio's upload editor both got 0 views while their YouTube and Instagram copies got views; baking a licensed track into the file seemed to fix it. It did not hold: ten days later, posts with the music in the file also sat at 0 while the same files did well on YouTube Shorts (section 4). Compare the same file across platforms before blaming the post.

*Playmoir, social track, 2026-11-20 and 2026-11-21. The diagnosis was done on the account's own posts through Studio and the public pages; the music correlation was later checked against the next post (below).*

## 1. Where the evidence is

- **The public video page.** Its page JSON lists the play count, the music, the resolution, the privacy setting and the review flags. Read it for the zero-view post and for posts that worked, field by field.
- **TikTok Studio, per-post Checks.** Before posting, the Music copyright check and the Content check (lite) give a read on whether the post is eligible for the For You feed.
- **A single post is a hypothesis, not a finding.** Do not name a cause from one post; line up the fields against several that worked.

## 2. The music pattern we found

On web uploads, the two posts whose music was chosen from the library ("Royalty-free sounds") in Studio's upload editor both stayed at 0 views, while their YouTube and Instagram copies had views. Every post with the music already inside the video file got views (104 to 647 across six). So the rule became: **the same file goes to all three platforms, with the licensed track mixed into it, and no sound is added in TikTok's editor.**

- This is 2 of 2, not proof. The next post made the new way (music in the file) showed 96 views at the 2026-11-28 metrics read, which is consistent with the rule and still not a proof.
- A music-in-file post still has to pass Studio's Music copyright check. The in-file royalty-free track passed it.

## 3. Pick the day, too

Check the day's big releases before fixing a slot. One post shared its day with a major game's launch, a competing story for the same audience.

## 4. When the "fix" also gets 0: compare the same file across platforms, then the account

Ten days after the music rule, three posts in a row had 0 views and 0 seconds played (TikTok never showed them once), all with the music inside the file ("original sound"). The same files on YouTube Shorts got 1,235 and 298 views in a day. The video was fine and TikTok was not distributing it; the music was a false lead.

- **Compare the same file on another platform first.** It splits "the content is weak" from "TikTok is not showing it" in one read.
- **TikTok's Account check lives only in the phone app** (TikTok Studio, More tools); Studio on the web has no account-status page. It scans the account and the last 30 posts. Here it said "no outstanding issues": no strike, no formal limit, and still 6 of 7 posts at 0 since one date.
- **Look at how the posts were made.** Every post had been uploaded and scheduled by a script driving TikTok Studio in a browser, with synthetic JavaScript clicks, plus delete-and-reupload runs and 14 posts scheduled in one sitting. Studio's Music copyright switch accepts only a real click, so the page can tell a real click from a synthetic one ([web-scheduler-pickers-ignore-clicks-under-claude-in-chrome.md](./web-scheduler-pickers-ignore-clicks-under-claude-in-chrome.md)). Unproven; the test is one post uploaded by hand.
- **Take the zeros down while you test:** delete the unposted schedule (keep the files and captions) and set the zero-view posts to "Only me". Hiding brings nothing back; TikTok does not push old posts again.

## Related

- [claude-in-chrome-traps.md](./claude-in-chrome-traps.md): driving Studio and the public pages from the user's own Chrome.
- [suspect-the-statistic-before-the-threshold.md](./suspect-the-statistic-before-the-threshold.md): check what the number measures before acting on it.
- [instrument-before-patching.md](./instrument-before-patching.md): the same evidence-first habit.
