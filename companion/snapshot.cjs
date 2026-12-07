'use strict';
const facts = require('./game-facts.json');
const STAT_NAMES = ['gamesPlayed', 'gamesBeaten', 'secondFormDefeats', 'kills', 'mostKills', 'damage', 'mostDamage', 'mostDamageInWin', 'highestAbilityLevel', 'heal', 'gold'];
function buildSnapshot(stats, actions, accountId, actionMap = null, now = new Date()) {
  if (!Number.isInteger(accountId) || accountId < 1 || accountId > 0xffffffff) throw Error('Invalid account ID');
  const result = {
    type: 'midway-dota-snapshot', schema: 1, source: 'dota-gc', eventId: 54,
    accountId: String(accountId), steamId: String(76561197960265728n + BigInt(accountId)), fetchedAt: now.toISOString(),
    coverage: {heroes: false, achievements: false, unlocked: false, souvenirs: false, relics: false},
    heroChecks: {}, achievements: [], unlocked: [], souvenirs: [], relics: [], stats: {}, notes: []
  };
  if (stats) {
    STAT_NAMES.forEach((name, i) => { result.stats[name] = stats.statValues[i]; });
    for (const [field, ids, mapping] of [['souvenirs', stats.souvenirIds, facts.souvenirs], ['relics', stats.antiqueIds, facts.relics]]) {
      const unknown = ids.filter(id => !Object.hasOwn(mapping, id));
      result[field] = [...new Set(ids.filter(id => Object.hasOwn(mapping, id)).map(id => mapping[id]))];
      result.coverage[field] = unknown.length === 0;
      if (unknown.length) result.notes.push('Unknown ' + field + ' IDs: ' + unknown.join(', '));
    }
  }
  if (actions && actionMap?.schema === 1 && actionMap.eventId === 54 && actionMap.actions) {
    const idFor = name => {
      const id = actionMap.actions[name];
      return Number.isInteger(id) && id > 0 && id <= 0xffffffff ? id : null;
    };
    const complete = name => { const id = idFor(name); return id === null ? null : (actions[id] || 0) > 0; };
    for (const hero of facts.heroes) {
      const done = complete('dark_carnival_ach_beat_a3_hero_' + hero.native);
      if (done !== null) result.heroChecks[hero.id] = [{ascension: 2, completed: done}];
      const unlocked = complete('dark_carnival_hero_unlock_' + hero.native);
      if (unlocked === true) result.unlocked.push(hero.id);
    }
    // Coverage refers to the current playable roster. Future heroes without an
    // explicit action still have no check entry and stay unknown individually.
    result.coverage.heroes = facts.heroes.filter(h => h.active).every(h => Object.hasOwn(result.heroChecks, h.id));
    result.coverage.unlocked = facts.heroes.filter(h => !h.starter).every(h => idFor('dark_carnival_hero_unlock_' + h.native) !== null);
    for (const [name, id] of Object.entries(facts.achievements)) {
      if (complete('dark_carnival_ach_' + name + '_unlock') === true) result.achievements.push(id);
    }
    result.coverage.achievements = Object.keys(facts.achievements).every(name => idFor('dark_carnival_ach_' + name + '_unlock') !== null);
  }
  if (actionMap?.sha256) result.notes.push('Event mapping: ' + (actionMap.loadedFrom || 'local') + '; SHA-256 ' + actionMap.sha256 + (actionMap.verifiedAt ? '; verified ' + actionMap.verifiedAt : ''));
  if (!result.coverage.heroes) result.notes.push('Hero action mapping is incomplete; unknown hero results are not treated as missing.');
  return result;
}
module.exports = {buildSnapshot, STAT_NAMES};
