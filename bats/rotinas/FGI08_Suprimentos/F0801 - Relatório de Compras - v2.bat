@echo off
chcp 65001 >nul
setlocal
call "%~dp0..\..\executar_rotina.bat" "python/rotinas/FGI08_Suprimentos/F0801 - Relatório de Compras - v2.py" %*
exit /b %ERRORLEVEL%
