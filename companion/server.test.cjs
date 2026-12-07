'use strict';
const test = require('node:test');
const assert = require('node:assert/strict');
const http = require('node:http');
const {createBridge} = require('./server.cjs');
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
