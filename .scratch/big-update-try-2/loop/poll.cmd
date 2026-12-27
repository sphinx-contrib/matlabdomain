@echo off
rem One run of the reviewer. Copy this file to C:\rl and let Task Scheduler start
rem the copy: a run moves the checkout that this file is in.
set "PATH=%USERPROFILE%\.local\bin;%PATH%"
cd /d C:\src\matlabdomain-loop || exit /b 1
git fetch -q origin 1.0-rc && git checkout -q --detach FETCH_HEAD
cd .scratch\big-update-try-2\loop || exit /b 1
uv run --no-project python -I loop.py reviewer >> C:\rl\poll.log 2>&1
