@echo off
chcp 65001 >nul
setlocal EnableExtensions

set "ROOT_DIR=%~dp0.."
set "PYTHONUTF8=1"
set "PYTHONIOENCODING=utf-8"

:: 1. Resolve o interpretador Python (ambiente Conda fora do OneDrive -> fallback Anaconda -> PATH)
set "PYTHON_EXE="
if exist "%USERPROFILE%\.conda\envs\processamentoDados\python.exe" (
    set "PYTHON_EXE=%USERPROFILE%\.conda\envs\processamentoDados\python.exe"
) else if exist "C:\ProgramData\anaconda3\python.exe" (
    set "PYTHON_EXE=C:\ProgramData\anaconda3\python.exe"
) else (
    for /f "delims=" %%I in ('where python 2^>nul') do (
        if not defined PYTHON_EXE set "PYTHON_EXE=%%I"
    )
)

if not defined PYTHON_EXE (
    echo [ERRO] Interpretador Python nao encontrado. Verifique o ambiente Conda 'processamentoDados'.
    exit /b 1
)

:: 2. Modo interativo caso executado com duplo clique sem parametros
if "%~1"=="" (
    echo ========================================================================
    echo   EXECUTOR DE ROTINAS - 06.Scripts
    echo ========================================================================
    echo Exemplos:
    echo   executar_rotina.bat --list
    echo   executar_rotina.bat C0207
    echo   executar_rotina.bat F0101
    echo.
    set /p "ALVO=Digite o codigo da rotina (ou --list para listar): "
    if "%ALVO%"=="" exit /b 0
    "%PYTHON_EXE%" "%ROOT_DIR%\scripts\runner.py" "%ALVO%"
    set "RC=%ERRORLEVEL%"
    echo.
    pause
    exit /b %RC%
)

:: 3. Execucao direta (ideal para terminal ou Agendador de Tarefas do Windows)
"%PYTHON_EXE%" "%ROOT_DIR%\scripts\runner.py" %*
exit /b %ERRORLEVEL%
