'use strict';
const test = require('node:test');
const assert = require('node:assert/strict');
const {loadActionMap, validMap} = require('./schema.cjs');
const {buildSnapshot} = require('./snapshot.cjs');
const facts = require('./game-facts.json');
const bundled = require('./event-actions.json');
const {roster} = require('../web/pick-model.js');

test('verified event map covers all current heroes and achievements without inventing future checkpoints', () => {
  assert.ok(validMap(bundled));
  assert.deepEqual(facts.heroes.filter(h => h.active).map(h => h.id).sort(), roster.map(h => h.id).sort());
  assert.equal(Object.keys(bundled.actions).filter(k => k.startsWith('dark_carnival_ach_beat_a3_hero_')).length, 21);
  const completed = {[bundled.actions.dark_carnival_ach_beat_a3_hero_axe]: 1,
    [bundled.actions.dark_carnival_hero_unlock_axe]: 1,
    [bundled.actions.dark_carnival_ach_play_the_mode_unlock]: 1};
  const snapshot = buildSnapshot(null, completed, 123, bundled);
  assert.equal(snapshot.coverage.heroes, true);
  assert.equal(snapshot.coverage.achievements, true);
  assert.equal(snapshot.coverage.unlocked, true);
  assert.deepEqual(snapshot.heroChecks.axe, [{ascension: 2, completed: true}]);
  assert.deepEqual(snapshot.heroChecks.largo, [{ascension: 2, completed: false}]);
  assert.deepEqual(snapshot.heroChecks.invoker, [{ascension: 2, completed: false}]);
  assert.equal(snapshot.heroChecks.ursa, undefined);
  assert.deepEqual(snapshot.achievements, ['first-game']);
  assert.deepEqual(snapshot.unlocked, ['axe']);
  assert.ok(snapshot.notes.some(n => n.includes(bundled.sha256)));
});

test('unavailable local files can use verified map; malformed local data cannot', () => {
  const absent = loadActionMap({run: () => ({status: 1})});
  assert.equal(absent.actionMap.loadedFrom, 'bundled');
  const changed = loadActionMap({run: () => ({status: 2, stderr: 'changed schema'})});
  assert.equal(changed.actionMap, null);
  assert.equal(loadActionMap({run: () => ({status: 0, stdout: '{}'})}).actionMap, null);
  assert.equal(loadActionMap({eventdef: 'chosen.txt', run: () => ({status: 1})}).actionMap, null);
  const local = loadActionMap({run: () => ({status: 0, stdout: JSON.stringify(bundled)})});
  assert.equal(local.actionMap.loadedFrom, 'local');
});
