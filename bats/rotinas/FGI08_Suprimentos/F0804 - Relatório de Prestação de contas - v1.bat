@echo off
chcp 65001 >nul
setlocal
call "%~dp0..\..\executar_rotina.bat" "python/rotinas/FGI08_Suprimentos/F0804 - Relatório de Prestação de contas - v1.py" %*
exit /b %ERRORLEVEL%
