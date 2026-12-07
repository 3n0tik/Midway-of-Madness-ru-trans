@echo off
chcp 65001 >nul
setlocal
cd /d "%~dp0"
title Midway Helper - Dota Sync
where node >nul 2>nul
if errorlevel 1 goto missing_node
node -e "if (Number(process.versions.node.split('.')[0]) < 22) process.exit(1)"
if errorlevel 1 goto missing_node
where npm.cmd >nul 2>nul
if errorlevel 1 goto missing_node

rem Reinstall only after the lock file changes or an incomplete installation.
node -e "const fs=require('node:fs'),crypto=require('node:crypto');try{const hash=crypto.createHash('sha256').update(fs.readFileSync('package-lock.json')).digest('hex');if(fs.readFileSync('node_modules/.midway-install-sha256','utf8')!==hash)process.exit(1);require('steam-user');require('steam-session');require('qrcode-terminal')}catch{process.exit(1)}" >nul 2>nul
if not errorlevel 1 goto ready
echo Устанавливаю зависимости Midway Sync из package-lock.json...
call npm.cmd ci --ignore-scripts
if errorlevel 1 goto install_failed
node -e "const fs=require('node:fs'),crypto=require('node:crypto');fs.writeFileSync('node_modules/.midway-install-sha256',crypto.createHash('sha256').update(fs.readFileSync('package-lock.json')).digest('hex'))"
if errorlevel 1 goto install_failed

:ready
echo Закрой Dota и другие игры Steam перед синхронизацией.
call npm.cmd start
goto done

:missing_node
echo Нужен Node.js версии 22 или новее вместе с npm.
echo Установи Node.js с https://nodejs.org/ и снова открой этот файл.
goto done

:install_failed
echo Не удалось установить зависимости. Проверь подключение к интернету и повтори запуск.

:done
echo.
pause
endlocal
