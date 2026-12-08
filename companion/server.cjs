'use strict';
const http = require('node:http');
const {timingSafeEqual, randomBytes} = require('node:crypto');
const SITE_ORIGIN = 'https://3n0tik.github.io';
const PAIRING_TTL_MS = 120000;
function allowedOrigin(origin) {
  if (!origin) return true;
  if (origin === SITE_ORIGIN) return true;
  try { const u = new URL(origin); return u.protocol === 'http:' && ['localhost', '127.0.0.1'].includes(u.hostname) && u.origin === origin; }
  catch { return false; }
}
function createBridge({token, sync, status = () => ({}), port = 57321, now = Date.now}) {
  if (typeof token !== 'string' || !/^[a-f0-9]{64}$/.test(token)) throw Error('A random 256-bit pairing token is required');
  let latest = null, busy = false, pairing = null;
  const expected = Buffer.from('Bearer ' + token);
  const makePairingCode = () => {
    const code = randomBytes(32).toString('hex');
    pairing = {code: Buffer.from(code), expiresAt: now() + PAIRING_TTL_MS};
    return code;
  };
  const server = http.createServer(async (req, res) => {
    res.setHeader('Cache-Control', 'no-store');
    res.setHeader('X-Content-Type-Options', 'nosniff');
    const answer = (code, value) => { res.writeHead(code, {'Content-Type': 'application/json; charset=utf-8'}); res.end(JSON.stringify(value)); };
    const host = req.headers.host, actualPort = server.address()?.port || port;
    if (![ '127.0.0.1:' + actualPort, 'localhost:' + actualPort ].includes(host) || !allowedOrigin(req.headers.origin)) {
      return answer(403, {error: 'ORIGIN', message: 'Источник запроса не разрешён.'});
    }
    if (req.headers.origin) {
      res.setHeader('Access-Control-Allow-Origin', req.headers.origin);
      res.setHeader('Vary', 'Origin');
    }
    if (req.method === 'OPTIONS') {
      res.setHeader('Access-Control-Allow-Methods', 'GET, POST, OPTIONS');
      res.setHeader('Access-Control-Allow-Headers', 'Authorization, Content-Type');
      res.setHeader('Access-Control-Allow-Private-Network', 'true');
      res.writeHead(204); return res.end();
    }
    if (req.url === '/pair' && req.method === 'POST') {
      // The short-lived code is a separate, one-use credential. It never grants
      // access to Steam and never replaces Bearer auth on the progress routes.
      if (!req.headers.origin) return answer(403, {error: 'ORIGIN', message: 'Открой сайт по ссылке из помощника.'});
      if ((req.headers['content-type'] || '').split(';')[0].trim().toLowerCase() !== 'application/json') {
        return answer(415, {error: 'CONTENT_TYPE'});
      }
      if (Number(req.headers['content-length'] || 0) > 1024) return answer(413, {error: 'TOO_LARGE'});
      const chunks = []; let bytes = 0;
      try {
        for await (const chunk of req) {
          bytes += chunk.length;
          if (bytes > 1024) return answer(413, {error: 'TOO_LARGE'});
          chunks.push(chunk);
        }
      } catch { return answer(400, {error: 'REQUEST'}); }
      let body;
      try { body = JSON.parse(Buffer.concat(chunks).toString('utf8')); }
      catch { return answer(400, {error: 'REQUEST'}); }
      if (!body || typeof body !== 'object' || Array.isArray(body) || Object.keys(body).length !== 1 || typeof body.code !== 'string' || !/^[a-f0-9]{64}$/.test(body.code)) {
        return answer(400, {error: 'REQUEST'});
      }
      if (pairing && now() >= pairing.expiresAt) pairing = null;
      if (!pairing || !timingSafeEqual(Buffer.from(body.code), pairing.code)) {
        return answer(401, {error: 'PAIRING_EXPIRED', message: 'Ссылка уже использована или устарела. Нажми Enter в окне помощника, чтобы открыть новую.'});
      }
      // No await between checking and consuming: concurrent requests cannot
      // exchange the same code twice.
      pairing = null;
      return answer(200, {service: 'midway-local-sync', schema: 1, token});
    }
    const supplied = Buffer.from(req.headers.authorization || '');
    if (supplied.length !== expected.length || !timingSafeEqual(supplied, expected)) {
      return answer(401, {error: 'PAIRING_REQUIRED', message: 'Нажми Enter в окне помощника, чтобы подключить сайт, или введи резервный код.'});
    }
    if (req.url === '/status' && req.method === 'GET') return answer(200, {service: 'midway-local-sync', schema: 1, busy, hasSnapshot: Boolean(latest), ...status()});
    if (req.url === '/snapshot' && req.method === 'GET') return latest ? answer(200, latest) : answer(404, {error: 'NO_SNAPSHOT', message: 'Снимок ещё не получен.'});
    if (req.url !== '/sync' || req.method !== 'POST') return answer(404, {error: 'NOT_FOUND'});
    if (busy) return answer(409, {error: 'BUSY', message: 'Синхронизация уже идёт.'});
    if (Number(req.headers['content-length'] || 0) > 1024) return answer(413, {error: 'TOO_LARGE'});
    let bytes = 0;
    try {
      for await (const chunk of req) { bytes += chunk.length; if (bytes > 1024) return answer(413, {error: 'TOO_LARGE'}); }
    } catch { return answer(400, {error: 'REQUEST'}); }
    // Two request bodies can finish between awaits. Recheck before taking the lock.
    if (busy) return answer(409, {error: 'BUSY', message: 'Синхронизация уже идёт.'});
    busy = true;
    try { latest = await sync(); answer(200, latest); }
    catch (error) {
      const safe = error.publicMessage === true && /^[A-Z_]{1,40}$/.test(error.code || '');
      answer(503, {error: safe ? error.code : 'SYNC_FAILED', message: safe ? error.message : 'Не удалось получить прогресс. Предыдущий снимок сохранён.'});
    }
    finally { busy = false; }
  });
  server.requestTimeout = 80000;
  server.headersTimeout = 10000;
  server.once('close', () => { pairing = null; });
  return {server, makePairingCode, setSnapshot(value) { latest = value; }, getSnapshot() { return latest; }};
}
module.exports = {createBridge, allowedOrigin, PAIRING_TTL_MS};
