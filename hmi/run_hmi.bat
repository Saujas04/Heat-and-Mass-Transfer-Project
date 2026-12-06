@echo off
REM HMT rig HMI launcher - double-click, or run from a terminal with options e.g.  run_hmi.bat --port COM5
cd /d "%~dp0"
python hmt_hmi.py %*
pause
