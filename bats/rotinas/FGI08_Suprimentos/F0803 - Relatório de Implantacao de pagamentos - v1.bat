@echo off
chcp 65001 >nul
setlocal
call "%~dp0..\..\executar_rotina.bat" "python/rotinas/FGI08_Suprimentos/F0803 - Relatório de Implantacao de pagamentos - v1.py" %*
exit /b %ERRORLEVEL%
