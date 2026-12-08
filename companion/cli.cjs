#!/usr/bin/env node
'use strict';
const fs = require('node:fs');
const path = require('node:path');
const {randomBytes} = require('node:crypto');
const {createInterface} = require('node:readline');
const {createBridge} = require('./server.cjs');
const {fetchProgress} = require('./steam-gc.cjs');
const {loadActionMap} = require('./schema.cjs');
const {buildSiteLink, openSiteLink} = require('./site-link.cjs');
async function main() {
  const args = process.argv.slice(2), options = {};
  for (let i = 0; i < args.length; i++) {
    if (args[i] === '--help') {
      console.log('Midway Sync: node cli.cjs [--out путь.json] [--vpk путь/pak01_dir.vpk | --eventdef путь.txt] [--port 57321] [--no-open]\nВход через QR Steam Guard. После входа сайт открывается автоматически. Enter открывает его снова.\n--no-open: показать ссылку без запуска браузера. Пароль, API-ключ и токены Steam на сайт не передаются.'); return;
    }
    if (args[i] === '--no-open') { options.noOpen = true; continue; }
    if (!['--out', '--vpk', '--eventdef', '--port'].includes(args[i]) || !args[i + 1]) throw Error('Неизвестный параметр. Используй --help.');
    options[args[i].slice(2)] = args[++i];
  }
  const port = Number(options.port || 57321);
  if (options.vpk && options.eventdef) throw Error('Выбери один источник: --vpk или --eventdef.');
  if (!Number.isInteger(port) || port < 1024 || port > 65535) throw Error('Некорректный порт.');
  const output = path.resolve(options.out || path.join(__dirname, 'private', 'midway-dota-snapshot.json'));
  const token = randomBytes(32).toString('hex');
  let refreshToken = null, phase = 'waiting_for_steam', session, running = null, input, opening = null, initialSyncPending = true;
  async function sync() {
    if (running) return running;
    running = (async () => {
      phase = refreshToken ? 'syncing' : 'waiting_for_steam';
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
    })().finally(() => { running = null; if (phase === 'syncing') phase = 'ready'; });
    return running;
  }
  const bridge = createBridge({token, sync, port, status: () => ({phase})});
  await new Promise((resolve, reject) => { bridge.server.once('error', reject); bridge.server.listen(port, '127.0.0.1', resolve); });
  console.log('\nMidway Sync работает на http://127.0.0.1:' + port);
  console.log('После подтверждения Steam сайт откроется сам. Если браузер попросит, нажми «Подключить помощник» и разреши связь.');
  console.log('\nЗакрой Dota и другие игры Steam. Отсканируй QR приложением Steam Guard и проверь имя устройства «Midway Helper — local sync».');
  function openWebsite() {
    if (opening) return opening;
    if (!refreshToken) {
      console.log(phase === 'login_expired' || phase === 'login_error' ? 'Перезапусти помощник для нового QR-кода Steam.' : 'Сначала подтверди QR-код в Steam Guard.');
      return Promise.resolve();
    }
    if (initialSyncPending) {
      console.log('Получаю первый снимок. Сайт откроется автоматически после ответа Dota.');
      return Promise.resolve();
    }
    const url = buildSiteLink(bridge.makePairingCode(), bridge.server.address().port);
    opening = (async () => {
      if (options.noOpen) console.log('\nОткрой ссылку в браузере (действует 2 минуты, один раз):\n' + url);
      else {
        console.log('\nОткрываю сайт и подключаю помощник…');
        try { await openSiteLink(url); }
        catch { console.log('Браузер не открылся автоматически. Открой эту ссылку в течение 2 минут:\n' + url); }
      }
      console.log('Оставь это окно открытым. Enter — открыть сайт заново; Ctrl+C — завершить работу.');
      console.log('Резервный код подключения (обычно не нужен):\n' + token);
    })().finally(() => { opening = null; });
    return opening;
  }
  const {LoginSession, EAuthTokenPlatformType} = require('steam-session');
  session = new LoginSession(EAuthTokenPlatformType.SteamClient, {machineFriendlyName: 'Midway Helper — local sync'});
  session.loginTimeout = 120000;
  session.on('authenticated', async () => {
    if (refreshToken) return;
    refreshToken = session.refreshToken;
    session.cancelLoginAttempt();
    phase = 'ready';
    console.log('Steam подтвердил вход. Получаю прогресс Dota…');
    try { await sync(); } catch (error) { console.error(error.publicMessage === true ? error.message : 'Не удалось получить прогресс. Повтори синхронизацию с сайта.'); }
    initialSyncPending = false;
    await openWebsite();
  });
  session.on('timeout', () => { phase = 'login_expired'; console.error('QR истёк. Перезапусти помощник для нового кода.'); });
  session.on('error', () => { phase = 'login_error'; console.error('Ошибка входа Steam. Перезапусти помощник.'); });
  const shutdown = () => { refreshToken = null; input?.close(); session?.cancelLoginAttempt(); bridge.server.close(); process.exit(0); };
  process.once('SIGINT', shutdown); process.once('SIGTERM', shutdown);
  if (process.stdin.isTTY) {
    input = createInterface({input: process.stdin, output: process.stdout});
    input.on('line', () => { void openWebsite(); });
    input.once('SIGINT', shutdown);
  }
  try {
    const result = await session.startWithQR();
    require('qrcode-terminal').generate(result.qrChallengeUrl, {small: true});
  } catch {
    phase = 'login_error'; input?.close(); session.cancelLoginAttempt(); bridge.server.close();
    throw Error('Steam не создал QR-код. Проверь подключение и повтори запуск.');
  }
}
if (require.main === module) main().catch(error => { console.error(error.code === 'EADDRINUSE' ? 'Порт уже занят. Закрой предыдущий Midway Sync или укажи --port.' : 'Запуск не удался: ' + (error.message || 'неизвестная ошибка')); process.exitCode = 1; });
