---
stack: [windows, powershell, tauri, webview2, testing]
kind: technique
last_verified: 2026-11-29
---

# Screenshot a running Windows app's window with PrintWindow, not CopyFromScreen, and crop the invisible border

**One-liner:** to capture a running desktop app's window (Tauri/WebView2 included) from a script, call `PrintWindow(hwnd, hdc, 2)` into a bitmap the size of `GetWindowRect`. `Graphics.CopyFromScreen` copies whatever pixels are on top at that spot, so a terminal over the app ends up in the picture. Call `SetProcessDPIAware` first, then crop Windows 11's invisible resize border off the rect.

*Playmoir, desktop track, 2026-11-29: capturing the real Home screen of the running dev app (Tauri 2, WebView2) as the "Today" baseline for a redesign mock. Windows 11 Pro 10.0.26200, PowerShell 7.*

## What happened

The first capture used `CopyFromScreen` on the window's rectangle. The founder's terminal was over the left half of the app, so the picture showed the terminal. The same rectangle captured with `PrintWindow(..., 2)` came out as the whole app, with nothing on top. A loop of 45 captures, one every 4 s, ran the same way while other windows moved around.

`PrintWindow` asks the window to draw itself into your bitmap. It doesn't focus, move or resize the window, so it's a passive read. That makes it safe next to another session's test run, where a debug-port override is not ([a-shared-dev-app-is-shared-state-between-ai-sessions.md](./a-shared-dev-app-is-shared-state-between-ai-sessions.md)).

## The border

`GetWindowRect` returned 1456 x 1229 for a window whose content is 1440 x 1220. Sampling the pixels showed black for columns 0 to 7 and 1448 to 1455, black for the last 8 rows, and a 1 px dark line on top: Windows 11's invisible resize border plus the top edge. So crop `(8, 1, 1440, 1220)`. Measure it once on your machine by sampling the edge pixels; don't assume it.

## The script

```powershell
param([string]$Out = "$PSScriptRoot\shot.png", [string]$Title = "Playmoir")
Add-Type -AssemblyName System.Drawing
Add-Type @"
using System; using System.Runtime.InteropServices;
public class W {
  [DllImport("user32.dll")] public static extern bool GetWindowRect(IntPtr h, out RECT r);
  [DllImport("user32.dll")] public static extern bool SetProcessDPIAware();
  [DllImport("user32.dll")] public static extern bool PrintWindow(IntPtr h, IntPtr hdc, uint flags);
  public struct RECT { public int Left, Top, Right, Bottom; }
}
"@
[W]::SetProcessDPIAware() | Out-Null
$p = Get-Process | Where-Object { $_.MainWindowTitle -like "*$Title*" -and $_.MainWindowHandle -ne 0 } | Select-Object -First 1
$r = New-Object W+RECT; [W]::GetWindowRect($p.MainWindowHandle, [ref]$r) | Out-Null
$bmp = New-Object System.Drawing.Bitmap ($r.Right - $r.Left), ($r.Bottom - $r.Top)
$g = [System.Drawing.Graphics]::FromImage($bmp); $hdc = $g.GetHdc()
[W]::PrintWindow($p.MainWindowHandle, $hdc, 2) | Out-Null   # 2 = PW_RENDERFULLCONTENT
$g.ReleaseHdc($hdc); $bmp.Save($Out, [System.Drawing.Imaging.ImageFormat]::Png)
```

Crop afterwards with `$bmp.Clone((New-Object System.Drawing.Rectangle 8, 1, 1440, 1220), $bmp.PixelFormat)`.

## Notes

- **`SetProcessDPIAware` before `GetWindowRect`**, so the rect is in physical pixels on a scaled display. Not tested here: this display runs at 100 %, where both give the same numbers.
- **Find the window by its title**, not by its process name. A Tauri app has several processes; only one owns the main window.
- **To tell whether the user moved between screens** during a capture loop, shrink each frame to about 48 x 40 grey pixels and compare the mean absolute difference to the previous frame. Here all 45 frames were one screen: the user never got the message asking them to click through.

## Related

- [crop-a-screenshot-region-in-css.md](./crop-a-screenshot-region-in-css.md)
- [film-a-desktop-app-over-cdp-fake-mic-and-second-window.md](./film-a-desktop-app-over-cdp-fake-mic-and-second-window.md): for motion, not stills
