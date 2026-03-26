@echo off
REM =========================================
REM Batch file to compile rsvp.py into exe
REM Using Python 3.10 and PyInstaller
REM =========================================

REM Save the current directory
SET SCRIPT_DIR=%~dp0
cd /d "%SCRIPT_DIR%"

REM Optional: Clean previous builds
IF EXIST build rmdir /s /q build
IF EXIST dist rmdir /s /q dist
IF EXIST rsvp.spec del rsvp.spec

REM Run PyInstaller
py -3.10 -X utf8 -m PyInstaller ^
    --onedir ^
    --windowed ^
    --name rsvp ^
    --collect-all psychopy ^
    --clean ^
    rsvp.py

REM Pause at the end so you can see any output/errors
pause
