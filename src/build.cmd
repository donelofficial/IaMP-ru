@echo off
setlocal
cd /d "%~dp0..\.."
set "ZIG_GLOBAL_CACHE_DIR=%TEMP%\th075-zig-global"
set "ZIG_LOCAL_CACHE_DIR=%TEMP%\th075-zig-local"
set "cc=zig.exe"
if exist ".tools\cc\ziglang\zig.exe" set "cc=.tools\cc\ziglang\zig.exe"
"%cc%" cc -target x86-windows-gnu -O2 -s -shared -DTH075_STANDALONE "%~dp0th075.c" "%~dp0plugin.def" -lgdi32 -o "%~dp0..\bin\thcrap_tasofro_075.dll"
exit /b %errorlevel%
