@echo off
chcp 65001 >nul
setlocal
call "%~dp0..\..\executar_rotina.bat" "python/rotinas/FGI09_Permanencia/F0809 - Catracas - v2.py" %*
exit /b %ERRORLEVEL%
