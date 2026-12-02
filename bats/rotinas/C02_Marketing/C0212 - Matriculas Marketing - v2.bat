@echo off
chcp 65001 >nul
setlocal
call "%~dp0..\..\executar_rotina.bat" "python/rotinas/C02_Marketing/C0212 - Matriculas Marketing - v2.py" %*
exit /b %ERRORLEVEL%
