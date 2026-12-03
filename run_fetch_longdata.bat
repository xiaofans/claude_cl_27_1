@echo off
chcp 65001 >nul
cd /d "%~dp0"
if not exist cl_testdata_long mkdir cl_testdata_long
set "LOG=%~dp0cl_testdata_long\_run.txt"
echo [%date% %time%] start >> "%LOG%"

rem ---- find the czsc env: the line in %USERPROFILE%\.conda\environments.txt ending with \czsc
set "ENVP="
set "FIRST="
if exist "%USERPROFILE%\.conda\environments.txt" (
  set /p FIRST=<"%USERPROFILE%\.conda\environments.txt"
  type "%USERPROFILE%\.conda\environments.txt" >> "%LOG%"
  for /f "usebackq delims=" %%L in ("%USERPROFILE%\.conda\environments.txt") do (
    echo %%L| findstr /i /r "\\czsc *$" >nul && set "ENVP=%%L"
  )
  for /f "usebackq delims=" %%L in ("%USERPROFILE%\.conda\environments.txt") do (
    echo %%L| findstr /i /r "\\czsc26 *$" >nul && set "ENVP=%%L"
  )
)
if not defined ENVP if exist "%USERPROFILE%\.conda\envs\czsc26\python.exe" set "ENVP=%USERPROFILE%\.conda\envs\czsc26"
if not defined ENVP if exist "C:\ProgramData\miniconda3\envs\czsc26\python.exe" set "ENVP=C:\ProgramData\miniconda3\envs\czsc26"
if not defined ENVP if exist "C:\ProgramData\miniconda3\envs\czsc\python.exe" set "ENVP=C:\ProgramData\miniconda3\envs\czsc"
echo env=%ENVP% base=%FIRST% >> "%LOG%"

set "ACT="
if not defined ACT if defined FIRST if exist "%FIRST%\Scripts\activate.bat" set "ACT=%FIRST%\Scripts\activate.bat"
if not defined ACT for %%P in ("%USERPROFILE%\anaconda3" "%USERPROFILE%\Anaconda3" "C:\ProgramData\Anaconda3" "C:\ProgramData\anaconda3" "D:\Anaconda3" "D:\anaconda3" "E:\Anaconda3" "%USERPROFILE%\miniconda3") do if not defined ACT if exist "%%~P\Scripts\activate.bat" set "ACT=%%~P\Scripts\activate.bat"
echo activate=%ACT% >> "%LOG%"

if defined ACT (
  if defined ENVP (call "%ACT%" "%ENVP%") else (call "%ACT%" czsc)
) else (
  call conda activate czsc
)
set "PY=python"
if defined ENVP if exist "%ENVP%\python.exe" set "PY=%ENVP%\python.exe"
echo python=%PY% >> "%LOG%"
"%PY%" -c "import sys, tushare; print(sys.version.split()[0], 'tushare', tushare.__version__)" >> "%LOG%" 2>&1
"%PY%" -u cl_fetch_longdata.py >> "%LOG%" 2>&1
echo [%date% %time%] exit %errorlevel% >> "%LOG%"
