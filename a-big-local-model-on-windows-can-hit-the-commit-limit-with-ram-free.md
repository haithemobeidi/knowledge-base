---
stack: [windows, local-models, cuda, memory, basalt]
kind: gotcha
last_verified: 2026-12-20
---

# A big local model on Windows can run out of memory with plenty of RAM free: the commit limit counts the card too

**One-liner:** loading a 125B mixture-of-experts model (Qwen3.8 Flash-Next, 98 GB file) on an RTX 5090 with 94 GB of RAM brought Windows within 1 GB of its commit limit while 59 GB of RAM was still free. On Windows the commit limit is RAM plus page file, and the NVIDIA driver charges every GPU allocation and all page-locked RAM against it. Check commit, not free RAM. The better fix is to memory-map the weights instead of locking them (Basalt `mmap-experts`): file-backed pages are not charged to commit, so the same model loaded in 18 seconds with no page-file change and ran at 60 to 97 tokens per second once warm. A bigger page file is the fallback.

*LLM Hub, Basalt 0.7.3 on Windows 11, 2026-12-17. The engine planned 43.8 GB of experts in RAM and none on the SSD; the load was stopped at once to keep the desktop's apps alive. Basalt's own docs say it: "The driver charges every GPU allocation and all page-locked RAM to the commit charge (RAM plus page file)".*

## The numbers

- Commit limit 100 GB: 94 GB of RAM plus an automatic 6 GB page file. The card's 32 GB does not raise it.
- Already promised before the load: about 43 to 46 GB (Chrome alone about 16).
- The model: 44 GB of locked RAM plus about 29 GB on the card, both counted.
- About 119 GB promised against a limit of 100: the load stalled with "commit free 1 GB" while RAM free read 59 GB.

## Better: map the file, do not lock a copy

A memory-mapped file is backed by the file itself, not by the page file, so its pages do not count against commit. Windows reads each page from the disk the first time it is touched, keeps it in RAM as cache while there is room, and can drop it and read it again when another program needs the memory. Locked (page-locked) RAM is the opposite: a firm reservation, charged up front.

*Verified 2026-12-19, same PC:* the 98 GB file moved to an NVMe drive, Basalt started with `"engine": { "resident-experts": false, "mmap-experts": true }`: 27.2 GB placed on the card, 33.5 GB of experts left in the file ("experts on SSD"), loaded in 18 s. Three short answers ran at 60, 80 and 97 tokens per second as the cache warmed; RAM free stayed about 35 GB. llama.cpp maps its model file by default for the same reason (`--no-mmap` turns it off, `--mlock` locks it and brings the problem back).

- Put the file on the fastest drive (NVMe, not SATA): the warm-up reads it.
- The first answers after a start are slower; leave them out of benchmarks.
- A locked copy may still fit when the PC is otherwise idle (commit free was 77 GB with the browser closed), and fail on a busy day.

## What to check and do

- Read `FreeVirtualMemory` / `CommittedBytes` and `CommitLimit` (`Win32_OperatingSystem`, `Win32_PerfFormattedData_PerfOS_Memory`) before and during a load, not only free RAM.
- If the engine cannot map its weights, raise the limit with a page file, ideally on a drive with room (it needs an administrator and usually a restart). Little is written to it: the model's part is locked in RAM.
- Linux counts this differently, so numbers from Linux benchmarks of the same model on the same card do not carry over.

## Reading the memory while it runs (2026-12-20)

With the experts memory-mapped, Task Manager's "in use" climbs during a chat (76 to 80 GB of 94 here) and looks like a leak. Split the engine's working set before worrying: it was 60.7 GB = 33.8 GB private (its own copy and buffers, flat) + 26.9 GB file-backed (pages of the model file read from the NVMe as the conversation reached new experts). Committed stayed flat at about 61 GB of a 99.6 GB limit, and the drive was reading 2 MB/s once the chat's experts were in. Windows drops file-backed pages first when another program needs the room, at the cost of a re-read later. The upside of the climb: generation went from 40-54 tokens/s cold to 138-150 warm as the expert cache hit rate reached 87-94%.
