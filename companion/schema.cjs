'use strict';
const path = require('node:path');
const {spawnSync} = require('node:child_process');
const bundled = require('./event-actions.json');

function validMap(value) {
  if (value?.schema !== 1 || value.eventId !== 54 || !/^[a-f0-9]{64}$/.test(value.sha256 || '') || !value.actions || typeof value.actions !== 'object') return false;
  const entries = Object.entries(value.actions);
  return entries.length > 0 && entries.length < 1000 && new Set(entries.map(([, id]) => id)).size === entries.length &&
    entries.every(([name, id]) => /^dark_carnival_(?:ach_[a-z0-9_]+|hero_unlock_[a-z0-9_]+)$/.test(name) && Number.isInteger(id) && id > 0 && id <= 0xffffffff);
}
function loadActionMap({vpk, eventdef, run = spawnSync} = {}) {
  const script = path.join(__dirname, 'read-game-schema.py');
  const args = vpk ? ['--vpk', vpk] : eventdef ? ['--eventdef', eventdef] : [];
  let unavailable = true;
  for (const [command, prefix] of [['python', []], ['py', ['-3']], ['python3', []]]) {
    const result = run(command, [...prefix, script, ...args], {encoding: 'utf8', windowsHide: true, timeout: 10000, maxBuffer: 1024 * 1024});
    if (result.error?.code === 'ENOENT' || result.status === 9009) continue;
    if (result.status === 0) {
      try {
        const map = JSON.parse(result.stdout);
        if (validMap(map)) return {actionMap: {...map, loadedFrom: 'local'}, note: 'Схема события прочитана из локальных файлов Dota.'};
      } catch { /* Local data was read, but its schema must be reviewed. */ }
      unavailable = false;
    } else if (result.status !== 1) unavailable = false;
    break;
  }
  if (unavailable && !vpk && !eventdef) {
    return {actionMap: {...bundled, loadedFrom: 'bundled'}, note: 'Локальная схема недоступна. Используется проверенная карта события от ' + bundled.verifiedAt + '.'};
  }
  return {actionMap: null, note: 'Не удалось проверить локальную схему события. Герои, достижения и открытые герои остаются неизвестными; коллекции и счётчики можно получить отдельно.'};
}
module.exports = {loadActionMap, validMap};
