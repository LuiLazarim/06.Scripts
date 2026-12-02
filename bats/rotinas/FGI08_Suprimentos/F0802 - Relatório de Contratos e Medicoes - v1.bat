@echo off
chcp 65001 >nul
setlocal
call "%~dp0..\..\executar_rotina.bat" "python/rotinas/FGI08_Suprimentos/F0802 - Relatório de Contratos e Medicoes - v1.py" %*
exit /b %ERRORLEVEL%
