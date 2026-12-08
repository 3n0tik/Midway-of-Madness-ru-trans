@echo off
setlocal EnableExtensions DisableDelayedExpansion
chcp 65001 >nul
title Midway Helper - Dota Sync
where node.exe >nul 2>nul
if errorlevel 1 goto missing_node
node.exe "%~dp0bootstrap.cjs" %*
set "MIDWAY_SYNC_EXIT=%errorlevel%"
goto finish
:missing_node
echo Midway Sync needs Node.js 22 or newer, including npm.
echo Install it from https://nodejs.org/ and open this file again.
set "MIDWAY_SYNC_EXIT=1"
:finish
if not "%MIDWAY_SYNC_EXIT%"=="0" pause
exit /b %MIDWAY_SYNC_EXIT%
