@echo off
setlocal
title SEV Video Splitter
rem Tkinter requer a instalacao completa do Python.
py -3.13 "%~dp0interface.py" %*
if errorlevel 1 pause
