@echo off
chcp 65001 >nul
setlocal
call "%~dp0..\..\executar_rotina.bat" "python/rotinas/FGI05_Financeiro/F0501 - Relatório de pagamentos - v1.py" %*
exit /b %ERRORLEVEL%
