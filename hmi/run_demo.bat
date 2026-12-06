@echo off
REM HMT rig HMI - SIMULATED RIG for recording (no Arduino needed)
REM   --speed 20      : 20x real time (2 h of rig time in about 6 min)
REM   --scenario      : scripted sequence: warm-up, set-point 58 then 62 C, heater 120 then 160 W, pump fault
REM   --lag TC1=30    : TC1 responds slowly (30 s time constant). Change to the probe that is slow on
REM                     the real rig, e.g. --lag TC4=20, or --lag none
REM   --tamb 30       : room temperature in C
cd /d "%~dp0"
python hmt_hmi.py --model --speed 20 --scenario --lag TC1=30 --tamb 30 %*
pause
