@echo off
chcp 65001 >nul
setlocal
call "%~dp0..\..\executar_rotina.bat" "python/rotinas/C01_Financeiro/C0120 - lançamentos Inadimplentes - Gestão de Acordos e Assessorias - v2.py" %*
exit /b %ERRORLEVEL%
