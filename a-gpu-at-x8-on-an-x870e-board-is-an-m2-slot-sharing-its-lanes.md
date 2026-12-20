---
stack: [hardware, windows, pcie, nvme, gpu]
kind: gotcha
last_verified: 2026-12-20
---

# A graphics card at x8 on an X870E board: an M.2 drive is in a slot that borrows its lanes

**One-liner:** on AM5 X870E boards some CPU-wired M.2 slots take their lanes from the graphics slot. On a Gigabyte X870E AORUS MASTER, any drive in M2B_CPU or M2C_CPU drops the x16 slot to x8; M2A_CPU does not share. Find which drive is where from Windows, without opening the case: read each device's link width and follow its parent chain.

*LLM Hub's Windows box, 2026-12-20: an RTX 5090 at PCIe 5.0 x8 (maximum x16) with two NVMe drives; the one on CPU lanes had to be in M2B or M2C, and M2A_CPU was empty. Diagnosed from Windows; the move itself not yet done.*

## Reading it from Windows (PowerShell)

```powershell
$d = Get-PnpDevice -PresentOnly | Where-Object FriendlyName -match 'NVIDIA|NVM Express'
foreach ($x in $d) {
  $p = { param($k) (Get-PnpDeviceProperty -InstanceId $x.InstanceId -KeyName $k).Data }
  '{0}: PCIe gen {1} x{2} (max gen {3} x{4})' -f $x.FriendlyName, (& $p DEVPKEY_PciDevice_CurrentLinkSpeed),
    (& $p DEVPKEY_PciDevice_CurrentLinkWidth), (& $p DEVPKEY_PciDevice_MaxLinkSpeed), (& $p DEVPKEY_PciDevice_MaxLinkWidth)
}
```

Then walk `DEVPKEY_Device_Parent` upwards from each NVMe controller: one under "PCI Express Downstream Switch Port" and "Upstream Switch Port" hangs off the chipset (on this board, M2D_SB); one straight under a "PCI Express Root Port" is on the CPU. With the card at x8, a CPU-attached drive is in a slot that shares.

## Traps

- **nvidia-smi's current PCIe generation is not the link's speed.** The card drops its link (gen 2 here) when it has little to do, and a big MoE model that works its experts on the CPU keeps the card mostly idle. Read the generation under a real GPU load; the width is the finding.
- **Why the lanes run out on a 16-core AM5 CPU:** it has 28 PCIe 5.0 lanes, and the board spends them all (16 to the graphics slot, 4 to M2A_CPU, 4 most likely to the USB4 controller X870E requires, 4 to the chipset). The extra CPU M.2 slots exist only by borrowing from the graphics slot.
- **An M.2 adapter card in a lower slot is no better** on this board: those slots are on the chipset (PCIe 4.0 x4 and 3.0 x4), share its single uplink, cannot split for two drives, and a thick card may cover them.

## What it costs

PCIe 5.0 x8 carries about what 4.0 x16 does: games lose a few percent at most. A local model that lives on the card barely uses the link while it writes; loading from disk is limited by the disk. Worth fixing when the case is open, not urgent.
