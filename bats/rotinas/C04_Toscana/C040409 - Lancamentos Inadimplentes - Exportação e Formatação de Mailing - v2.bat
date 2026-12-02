@echo off
chcp 65001 >nul
setlocal
call "%~dp0..\..\executar_rotina.bat" "python/rotinas/C04_Toscana/C040409 - Lancamentos Inadimplentes - Exportação e Formatação de Mailing - v2.py" %*
exit /b %ERRORLEVEL%
