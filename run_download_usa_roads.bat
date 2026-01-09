@echo off
REM Batch file to download USA roads using ArcGIS Pro Python

set PYTHON_PATH="C:\Program Files\ArcGIS\Pro\bin\Python\envs\arcgispro-py3\python.exe"
set SCRIPT_PATH=%~dp0download_usa_roads.py
set REQUIREMENTS_PATH=%~dp0requirements_download.txt

echo ============================================================
echo USA Roads Downloader
echo ============================================================
echo.

REM Check if Python exists
if not exist %PYTHON_PATH% (
    echo ERROR: Python not found at %PYTHON_PATH%
    echo Please verify the Python path is correct.
    pause
    exit /b 1
)

echo Using Python: %PYTHON_PATH%
echo.

REM Install dependencies
echo Installing required packages...
%PYTHON_PATH% -m pip install -r %REQUIREMENTS_PATH%
if errorlevel 1 (
    echo ERROR: Failed to install dependencies
    pause
    exit /b 1
)

echo.
echo ============================================================
echo Starting download and processing...
echo Note: This will download Northern America data (~3.9 GB)
echo ============================================================
echo.

REM Run the script
%PYTHON_PATH% -u %SCRIPT_PATH%

if errorlevel 1 (
    echo.
    echo ERROR: Script execution failed
    pause
    exit /b 1
)

echo.
echo ============================================================
echo Script completed successfully!
echo ============================================================
pause

