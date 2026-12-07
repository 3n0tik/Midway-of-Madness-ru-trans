'use strict';
const test = require('node:test');
const assert = require('node:assert/strict');
const {varint, intField, decodeStats, decodeEventPoints} = require('./protocol.cjs');
const {buildSnapshot} = require('./snapshot.cjs');
const {requestEventPoints} = require('./protocol.cjs');
const {clientHello} = require('./protocol.cjs');
const wireFixtures = require('./fixtures/protocol-wire.json');

test('wire bytes generated from the original Valve protobuf definitions decode independently', () => {
  assert.equal(clientHello().toString('hex'), wireFixtures.clientHello.hex);
  assert.equal(wireFixtures.clientHello.hex, '186820003801');
  assert.equal(requestEventPoints(123).toString('hex'), wireFixtures.requestEventPoints.hex);
  assert.deepEqual(decodeEventPoints(Buffer.from(wireFixtures.eventPoints.hex, 'hex'), 123), wireFixtures.eventPoints.expectedActions);
  assert.deepEqual(decodeStats(Buffer.from(wireFixtures.stats.hex, 'hex')), {
    statValues: wireFixtures.stats.statValues,
    souvenirIds: wireFixtures.stats.souvenirIds,
    antiqueIds: wireFixtures.stats.antiqueIds
  });
});
const block = (field, body) => Buffer.concat([varint(BigInt(field) << 3n | 2n), varint(body.length), body]);
const statsBody = (packed = false) => Buffer.concat([
  intField(1, 1),
  packed ? block(2, Buffer.concat([varint('18446744073709551615'), ...Array.from({length: 10}, (_, i) => varint(i))])) : Buffer.concat([intField(2, '18446744073709551615'), ...Array.from({length: 10}, (_, i) => intField(2, i))]),
  intField(3, 12437), intField(4, 940)
]);
test('packed and unpacked uint64 retain full precision and real item IDs map correctly', () => {
  for (const packed of [false, true]) {
    const raw = decodeStats(statsBody(packed));
    assert.equal(raw.statValues[0], '18446744073709551615');
    const snapshot = buildSnapshot(raw, null, 123);
    assert.equal(snapshot.stats.gamesPlayed, '18446744073709551615');
    assert.deepEqual(snapshot.souvenirs, ['dota_tooltip_ability_item_dark_carnival_relic_whirlwind_rig']);
    assert.deepEqual(snapshot.relics, ['Wand of the Brine']);
    assert.equal(snapshot.coverage.heroes, false);
    assert.deepEqual(snapshot.heroChecks, {});
  }
});
test('invalid, denied, truncated and oversized counters cannot become a snapshot', () => {
  assert.throws(() => decodeStats(Buffer.from([0x08, 3])), /rejected/);
  assert.throws(() => decodeStats(Buffer.from([0x08, 1, 0x10, 0x80])), /Truncated/);
  assert.throws(() => decodeStats(Buffer.from([0x08, 1])), /incomplete/);
  assert.throws(() => decodeStats(Buffer.concat([Buffer.from([0x08, 1, 0x10]), Buffer.alloc(10, 0xff)])), /too long/);
});
const eventBody = (accountId = 123, eventId = 54) => Buffer.concat([
  intField(1, 1), block(2, Buffer.concat([intField(1, accountId), intField(2, eventId), block(7, intField(1, 6789))]))
]);
test('event response is bound to the authenticated account and event', () => {
  assert.deepEqual(decodeEventPoints(eventBody(), 123), {6789: 1});
  assert.throws(() => decodeEventPoints(eventBody(124), 123), /mismatch/);
  assert.throws(() => decodeEventPoints(eventBody(123, 53), 123), /mismatch/);
});
test('explicit A3 action supplies a checkpoint, never an invented maximum difficulty', () => {
  const actionMap = {schema: 1, eventId: 54, actions: {dark_carnival_ach_beat_a3_hero_axe: 6789}};
  const snapshot = buildSnapshot(null, {6789: 1}, 123, actionMap);
  assert.deepEqual(snapshot.heroChecks.axe, [{ascension: 2, completed: true}]);
  assert.equal(snapshot.heroChecks.lina, undefined);
  assert.equal(snapshot.coverage.heroes, false);
  assert.deepEqual(buildSnapshot(null, {}, 123, actionMap).heroChecks.axe, [{ascension: 2, completed: false}]);
});
test('unknown collection IDs suppress full coverage instead of creating false missing entries', () => {
  const raw = decodeStats(statsBody()); raw.souvenirIds.push(999999);
  const snapshot = buildSnapshot(raw, null, 123);
  assert.equal(snapshot.coverage.souvenirs, false);
  assert.equal(snapshot.coverage.relics, true);
  assert.equal(snapshot.souvenirs.length, 1);
});
