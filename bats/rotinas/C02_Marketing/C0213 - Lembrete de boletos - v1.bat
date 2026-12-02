@echo off
chcp 65001 >nul
setlocal
call "%~dp0..\..\executar_rotina.bat" "python/rotinas/C02_Marketing/C0213 - Lembrete de boletos - v1.py" %*
exit /b %ERRORLEVEL%
