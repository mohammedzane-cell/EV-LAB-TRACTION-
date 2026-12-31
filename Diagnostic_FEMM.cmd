@echo off
setlocal
cd /d "%~dp0"
set "OPENBLAS_NUM_THREADS=1"
set "OMP_NUM_THREADS=1"
if exist "EVLab.exe" (
    start "" "%~dp0EVLab.exe" --diagnostic
    exit /b
)
set "PYTHONPATH=%CD%\src"
for %%D in (.venv .venv-build) do (
    if exist "%%D\Scripts\pythonw.exe" (
        start "" "%%D\Scripts\pythonw.exe" -m evlab --diagnostic
        exit /b
    )
)
echo Environnement absent. Suivez docs\DEMARRAGE.md pour installer Python 3.12 et les dependances.
pause
exit /b 1
