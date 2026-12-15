@echo off
setlocal
if exist "%~dp0..\config\ru.js" (
    cd /d "%~dp0.." || exit /b 1
) else (
    cd /d "%~dp0IaMP-ru" || exit /b 1
)
set "game=..\TH07.5 ~ Immaterial and Missing Power\th075.exe"
if not exist "%game%" goto missing
for %%G in ("%game%") do set "controls=%%~dpGru075.ini"
if not exist "config\ru075.ini" goto missing
if not exist "bin\thcrap_loader.exe" goto missing
if not exist "bin\thcrap_tasofro_075.dll" goto missing
if not exist "repos\local\lang_ru\th075\data\system\title.dat" goto missing
if not exist "repos\local\lang_ru\th075\data\character\reimu\reimu.sce" goto missing
"%SystemRoot%\System32\certutil.exe" -hashfile "%game%" SHA256 | "%SystemRoot%\System32\findstr.exe" /i /c:"bd441e99075436e8dcad26f86ffcf5e6aac4f58b0ed3ee7442e4cb39d8e22c98" >nul
if errorlevel 1 goto version
if /i "%~1"=="--check" (
    echo TH075 v1.11 OK
    exit /b 0
)
if not exist "%controls%" copy /b "config\ru075.ini" "%controls%" >nul
if not exist "%controls%" goto missing
for %%G in ("%game%") do "bin\thcrap_loader.exe" config\ru.js "%%~fG"
if errorlevel 1 goto failed
exit /b 0
:missing
echo Missing game or patch files. See IaMP-ru\README.md
goto failed
:version
echo Could not verify the original TH075 v1.11 executable.
:failed
echo Check IaMP-ru\logs\thcrap_log.txt
if /i not "%~1"=="--check" pause
exit /b 1
