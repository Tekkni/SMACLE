@echo off
setlocal
REM SMACLE launcher: starts the current version of the script.
REM Double-click to open SMACLE's screen. For testing: smacle status (or: smacle help)
set "CURRENT=smacle_v0.47.0.py"

if not exist "%~dp0%CURRENT%" (
    echo Cannot find %CURRENT% next to smacle.bat. Nothing has been removed.
    exit /b 1
)

REM Tidy up: remove older script versions in this folder only.
for %%F in ("%~dp0smacle_v*.py") do (
    if /I not "%%~nxF"=="%CURRENT%" (
        del "%%~fF" && echo Removed old version: %%~nxF
    )
)
if exist "%~dp0smacle.py" del "%~dp0smacle.py" && echo Removed old version: smacle.py

python "%~dp0%CURRENT%" %*
