'use strict';
// Keep Windows batch parsing out of dependency installation and application code.
const fs = require('fs');
const path = require('path');
const crypto = require('crypto');
const {createRequire} = require('module');
const {spawnSync} = require('child_process');

const STAMP = '.midway-install-sha256';

function dependenciesReady(directory) {
  try {
    const manifest = JSON.parse(fs.readFileSync(path.join(directory, 'package.json'), 'utf8'));
    const localRequire = createRequire(path.join(directory, 'package.json'));
    const modules = path.join(directory, 'node_modules');
    for (const name of Object.keys(manifest.dependencies || {})) {
      const relative = path.relative(modules, localRequire.resolve(name));
      if (relative === '..' || relative.startsWith('..' + path.sep) || path.isAbsolute(relative)) return false;
      localRequire(name);
    }
    return true;
  } catch { return false; }
}

function findNpmCli(execPath, env) {
  const candidates = [];
  if (env.npm_execpath && path.basename(env.npm_execpath).toLowerCase() === 'npm-cli.js') candidates.push(env.npm_execpath);
  for (const directory of [path.dirname(execPath), ...(env.PATH || env.Path || '').split(path.delimiter).filter(Boolean)]) {
    candidates.push(path.join(directory, 'node_modules', 'npm', 'bin', 'npm-cli.js'));
    candidates.push(path.resolve(directory, '..', 'lib', 'node_modules', 'npm', 'bin', 'npm-cli.js'));
    // On Linux/macOS, npm is commonly a symlink into its package directory.
    try { candidates.push(fs.realpathSync(path.join(directory, 'npm'))); } catch { /* Try the next installation. */ }
  }
  return candidates.find(candidate => {
    try { return path.basename(candidate).toLowerCase() === 'npm-cli.js' && fs.statSync(candidate).isFile(); }
    catch { return false; }
  }) || null;
}

function childExit(result) {
  if (result && Number.isInteger(result.status)) return result.status;
  return result && result.signal === 'SIGINT' ? 130 : 1;
}

function runBootstrap({directory = __dirname, args = process.argv.slice(2), nodeVersion = process.versions.node,
  execPath = process.execPath, env = process.env, run = spawnSync, output = console,
  checkDependencies = dependenciesReady, locateNpm = findNpmCli} = {}) {
  if (Number(nodeVersion.split('.')[0]) < 22) {
    output.error('Нужен Node.js версии 22 или новее вместе с npm. Установи его с https://nodejs.org/ и снова открой Start-MidwaySync.cmd.');
    return 1;
  }
  try {
    const lock = fs.readFileSync(path.join(directory, 'package-lock.json'));
    const hash = crypto.createHash('sha256').update(lock).digest('hex');
    const stamp = path.join(directory, 'node_modules', STAMP);
    let installed = false;
    try { installed = fs.readFileSync(stamp, 'utf8') === hash && checkDependencies(directory); } catch { /* First or interrupted installation. */ }
    if (!installed) {
      const npmCli = locateNpm(execPath, env);
      if (!npmCli) {
        output.error('Не найден npm из комплекта Node.js. Установи Node.js 22 или новее с https://nodejs.org/ вместе с npm и повтори запуск.');
        return 1;
      }
      // Remove a stale success marker before npm replaces node_modules.
      try { fs.unlinkSync(stamp); } catch (error) { if (error.code !== 'ENOENT') throw error; }
      output.log('Устанавливаю зависимости Midway Sync. При следующем запуске этот шаг будет пропущен.');
      const installation = run(execPath, [npmCli, 'ci', '--ignore-scripts', '--no-fund', '--no-audit'], {cwd: directory, stdio: 'inherit', env});
      if (childExit(installation) !== 0 || !checkDependencies(directory)) {
        output.error('Не удалось установить зависимости. Проверь подключение к интернету и повтори запуск.');
        return childExit(installation) || 1;
      }
      fs.mkdirSync(path.dirname(stamp), {recursive: true});
      fs.writeFileSync(stamp, hash);
    }
    output.log('Закрой Dota и другие игры Steam перед синхронизацией.');
    const application = run(execPath, [path.join(directory, 'cli.cjs'), ...args], {cwd: directory, stdio: 'inherit', env});
    if (application && application.error) output.error('Не удалось запустить помощник: ' + application.error.message);
    return childExit(application);
  } catch (error) {
    output.error('Не удалось подготовить Midway Sync: ' + error.message);
    return 1;
  }
}

if (require.main === module) process.exitCode = runBootstrap();
module.exports = {runBootstrap, findNpmCli, dependenciesReady, STAMP};
