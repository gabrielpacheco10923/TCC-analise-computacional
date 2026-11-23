@echo off
cd /d "%~dp0\..\.."

".venv\Scripts\python.exe" -m streamlit run "CLP\database\app.py"

pause