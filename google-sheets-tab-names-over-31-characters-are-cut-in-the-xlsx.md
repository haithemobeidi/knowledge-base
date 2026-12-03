---
stack: [google-sheets, excel, xlsx, openpyxl, reporting]
kind: gotcha
last_verified: 2026-12-02
---

# Google Sheets allows tab names over 31 characters; the .xlsx download silently cuts them to Excel's 31

**One-liner:** Google Sheets accepts long tab names, but Excel caps a sheet name at 31 characters, so "File > Download > Microsoft Excel" cuts every longer name, and sometimes replaces it outright ("Sheet4"). No warning appears in either app. A report built in Sheets and sent as .xlsx goes out with truncated tabs, and a tool that rebuilds from those exports inherits the cut names. Keep every tab name at 31 characters or fewer, and check the names in the file the recipient actually gets.

*Nuveen monthly engagement reports, found 2026-11-02 on the October run.*

## What happened

The reports' first tab was meant to be "Yearly Total App Subscribers by Tenant" (38 characters) and another "Yearly Total App Subscribers by User". Every report through September went out with one tab named "Yearly Total App Subscribers by" and the other named "Sheet4" (a few "Sheet5"). The original author built them in Google Sheets and downloaded .xlsx files; those files carry no Excel `app.xml`, which marks them as Google exports. Nobody noticed for months because Sheets showed the full names.

Excel and openpyxl both refuse a name over 31 characters, so a rebuild tool can't restore the long names either; it can only choose new ones that fit.

## The fix

- Pick names that fit (here "Yearly Total App Subs by Tenant" / "... by User", chosen by the report owner).
- Find tabs in code by position or by a cell they hold, never by name, so files with either naming still build.
- Check names in the delivered file (`openpyxl.load_workbook(path).sheetnames`), not in the app you built it in.

## Related

- [[verify-the-artifact-your-user-receives]]: the general rule this is an instance of.
