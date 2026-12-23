@echo off
setlocal
title SEV Games - Divisor de lives
if exist "%~dp0motor\python.exe" (
    "%~dp0motor\python.exe" "%~dp0dividir.py" %*
) else (
    py -3 "%~dp0dividir.py" %*
)
set "resultado=%errorlevel%"
pause
exit /b %resultado%
