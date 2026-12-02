@echo off
setlocal
pushd "%~dp0" || exit /b 1
set "study_python=.venv\Scripts\python.exe"

rem Reuse the project environment, or create it on first use.
if exist "%study_python%" goto dependencies
py -3.12 -m venv .venv
if errorlevel 1 goto failed

:dependencies
"%study_python%" -m pip show iaqf-stablecoin-study >nul 2>&1
if not errorlevel 1 goto study
"%study_python%" -m pip install -e .
if errorlevel 1 goto failed

:study
"%study_python%" -m iaqf study --offline --data-dir "data\raw" --output-dir "results"
if errorlevel 1 goto failed
echo.
echo Summary: "%~dp0results\tables\q1_summary.csv"
echo Figures: "%~dp0results\figures"
if /i not "%~1"=="--no-pause" pause
popd
exit /b 0

:failed
echo.
echo The study did not finish. See the error above.
if /i not "%~1"=="--no-pause" pause
popd
exit /b 1
