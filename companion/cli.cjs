#!/usr/bin/env node
'use strict';
const fs = require('node:fs');
const path = require('node:path');
const {randomBytes} = require('node:crypto');
const {createBridge} = require('./server.cjs');
const {fetchProgress} = require('./steam-gc.cjs');
const {loadActionMap} = require('./schema.cjs');
async function main() {
  const args = process.argv.slice(2), options = {};
  for (let i = 0; i < args.length; i++) {
    if (args[i] === '--help') {
      console.log('Midway Sync: node cli.cjs [--out путь.json] [--vpk путь/pak01_dir.vpk | --eventdef путь.txt] [--port 57321]\nВход через QR Steam Guard. Пароль, API-ключ и токены на сайт не передаются.'); return;
    }
    if (!['--out', '--vpk', '--eventdef', '--port'].includes(args[i]) || !args[i + 1]) throw Error('Неизвестный параметр. Используй --help.');
    options[args[i].slice(2)] = args[++i];
  }
  const port = Number(options.port || 57321);
  if (options.vpk && options.eventdef) throw Error('Выбери один источник: --vpk или --eventdef.');
  if (!Number.isInteger(port) || port < 1024 || port > 65535) throw Error('Некорректный порт.');
  const output = path.resolve(options.out || path.join(__dirname, 'private', 'midway-dota-snapshot.json'));
  const token = randomBytes(32).toString('hex');
  let refreshToken = null, phase = 'waiting_for_steam', session, running = null;
  async function sync() {
    if (running) return running;
    running = (async () => {
      phase = refreshToken ? 'syncing' : 'waiting_for_steam';
      try {
        if (!refreshToken) throw Object.assign(new Error('Сначала подтверди вход в Steam на своём компьютере.'), {code: 'LOGIN_REQUIRED', publicMessage: true});
        // Re-read each time: an actual local schema change must not be hidden by
        // silently falling back to an older bundled action map.
        const mapping = loadActionMap({vpk: options.vpk, eventdef: options.eventdef});
        console.log(mapping.note);
        const snapshot = await fetchProgress({refreshToken, actionMap: mapping.actionMap});
        snapshot.notes.push(mapping.note);
        fs.mkdirSync(path.dirname(output), {recursive: true, mode: 0o700});
        const temporary = output + '.' + randomBytes(8).toString('hex') + '.tmp';
        fs.writeFileSync(temporary, JSON.stringify(snapshot, null, 2) + '\n', {mode: 0o600, flag: 'wx'});
        fs.renameSync(temporary, output);
        phase = 'ready';
        bridge.setSnapshot(snapshot);
        console.log('Прогресс обновлён. Резервный файл: ' + output);
        return snapshot;
      } finally { running = null; if (phase === 'syncing') phase = 'ready'; }
    })();
    return running;
  }
  const bridge = createBridge({token, sync, port, status: () => ({phase})});
  await new Promise((resolve, reject) => { bridge.server.once('error', reject); bridge.server.listen(port, '127.0.0.1', resolve); });
  console.log('\nMidway Sync работает на http://127.0.0.1:' + port);
  console.log('Код подключения (скопируй в раздел «Прогресс → Синхронизация»):\n' + token);
  console.log('\nЗакрой Dota и другие игры Steam. Отсканируй QR приложением Steam Guard и проверь имя устройства «Midway Helper — local sync».');
  const {LoginSession, EAuthTokenPlatformType} = require('steam-session');
  session = new LoginSession(EAuthTokenPlatformType.SteamClient, {machineFriendlyName: 'Midway Helper — local sync'});
  session.loginTimeout = 120000;
  session.on('authenticated', async () => {
    refreshToken = session.refreshToken;
    session.cancelLoginAttempt();
    phase = 'ready';
    console.log('Steam подтвердил вход. Получаю прогресс Dota…');
    try { await sync(); } catch (error) { console.error(error.code ? error.message : 'Не удалось получить прогресс. Повтори синхронизацию с сайта.'); }
  });
  session.on('timeout', () => { phase = 'login_expired'; console.error('QR истёк. Перезапусти помощник для нового кода.'); });
  session.on('error', () => { phase = 'login_error'; console.error('Ошибка входа Steam. Перезапусти помощник.'); });
  const shutdown = () => { refreshToken = null; session?.cancelLoginAttempt(); bridge.server.close(); process.exit(0); };
  process.once('SIGINT', shutdown); process.once('SIGTERM', shutdown);
  try {
    const result = await session.startWithQR();
    require('qrcode-terminal').generate(result.qrChallengeUrl, {small: true});
  } catch {
    phase = 'login_error'; session.cancelLoginAttempt(); bridge.server.close();
    throw Error('Steam не создал QR-код. Проверь подключение и повтори запуск.');
  }
}
if (require.main === module) main().catch(error => { console.error(error.code === 'EADDRINUSE' ? 'Порт уже занят. Закрой предыдущий Midway Sync или укажи --port.' : 'Запуск не удался: ' + (error.message || 'неизвестная ошибка')); process.exitCode = 1; });
