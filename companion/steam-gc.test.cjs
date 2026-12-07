'use strict';
const test = require('node:test');
const assert = require('node:assert/strict');
const {EventEmitter} = require('node:events');
const {fetchProgress, READ_ONLY_MESSAGES} = require('./steam-gc.cjs');
const {varint, intField} = require('./protocol.cjs');
const block = (field, body) => Buffer.concat([varint(BigInt(field) << 3n | 2n), varint(body.length), body]);
test('active Steam game is never displaced and no GC message is sent', async () => {
  let instance;
  class SteamMock extends EventEmitter {
    constructor(options) { super(); instance = this; this.options = options; this.calls = []; }
    logOn(options) {
      assert.ok(Number.isInteger(options.logonID) && options.logonID > 0 && options.logonID <= 0xffffffff);
      assert.equal(options.machineName, 'Midway Helper - local sync');
      queueMicrotask(() => { this.emit('loggedOn'); this.emit('playingState', true, 570); });
    }
    logOff() { this.closed = true; }
    gamesPlayed(...args) { this.calls.push(args); }
    sendToGC() { throw Error('must not send'); }
  }
  await assert.rejects(fetchProgress({refreshToken: 'local-only', SteamUserCtor: SteamMock, timeoutMs: 200, settleMs: 10}), {code: 'GAME_RUNNING'});
  assert.deepEqual(instance.calls, []); assert.equal(instance.closed, true); assert.equal(instance.options.dataDirectory, null);
});
test('mock GC success requests only read-only IDs and exits its game session', async () => {
  let instance;
  class SteamMock extends EventEmitter {
    constructor() { super(); instance = this; this.steamID = {accountid: 123}; this.games = []; this.messages = []; }
    logOn() { queueMicrotask(() => this.emit('loggedOn')); }
    logOff() { this.closed = true; }
    gamesPlayed(apps, force) { this.games.push([apps, force]); }
    sendToGC(app, id, header, payload, callback) {
      assert.equal(app, 570); assert.ok(READ_ONLY_MESSAGES.has(id)); this.messages.push(id);
      if (id === 4006) {
        assert.equal(payload.toString('hex'), '186820003801');
        queueMicrotask(() => this.emit('receivedFromGC', 570, 4004, Buffer.alloc(0)));
      }
      if (id === 9143) queueMicrotask(() => callback(app, 9144, Buffer.concat([intField(1, 1), ...Array.from({length: 11}, (_, i) => intField(2, i))])));
      if (id === 15000) queueMicrotask(() => callback(app, 15001, Buffer.concat([intField(1, 1), block(2, Buffer.concat([intField(1, 123), intField(2, 54)]))])));
    }
  }
  const snapshot = await fetchProgress({refreshToken: 'local-only', SteamUserCtor: SteamMock, timeoutMs: 2000, settleMs: 0});
  assert.equal(snapshot.accountId, '123'); assert.equal(snapshot.stats.gold, '10');
  assert.deepEqual(instance.messages, [4006, 9143, 15000]);
  assert.deepEqual(instance.games, [[[570], false], [[], false]]); assert.equal(instance.closed, true);
});
