---
stack: [windows, performance, local-llm, measurement, storage]
kind: gotcha
last_verified: 2026-12-20
---

# A load time measured right after copying or hashing a big file is a warm number

**One-liner:** after a model file is copied to a faster drive and checked against its checksum, the "after" load time flatters the drive. The whole file was just read, so the operating system still holds it in its file cache, and the load comes from RAM. Measure a cold load after a reboot (or on a file nobody has read since), and say which kind a number is.

*LLM Hub, 2026-12-20. A 33 GB local-model pack was moved from a SATA SSD to an NVMe drive on a PC with 94 GB of RAM, verified with `Get-FileHash` (30 s), then loaded: 18 s, against 67 s measured from the SATA drive a week earlier. A second load from fully off, with the engine starting as well, took 28 s. The model that had always lived on the NVMe drive loads in about 22 s, so 20 to 30 s is the honest cold expectation and 18 s is partly cache.*

## Why

Windows keeps recently read files in its standby list, as much as free RAM allows; Linux's page cache does the same. A copy reads the source, a checksum reads the copy end to end, and with RAM larger than the file both leave it cached. The next read, the model load, never touches the drive. A load right after a copy measures RAM bandwidth and the engine's own setup.

## The move itself, in an order that cannot lose the file

1. Stop whatever has the file open (the inference server).
2. Copy, don't move (`robocopy src dst /E`; its exit code 1 means "files copied", a success).
3. Verify the copy against the pack's own checksums (`SHA256SUMS.txt`), not against the source: a source read back can share a bad read with the copy.
4. Only then delete the source.
5. Point every config at the new path, including rollback copies of configs, and run the engine's own config check before starting it.
6. Time the load, and label it warm or cold.

## Related

- [a-big-local-model-on-windows-can-hit-the-commit-limit-with-ram-free.md](./a-big-local-model-on-windows-can-hit-the-commit-limit-with-ram-free.md): the other way RAM changes what a model load measures.
- [negative-control-before-trusting-a-probe.md](./negative-control-before-trusting-a-probe.md): know what a measurement can and cannot see.
