---
stack: [windows, desktop, design, responsive, tauri]
kind: technique
last_verified: 2026-12-07
---

# A desktop app's "small screen" is the display-scaled work area: 13-14 inch 1080p laptops default to 150%, a maximized window of about 1280 × 672

**One-liner:** "full screen" on Windows is the monitor's resolution divided by Windows' display scale, minus the taskbar. Windows picks the default scale from the screen's pixel density at its device type's viewing distance, so the common 13-14 inch 1080p laptop lands on **150%** and a maximized window gets about **1280 × 672** layout pixels; a 15.6-16 inch 1080p laptop lands on 125% (about 1536 × 816). Design the small layout and the minimum window against that, not against "1080p". A 720-tall minimum window would not even fit the 13-14 inch laptop.

*Playmoir desktop 2.0, 2026-12-03: the minimum height was about to rise from 600 to 720 when the arithmetic showed it would not fit the budget laptop's maximized window.*

## The rule, from Microsoft

Microsoft's OEM guidance ("Guidance for Rounded Display Bezels", learn.microsoft.com, Windows hardware design) gives the tables (quoted there):

| Optimal zoom | Default scale |
|---|---|
| < 1.2 | 100% |
| ≥ 1.2 and < 1.43 | 125% |
| ≥ 1.43 and < 1.78 | 150% |
| ≥ 1.78 and < 2.32 | 200% |
| ≥ 2.32 | 250% (capped by the max for the vertical resolution) |

Max scale by vertical resolution: < 900 → 100%, 900-1079 → 125%, 1080-1439 → 150%, 1440-1799 → 200%, 1800+ → 250%. Viewing distance: laptop 24.5", desktop 28". "Note that 96 is the default DPI and 28 is the default viewing distance."

The formula itself is an image on that page. **zoom = (native DPI / 96) × (viewing distance / 28)** reproduces the page's worked example exactly (12.4" 2560 × 1600, 243.46 DPI, laptop: 2.536 × 0.875 = 2.2, "Optimal Zoom 2.2"), so treat it as inferred but checked.

## Worked out

| Screen | Zoom | Default | Maximized window (minus a 48px taskbar) |
|---|---|---|---|
| 13.3" 1920 × 1080 | 1.51 | 150% | 1280 × 672 |
| 14" 1920 × 1080 | 1.435 | 150% (just over 1.43) | 1280 × 672 |
| 15.6" 1920 × 1080 | 1.29 | 125% | 1536 × 816 |
| 14" 2560 × 1440 | 1.91 | 200% | 1280 × 672 |
| 24" 1080p / 27" 1440p desktop | < 1.2 | 100% | 1920 × 1032 / 2560 × 1392 |

How common: Steam's Hardware Survey (November 2026) puts 1920 × 1080 on 49.92% of primary displays and 2560 × 1440 on 22.25%. The survey reports physical resolution only and does not split laptops from desktops, so the desktop monitors at 100% are likely the most common windows and the 13-14 inch laptop is the smallest common one.

## Two consequences for layout (Playmoir, 2026-12-06/07)

**The default window is a maximized 16:9 one, not a fixed tall size.** A fixed default like 1440 × 1220 does not fit a maximized 1080p screen (about 1920 × 1032 of layout pixels after the taskbar), and on that screen most users maximize anyway. Design the default layout for the maximized 16:9 window first and treat a fixed size as one case among many.

**A "narrow window" breakpoint that stacks content vertically must also check height.** The 13-14 inch laptop above is narrow (1280) *and* short (672): a rule that stacks a shelf under the hero whenever the window is under 1300 wide ran the shelf into the hero there. Stack only when there is height for it (in Playmoir: under 1300 wide *and* over 940 tall), and keep the wide layout's one row, tightened, on a window that is narrow and short. Measure the gap at the threshold on both sides: at 910 tall the stacked shelf cleared the hero by 4 px, which is why the line moved from 900 to 940.

## Caveats

- The 48px Windows 11 taskbar height has no Microsoft source; third-party guides give 48 at the default size.
- The 14 inch 1080p case sits a hair over the 150% threshold; an OEM can also ship another default, and users change it.
- A user who raises the scale (1080p at 175%) gets a window shorter than 600, so a minimum window still has to degrade somewhere: decide which surfaces hide and which scroll.
