---
stack: [windows, local-models, cuda, memory, basalt]
kind: gotcha
last_verified: 2026-12-17
---

# A big local model on Windows can run out of memory with plenty of RAM free: the commit limit counts the card too

**One-liner:** loading a 125B mixture-of-experts model (Qwen3.8 Flash-Next, 98 GB file) on an RTX 5090 with 94 GB of RAM brought Windows within 1 GB of its commit limit while 59 GB of RAM was still free. On Windows the commit limit is RAM plus page file, and the NVIDIA driver charges every GPU allocation and all page-locked RAM against it. Check commit, not free RAM; the fix is a bigger page file, not closing apps.

*LLM Hub, Basalt 0.7.3 on Windows 11, 2026-12-17. The engine planned 43.8 GB of experts in RAM and none on the SSD; the load was stopped at once to keep the desktop's apps alive. Basalt's own docs say it: "The driver charges every GPU allocation and all page-locked RAM to the commit charge (RAM plus page file)".*

## The numbers

- Commit limit 100 GB: 94 GB of RAM plus an automatic 6 GB page file. The card's 32 GB does not raise it.
- Already promised before the load: about 43 to 46 GB (Chrome alone about 16).
- The model: 44 GB of locked RAM plus about 29 GB on the card, both counted.
- About 119 GB promised against a limit of 100: the load stalled with "commit free 1 GB" while RAM free read 59 GB.

## What to check and do

- Read `FreeVirtualMemory` / `CommittedBytes` and `CommitLimit` (`Win32_OperatingSystem`, `Win32_PerfFormattedData_PerfOS_Memory`) before and during a load, not only free RAM.
- Raise the limit with a page file, ideally on a drive with room (it needs an administrator and usually a restart). Little is written to it: the model's part is locked in RAM.
- Linux counts this differently, so numbers from Linux benchmarks of the same model on the same card do not carry over.
