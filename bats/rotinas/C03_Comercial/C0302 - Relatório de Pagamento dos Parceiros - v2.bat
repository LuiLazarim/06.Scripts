@echo off
chcp 65001 >nul
setlocal
call "%~dp0..\..\executar_rotina.bat" "python/rotinas/C03_Comercial/C0302 - Relatório de Pagamento dos Parceiros - v2.py" %*
exit /b %ERRORLEVEL%
