@echo off
chcp 65001 >nul
setlocal
call "%~dp0..\..\executar_rotina.bat" "python/rotinas/FGI02_Canvas/F0201 - Canvas - v1.py" %*
exit /b %ERRORLEVEL%
