@echo off
chcp 65001 >nul
setlocal
call "%~dp0..\..\executar_rotina.bat" "python/rotinas/C01_Financeiro/C0111 - relatorio do extrato de caixa - v2.py" %*
exit /b %ERRORLEVEL%
