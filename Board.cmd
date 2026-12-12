@echo off
rem Opens the board in a window of its own (and puts a Board icon on the Desktop the first time).
rem Closing that window stops everything. After the first run, use the Desktop icon: it shows no console at all.
setlocal
set "SERVE=%~dp0vibe-harness\dashboard\serve.py"
where pythonw >nul 2>nul && (start "" pythonw "%SERVE%" --open --shortcut & goto :eof)
where python >nul 2>nul && (start "Board" /min python "%SERVE%" --open --shortcut & goto :eof)
where py >nul 2>nul && (start "Board" /min py "%SERVE%" --open --shortcut & goto :eof)
echo Python was not found on this computer, so the board cannot start.
pause
