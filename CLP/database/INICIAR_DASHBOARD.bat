@echo off
setlocal
title Dashboard - TCC

REM Pasta deste arquivo: ...\CLP\database
set "DASH_DIR=%~dp0"
for %%I in ("%DASH_DIR%..\..") do set "PROJECT_DIR=%%~fI"

cd /d "%DASH_DIR%"
set "PYTHON="

echo ==========================================
echo       INICIANDO DASHBOARD DO TCC
echo ==========================================
echo.

REM Prioriza o ambiente virtual do projeto.
if exist "%PROJECT_DIR%\.venv\Scripts\python.exe" (
    set "PYTHON=%PROJECT_DIR%\.venv\Scripts\python.exe"
)

REM Se nao houver ambiente virtual, tenta o Python Launcher.
if not defined PYTHON (
    where py >nul 2>nul
    if not errorlevel 1 (
        py -3.13 --version >nul 2>nul
        if not errorlevel 1 set "PYTHON=py -3.13"
    )
)

if not defined PYTHON (
    where python >nul 2>nul
    if not errorlevel 1 set "PYTHON=python"
)

if not defined PYTHON (
    echo ERRO: Python nao encontrado.
    echo Instale o Python 3.13 ou configure o ambiente .venv do projeto.
    pause
    exit /b 1
)

echo Python selecionado: %PYTHON%
echo.

REM Instala as dependencias do projeto, se houver requirements.txt.
if exist "%PROJECT_DIR%\requirements.txt" (
    echo Instalando dependencias de requirements.txt...
    %PYTHON% -m pip install --upgrade pip
    if errorlevel 1 goto erro
    %PYTHON% -m pip install -r "%PROJECT_DIR%\requirements.txt"
    if errorlevel 1 goto erro
) else (
    echo Instalando dependencias do dashboard...
    %PYTHON% -m pip install --upgrade pip
    if errorlevel 1 goto erro
    %PYTHON% -m pip install streamlit streamlit-autorefresh pandas plotly
    if errorlevel 1 goto erro
)

echo.
echo Iniciando o Streamlit...
echo O dashboard sera aberto no navegador.
echo Para encerrar, feche esta janela ou pressione Ctrl+C.
echo.

%PYTHON% -m streamlit run "%DASH_DIR%app.py"
if errorlevel 1 goto erro

goto fim

:erro
echo.
echo ERRO ao instalar dependencias ou iniciar o dashboard.
echo Confira a mensagem exibida acima.
pause
exit /b 1

:fim
pause
endlocal
