@echo off
chcp 65001 >nul
setlocal
call "%~dp0..\..\executar_rotina.bat" "python/rotinas/C05_Compras/C0501 - Relatório de Solicitacoes - v1.py" %*
exit /b %ERRORLEVEL%
