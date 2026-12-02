@echo off
chcp 65001 >nul
setlocal
call "%~dp0..\..\executar_rotina.bat" "python/rotinas/FGI06_Requerimentos/F0601 - Requerimentos - evasao - v1.py" %*
exit /b %ERRORLEVEL%
