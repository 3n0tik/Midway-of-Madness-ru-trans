'use strict';
const test = require('node:test');
const assert = require('node:assert/strict');
const http = require('node:http');
const {createBridge, PAIRING_TTL_MS} = require('./server.cjs');
const token = 'a'.repeat(64), auth = {Authorization: 'Bearer ' + token};
test('loopback bridge requires pairing, checks origin/host, and retains last successful snapshot', async t => {
  let shouldFail = false, calls = 0;
  const snapshot = {schema: 1, test: 'only confirmed response'};
  const bridge = createBridge({token, sync: async () => { calls++; if (shouldFail) throw Error('private secret'); return snapshot; }});
  await new Promise(resolve => bridge.server.listen(0, '127.0.0.1', resolve));
  t.after(() => bridge.server.close());
  const url = 'http://127.0.0.1:' + bridge.server.address().port;
  assert.equal((await fetch(url + '/snapshot')).status, 401);
  assert.equal((await fetch(url + '/snapshot?token=' + token)).status, 401);
  assert.equal((await fetch(url + '/sync', {method: 'POST', headers: {...auth, Origin: 'https://evil.example'}})).status, 403);
  // Node's fetch normalizes Host. Use the raw HTTP client to exercise rebinding.
  const badHostStatus = await new Promise((resolve, reject) => {
    const request = http.request(url + '/sync', {method: 'POST', headers: {...auth, Host: 'attacker.example'}}, response => { response.resume(); resolve(response.statusCode); });
    request.on('error', reject); request.end();
  });
  assert.equal(badHostStatus, 403);
  assert.equal(calls, 0);
  const allowed = await fetch(url + '/sync', {method: 'POST', headers: {...auth, Origin: 'https://3n0tik.github.io'}});
  assert.equal(allowed.status, 200); assert.deepEqual(await allowed.json(), snapshot);
  assert.equal(allowed.headers.get('access-control-allow-origin'), 'https://3n0tik.github.io');
  shouldFail = true;
  const failed = await fetch(url + '/sync', {method: 'POST', headers: auth});
  assert.equal(failed.status, 503); assert.ok(!(await failed.text()).includes('private secret'));
  assert.deepEqual(await (await fetch(url + '/snapshot', {headers: auth})).json(), snapshot);
  const preflight = await fetch(url + '/sync', {method: 'OPTIONS', headers: {Origin: 'https://3n0tik.github.io', 'Access-Control-Request-Method': 'POST'}});
  assert.equal(preflight.status, 204);
  assert.equal(preflight.headers.get('access-control-allow-private-network'), 'true');
});

test('only one synchronization runs when requests arrive together', async t => {
  let release, calls = 0;
  const bridge = createBridge({token, sync: async () => { calls++; await new Promise(resolve => { release = resolve; }); return {schema: 1}; }});
  await new Promise(resolve => bridge.server.listen(0, '127.0.0.1', resolve));
  t.after(() => bridge.server.close());
  const url = 'http://127.0.0.1:' + bridge.server.address().port;
  const first = fetch(url + '/sync', {method: 'POST', headers: auth});
  await new Promise(resolve => {
    const timer = setInterval(() => { if (release) { clearInterval(timer); resolve(); } }, 1);
  });
  const second = await fetch(url + '/sync', {method: 'POST', headers: auth});
  assert.equal(second.status, 409); assert.equal(calls, 1);
  release(); assert.equal((await first).status, 200);
});

const pairHeaders = {Origin: 'https://3n0tik.github.io', 'Content-Type': 'application/json'};
async function pairingServer(t, extra = {}) {
  const bridge = createBridge({token, sync: async () => ({schema: 1}), ...extra});
  await new Promise(resolve => bridge.server.listen(0, '127.0.0.1', resolve));
  t.after(() => bridge.server.close());
  const url = 'http://127.0.0.1:' + bridge.server.address().port;
  const pair = (code, headers = pairHeaders) => fetch(url + '/pair', {method: 'POST', headers, body: JSON.stringify({code})});
  return {bridge, url, pair};
}

test('one-use pairing works only for an allowed origin and preserves protected routes', async t => {
  const {bridge, url, pair} = await pairingServer(t);
  const code = bridge.makePairingCode();
  assert.match(code, /^[a-f0-9]{64}$/); assert.notEqual(code, token);
  assert.equal((await pair(code, {'Content-Type': 'application/json'})).status, 403);
  for (const Origin of ['null', 'https://evil.example', 'https://3n0tik.github.io.evil.example']) {
    assert.equal((await pair(code, {...pairHeaders, Origin})).status, 403);
  }
  assert.equal((await pair('0'.repeat(64))).status, 401);
  assert.equal((await fetch(url + '/pair?code=' + code, {method: 'POST', headers: pairHeaders})).status, 401);
  assert.equal((await fetch(url + '/pair', {headers: auth})).status, 404);
  assert.equal((await fetch(url + '/snapshot', {headers: {Authorization: 'Bearer ' + code}})).status, 401);
  const response = await pair(code);
  assert.equal(response.status, 200);
  assert.equal(response.headers.get('cache-control'), 'no-store');
  assert.equal(response.headers.get('access-control-allow-origin'), pairHeaders.Origin);
  assert.deepEqual(await response.json(), {service: 'midway-local-sync', schema: 1, token});
  assert.equal((await pair(code)).status, 401);
  assert.equal((await fetch(url + '/status')).status, 401);
  assert.equal((await fetch(url + '/status', {headers: auth})).status, 200);
});

test('new links replace old links and expire exactly after two minutes', async t => {
  let time = 1700000000000;
  const {bridge, pair} = await pairingServer(t, {now: () => time});
  const first = bridge.makePairingCode(), second = bridge.makePairingCode();
  assert.notEqual(first, second);
  assert.equal((await pair(first)).status, 401);
  time += PAIRING_TTL_MS - 1;
  assert.equal((await pair(second)).status, 200);
  const expired = bridge.makePairingCode();
  time += PAIRING_TTL_MS;
  const response = await pair(expired);
  assert.equal(response.status, 401);
  assert.equal((await response.json()).error, 'PAIRING_EXPIRED');
  assert.equal((await pair(bridge.makePairingCode(), {...pairHeaders, Origin: 'http://localhost:8000'})).status, 200);
});

test('concurrent exchanges consume a pairing link only once', async t => {
  const {bridge, pair} = await pairingServer(t);
  const code = bridge.makePairingCode();
  const responses = await Promise.all([pair(code), pair(code), pair(code)]);
  assert.deepEqual(responses.map(r => r.status).sort(), [200, 401, 401]);
});

test('pairing rejects wrong hosts and bounded or malformed bodies without burning the code', async t => {
  const {bridge, url, pair} = await pairingServer(t);
  const code = bridge.makePairingCode();
  const badHostStatus = await new Promise((resolve, reject) => {
    const request = http.request(url + '/pair', {method: 'POST', headers: {...pairHeaders, Host: 'attacker.example'}}, response => { response.resume(); resolve(response.statusCode); });
    request.on('error', reject); request.end(JSON.stringify({code}));
  });
  assert.equal(badHostStatus, 403);
  assert.equal((await pair(code, {Origin: pairHeaders.Origin, 'Content-Type': 'text/plain'})).status, 415);
  for (const body of ['{', 'null', '[]', '{}', JSON.stringify({code, extra: true})]) {
    assert.equal((await fetch(url + '/pair', {method: 'POST', headers: pairHeaders, body})).status, 400);
  }
  assert.equal((await fetch(url + '/pair', {method: 'POST', headers: pairHeaders, body: 'x'.repeat(1025)})).status, 413);
  const chunkedStatus = await new Promise((resolve, reject) => {
    const request = http.request(url + '/pair', {method: 'POST', headers: {...pairHeaders, 'Transfer-Encoding': 'chunked'}}, response => { response.resume(); resolve(response.statusCode); });
    request.on('error', reject); request.write('x'.repeat(700)); request.end('y'.repeat(700));
  });
  assert.equal(chunkedStatus, 413);
  assert.equal((await pair(code)).status, 200);
});
