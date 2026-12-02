@echo off
chcp 65001 >nul
setlocal
call "%~dp0..\..\executar_rotina.bat" "python/rotinas/C02_Marketing/C0214 - Leads LandingPage - v1.py" %*
exit /b %ERRORLEVEL%
