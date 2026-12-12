@echo off
rem Opens the live board: starts its helper on this computer (unless it is already running)
rem and opens the browser on it. The helper stops by itself after four hours with no page open.
setlocal
set "SERVE=%~dp0vibe-harness\dashboard\serve.py"
where pythonw >nul 2>nul && (start "" pythonw "%SERVE%" --open & goto :eof)
where python >nul 2>nul && (start "Board" /min python "%SERVE%" --open & goto :eof)
where py >nul 2>nul && (start "Board" /min py "%SERVE%" --open & goto :eof)
echo Python was not found on this computer, so the board cannot start.
pause
