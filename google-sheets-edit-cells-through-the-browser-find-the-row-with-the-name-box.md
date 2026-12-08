---
stack: [google-sheets, claude-in-chrome, browser-automation, javascript]
kind: gotcha
last_verified: 2026-12-08
---

# Editing a Google Sheet through the browser: find the row with the Name Box, wait before each in-cell line break, paste to fill a range

**One-liner:** when an agent edits a Google Sheet by driving the user's Chrome, (1) the `gviz` CSV endpoint is fine for reading values but its row numbers are not the sheet's, so confirm every target cell through the **Name Box** before typing; (2) an in-cell line break (`alt+Enter` or `ctrl+Enter`) sent right after a long `type` can be dropped, so wait a second before each one and zoom on the cell before pressing Enter; (3) `ctrl+Enter` over a selected range filled only the active cell, so copy one cell and paste it into the range; (4) when screenshots of the Sheets tab time out, `find` refs and ref clicks still drive the tab bar; (5) `gviz` returns only the rows the tab's active filter shows, and a tab-joined string typed into a cell stays in that one cell, so when typing fails, hand the person one tab-separated line to paste.

*Nuveen monthly reporting tracker, Cove account Chrome, 2026-12-03: two recipient cells edited, a monthly tab duplicated, renamed, dated and ticked; every write read back.*

## 1. Reading is easy; row numbers from it are not

`fetch('/spreadsheets/d/<id>/gviz/tq?tqx=out:csv&sheet=<tab name>', {credentials: 'include'})`, run from a tab already on `docs.google.com`, returns the tab as CSV with the signed-in user's access. Add `&tq=select B, U` for just the columns you need, so passwords or other columns never come back in the tool output. Use `cache: 'no-store'` for the read-back after a write.

The trap is mapping a CSV line to a sheet row. `gviz` merges the top rows into one guessed header and **skips empty rows**, even with `headers=0` and an explicit `range=`. On this tab the offset between the CSV and the sheet changed partway down. `/export?format=csv&gid=` gives every row, but a `fetch` of it from the page fails: it redirects to another host and CORS blocks it.

**The fix:** before typing, put the cursor in the Name Box (`#t-name-box`), type the address (`U100`), press Enter, then read `#t-name-box`'s `value` and `#t-formula-bar-input`'s `innerText`. If the property name in column B and the old value in the target column are what you expect, that is the row. A hidden row shows up here too: asking for `B34` landed on `B35`.

## 2. In-cell line breaks get dropped

The cell held three lines ("to" addresses, `cc:`, the cc addresses). Typing line one, `ctrl+Enter`, line two, `ctrl+Enter`, line three lost the first break, joining "…office.com" and "cc:" on one line. Nothing was saved, because the edit was still open: Escape cancelled it and the cell was unchanged.

**The fix:** `type` the line, wait about a second, press `alt+Enter`, wait again, then type the next line. Before the final Enter, `zoom` on the edited cell and check the breaks. Then read the cell back through `gviz` after saving.

## 3. Fill a range by pasting

With `H16:H33` selected through the Name Box, typing `12/5/2026` and pressing `ctrl+Enter` (Sheets' "fill the selection" shortcut) wrote only `H16`. Copying `H16` (`ctrl+c`), selecting `H17:H33` in the Name Box and pasting (`ctrl+v`) filled all 17 cells. Read the column back to be sure.

## 4. When screenshots time out

`Page.captureScreenshot` timed out three times in a row on the Sheets tab while `javascript_tool` answered at once. Without screenshots the edit still worked: `find` returned refs for the sheet tabs. `right_click` on the October tab's ref opened its menu, and `find` then gave a ref for "Duplicate". `double_click` on the copy's name ref, `ctrl+a`, typing the new name and Enter renamed it. Read the tab names back from `.docs-sheet-tab-name` to confirm.

## 5. Filters hide rows from `gviz`, and a typed row stays in one cell

*A filtered tracker in a support team's Google Sheet, 2026-12-08.*

- **`gviz` respects the active filter.** The tab had 647 data rows with a filter on one column showing 11. The CSV from `/gviz/tq?tqx=out:csv&gid=0` came back with 13 lines: the header, the 11 visible rows and one row just added. A search of that CSV for a name does not prove the name isn't in the sheet. Turn the filter off or ask the person to search, before saying "not on the sheet".
- **Typing a whole row into one cell.** `type` with `New	New	345 Park Avenue	…` into the first cell did not move across cells: the whole string went into that cell, and the column's dropdown validation rejected it ("violates the data validation rules"; nothing saved). Typing cell by cell with a `Tab` key press between values then landed late and only partly (four of eight cells showed up minutes afterwards).
- **The working route:** give the person one line with real tab characters between the values, in a code block, and ask them to click the row's first cell and paste. Sheets splits it across columns and the dropdown cells accept valid values. Read the row back through `gviz` afterwards.
- On that machine an organization "Your access isn't secure" device warning sat over the sheet with a "Proceed anyway" button. That is the person's call, not the agent's: don't click it to get edits through. The Google Drive connector also lacked read scope for the file, so the browser was the only way to read it.

## Related

- [claude-in-chrome-traps.md](./claude-in-chrome-traps.md): choosing the browser by `deviceId`, query strings blocked in tool output, the Gmail `@`-mention that adds a recipient.
- [google-sheets-tab-names-over-31-characters-are-cut-in-the-xlsx.md](./google-sheets-tab-names-over-31-characters-are-cut-in-the-xlsx.md): the same tracker's reports.
