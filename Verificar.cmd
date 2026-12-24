@echo off
setlocal
title SEV Games - Verificador de partes
if exist "%~dp0motor\python.exe" (
    "%~dp0motor\python.exe" "%~dp0verificar.py" %*
) else (
    py -3 "%~dp0verificar.py" %*
)
set "resultado=%errorlevel%"
pause
exit /b %resultado%
