'use strict';
const {decodeStats, decodeEventPoints, requestEventPoints, clientHello} = require('./protocol.cjs');
const {buildSnapshot} = require('./snapshot.cjs');
const {randomInt} = require('node:crypto');
const APP = 570;
const READ_ONLY_MESSAGES = new Set([4006, 9143, 15000]);
function safeError(code, message) { return Object.assign(new Error(message), {code, publicMessage: true}); }
function fetchProgress({refreshToken, actionMap = null, SteamUserCtor, timeoutMs = 60000, settleMs = 1500}) {
  if (!refreshToken) return Promise.reject(safeError('LOGIN_REQUIRED', 'Сначала подтверди вход в Steam на своём компьютере.'));
  const SteamUser = SteamUserCtor || require('steam-user');
  const user = new SteamUser({dataDirectory: null, autoRelogin: false, renewRefreshTokens: false, enablePicsCache: false});
  return new Promise((resolve, reject) => {
    let finished = false, started = false, launched = false, blocked = false;
    const timers = new Set(), pending = new Set();
    const later = (fn, ms, repeat = false) => {
      const timer = repeat ? setInterval(fn, ms) : setTimeout(fn, ms);
      timers.add(timer); return timer;
    };
    function finish(error, value) {
      if (finished) return; finished = true;
      for (const timer of timers) { clearTimeout(timer); clearInterval(timer); }
      for (const cleanup of pending) cleanup();
      try { if (launched) user.gamesPlayed([], false); } catch { /* The connection may already be gone. */ }
      try { user.logOff(); } catch { /* Still settle the caller after a transport failure. */ }
      if (error) reject(error); else resolve(value);
    }
    function send(type, body, callback) {
      if (!READ_ONLY_MESSAGES.has(type)) throw safeError('PROTOCOL', 'Запись в игровой аккаунт не поддерживается.');
      user.sendToGC(APP, type, {}, body, callback);
    }
    function request(type, expectedType, body) {
      return new Promise((ok, fail) => {
        let completed = false;
        const timer = setTimeout(() => done(safeError('GC_TIMEOUT', 'Dota не ответила на запрос. Попробуй позже.')), Math.min(timeoutMs, 20000));
        const cleanup = () => { clearTimeout(timer); user.off('receivedFromGC', onResponse); pending.delete(cleanup); };
        const done = (error, payload) => {
          if (completed) return; completed = true; cleanup();
          if (error) fail(error); else ok(payload);
        };
        const onResponse = (app, message, payload) => {
          if (app === APP && message === expectedType) done(null, payload);
        };
        pending.add(cleanup);
        user.on('receivedFromGC', onResponse);
        send(type, body, (app, message, payload) => {
          if (app !== APP || message !== expectedType) return done(safeError('PROTOCOL', 'Неожиданный ответ Dota.'));
          done(null, payload);
        });
      });
    }
    user.on('error', () => finish(safeError('STEAM_ERROR', 'Не удалось подключиться к Steam. Повтори вход в локальном помощнике.')));
    user.on('disconnected', () => finish(safeError('STEAM_DISCONNECTED', 'Соединение со Steam прервано.')));
    user.on('playingState', isBlocked => {
      blocked = isBlocked;
      if (isBlocked) finish(safeError('GAME_RUNNING', 'Закрой Dota и другие запущенные игры Steam перед синхронизацией. Текущая игра не прерывалась.'));
    });
    user.on('loggedOn', () => {
      // Steam reports another playing session just after logon. Never force it out.
      later(() => {
        if (finished || blocked || user.playingState?.blocked) return;
        launched = true;
        user.gamesPlayed([APP], false);
        const hello = () => {
          if (finished || started) return;
          try { send(4006, clientHello()); }
          catch { finish(safeError('STEAM_DISCONNECTED', 'Соединение со Steam прервано.')); }
        };
        later(hello, 1000);
        later(hello, 6000, true);
      }, settleMs);
    });
    user.on('receivedFromGC', async (app, message) => {
      if (finished || started || app !== APP || message !== 4004) return;
      started = true;
      try {
        const accountId = user.steamID?.accountid;
        if (!Number.isInteger(accountId) || accountId < 1) throw safeError('ACCOUNT', 'Steam не вернул идентификатор аккаунта.');
        const responses = await Promise.allSettled([
          request(9143, 9144, Buffer.alloc(0)).then(decodeStats),
          request(15000, 15001, requestEventPoints(accountId)).then(data => decodeEventPoints(data, accountId))
        ]);
        if (finished) return;
        if (responses.every(r => r.status === 'rejected')) throw safeError('GC_UNAVAILABLE', 'Dota не вернула прогресс события. Повтори после восстановления координатора.');
        const value = buildSnapshot(responses[0].status === 'fulfilled' ? responses[0].value : null,
          responses[1].status === 'fulfilled' ? responses[1].value : null, accountId, actionMap);
        if (!Object.values(value.coverage).some(Boolean) && !Object.keys(value.stats).length && !Object.keys(value.heroChecks).length) {
          throw safeError('GC_EMPTY', 'Не получено распознанных данных прогресса. Предыдущий снимок сохранён.');
        }
        finish(null, value);
      } catch (error) {
        finish(error.code ? error : safeError('PROTOCOL', 'Формат данных Dota изменился. Предыдущий снимок сохранён.'));
      }
    });
    later(() => finish(safeError('GC_TIMEOUT', 'Steam или Dota не ответили вовремя. Повтори синхронизацию.')), timeoutMs);
    // Steam replaces a same-IP session with the same logonID. Avoid the library's
    // default zero so this helper does not collide with another local tool.
    try { user.logOn({refreshToken, logonID: randomInt(1, 0x100000000), machineName: 'Midway Helper - local sync'}); }
    catch { finish(safeError('STEAM_ERROR', 'Не удалось войти в Steam.')); }
  });
}
module.exports = {fetchProgress, READ_ONLY_MESSAGES};
