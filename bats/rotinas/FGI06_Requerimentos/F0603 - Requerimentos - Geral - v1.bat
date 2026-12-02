@echo off
chcp 65001 >nul
setlocal
call "%~dp0..\..\executar_rotina.bat" "python/rotinas/FGI06_Requerimentos/F0603 - Requerimentos - Geral - v1.py" %*
exit /b %ERRORLEVEL%
