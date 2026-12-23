@echo off
title SEV Games - Divisor de lives
if exist "%~dp0motor\python.exe" (
    "%~dp0motor\python.exe" "%~dp0dividir.py" %1
) else (
    py -3 "%~dp0dividir.py" %1
)
pause
