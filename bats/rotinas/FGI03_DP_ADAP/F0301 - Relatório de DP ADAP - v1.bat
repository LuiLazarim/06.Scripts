@echo off
chcp 65001 >nul
setlocal
call "%~dp0..\..\executar_rotina.bat" "python/rotinas/FGI03_DP_ADAP/F0301 - Relatório de DP ADAP - v1.py" %*
exit /b %ERRORLEVEL%
