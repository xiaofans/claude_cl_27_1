@echo off
chcp 65001 >nul
cd /d "%~dp0"
set "LOG=%~dp0_run.txt"
echo [%date% %time%] start >> "%LOG%"

rem ---- conda env czsc26 (same lookup as run_fetch_longdata.bat)
set "ENVP="
set "FIRST="
if exist "%USERPROFILE%\.conda\environments.txt" (
  set /p FIRST=<"%USERPROFILE%\.conda\environments.txt"
  for /f "usebackq delims=" %%L in ("%USERPROFILE%\.conda\environments.txt") do (
    echo %%L| findstr /i /r "\\czsc26 *$" >nul && set "ENVP=%%L"
  )
)
if not defined ENVP if exist "%USERPROFILE%\.conda\envs\czsc26\python.exe" set "ENVP=%USERPROFILE%\.conda\envs\czsc26"
set "ACT="
if defined FIRST if exist "%FIRST%\Scripts\activate.bat" set "ACT=%FIRST%\Scripts\activate.bat"
if not defined ACT if exist "C:\ProgramData\miniconda3\Scripts\activate.bat" set "ACT=C:\ProgramData\miniconda3\Scripts\activate.bat"
if defined ACT if defined ENVP call "%ACT%" "%ENVP%"
set "PY=python"
if defined ENVP if exist "%ENVP%\python.exe" set "PY=%ENVP%\python.exe"
echo env=%ENVP% python=%PY% >> "%LOG%"
"%PY%" -c "import sys, numpy, pandas; print(sys.version.split()[0], 'numpy', numpy.__version__, 'pandas', pandas.__version__)" >> "%LOG%" 2>&1

rem ---- 64 main-board stocks in ..\cl_testdata_long, one process per stock; results in walk\ ; progress in _walk_log.txt
"%PY%" -u yq_bt_walk.py %* >> "%LOG%" 2>&1
echo [%date% %time%] exit %errorlevel% >> "%LOG%"
