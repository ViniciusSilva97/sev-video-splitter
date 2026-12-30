@echo off
setlocal
title SEV Video Splitter
rem Python completo 3.11+ com Tcl/Tk; nao depende de uma versao secundaria fixa.
where py >nul 2>&1
if errorlevel 1 goto verificar_python
py -3 -c "import sys, tkinter; sys.exit(0 if sys.version_info >= (3,11) else 1)" >nul 2>&1
if errorlevel 1 goto verificar_python
py -3 "%~dp0interface.py" %*
goto resultado

:verificar_python
where python >nul 2>&1
if errorlevel 1 goto indisponivel
python -c "import sys, tkinter; sys.exit(0 if sys.version_info >= (3,11) else 1)" >nul 2>&1
if errorlevel 1 goto indisponivel
python "%~dp0interface.py" %*
goto resultado

:indisponivel
echo Nao foi encontrado Python 3.11 ou superior com Tkinter.
echo Instale o Python completo com Tcl/Tk e tente novamente.
pause
exit /b 1

:resultado
set "resultado=%errorlevel%"
if not "%resultado%"=="0" pause
exit /b %resultado%
