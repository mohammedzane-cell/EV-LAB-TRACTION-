@echo off
rem One-folder Windows build of EV-Traction Lab, from a clean virtual environment.
rem Run from the repository root, with Python 3.12 (64-bit) installed ("py -3.12"); 3.13 also works.
cd /d "%~dp0.."
if defined EVLAB_PYTHON (
  "%EVLAB_PYTHON%" -m venv .venv-build || exit /b 1
) else (
  py -3.12 -m venv .venv-build || exit /b 1
)
call .venv-build\Scripts\activate.bat || exit /b 1
python -m pip install --upgrade pip || exit /b 1
python -m pip install -r requirements.txt || exit /b 1
pyinstaller --noconfirm --clean packaging\EVLab.spec || exit /b 1
rem Start-up self-test of the build (exit code 0 = all checks passed; log in build\smoke\smoke.log)
set "OPENBLAS_NUM_THREADS=1"
set "QT_QPA_PLATFORM=offscreen"
start /wait "" dist\EVLab\EVLab.exe --smoke build\smoke
if errorlevel 1 (type build\smoke\smoke.log & exit /b 1)
type build\smoke\smoke.log
python packaging\archive_windows.py || exit /b 1
echo Build OK: dist\EV-LAB-Windows-x64.zip
