'use strict';
// Small, bounded protobuf reader. BigInt preserves Valve's uint64 counters.
// Field numbers are from the pinned Valve protocol dumps in game-facts.json.
const MAX_BYTES = 2 * 1024 * 1024;
const UINT64_MAX = (1n << 64n) - 1n;
function readVarint(data, cursor) {
  let value = 0n;
  for (let i = 0; i < 10; i++) {
    if (cursor.offset >= data.length) throw Error('Truncated protobuf varint');
    const byte = data[cursor.offset++];
    value |= BigInt(byte & 127) << BigInt(i * 7);
    if (!(byte & 128)) {
      if (value > UINT64_MAX) throw Error('Protobuf uint64 overflow');
      return value;
    }
  }
  throw Error('Protobuf varint is too long');
}
function fields(payload) {
  if (!Buffer.isBuffer(payload) || payload.length > MAX_BYTES) throw Error('Invalid protobuf payload');
  const out = new Map(), cursor = {offset: 0};
  while (cursor.offset < payload.length) {
    const tag = readVarint(payload, cursor);
    if (tag > 0xffffffffn || tag < 8n) throw Error('Invalid protobuf tag');
    const field = Number(tag >> 3n), wire = Number(tag & 7n);
    let value;
    if (wire === 0) value = readVarint(payload, cursor);
    else {
      const length = wire === 1 ? 8 : wire === 5 ? 4 : wire === 2 ? Number(readVarint(payload, cursor)) : -1;
      if (!Number.isSafeInteger(length) || length < 0 || length > payload.length - cursor.offset) throw Error('Invalid protobuf field length');
      value = payload.subarray(cursor.offset, cursor.offset + length);
      cursor.offset += length;
    }
    if (!out.has(field)) out.set(field, []);
    out.get(field).push({wire, value});
    if (out.get(field).length > 10000) throw Error('Too many protobuf values');
  }
  return out;
}
function scalar(map, field, fallback) {
  const values = map.get(field) || [];
  if (!values.length) return fallback;
  if (values.length !== 1 || values[0].wire !== 0) throw Error('Invalid scalar field ' + field);
  return values[0].value;
}
function integer(map, field, fallback) {
  const value = scalar(map, field, fallback === undefined ? undefined : BigInt(fallback));
  if (value === undefined) throw Error('Missing integer field ' + field);
  if (value > 0xffffffffn) throw Error('Integer field overflow');
  return Number(value);
}
function messages(map, field) {
  return (map.get(field) || []).map(x => {
    if (x.wire !== 2) throw Error('Invalid message field ' + field);
    return fields(x.value);
  });
}
function repeatedIntegers(map, field, uint32 = false) {
  const result = [];
  for (const entry of map.get(field) || []) {
    const values = [];
    if (entry.wire === 0) values.push(entry.value);
    else if (entry.wire === 2) {
      const cursor = {offset: 0};
      while (cursor.offset < entry.value.length) values.push(readVarint(entry.value, cursor));
    } else throw Error('Invalid repeated integer field');
    for (const value of values) {
      if (uint32 && value > 0x7fffffffn) throw Error('Invalid item ID');
      result.push(uint32 ? Number(value) : value.toString());
      if (result.length > 10000) throw Error('Too many repeated integers');
    }
  }
  return result;
}
function varint(value) {
  value = BigInt(value);
  if (value < 0n || value > UINT64_MAX) throw Error('Cannot encode uint64');
  const out = [];
  do { let byte = Number(value & 127n); value >>= 7n; if (value) byte |= 128; out.push(byte); } while (value);
  return Buffer.from(out);
}
function intField(field, value) { return Buffer.concat([varint(BigInt(field) << 3n), varint(value)]); }
function clientHello() {
  // CMsgClientHello: Source2 is enum 1. An omitted engine defaults to Source1.
  return Buffer.concat([intField(3, 104), intField(4, 0), intField(7, 1)]);
}
function requestEventPoints(accountId) {
  if (!Number.isInteger(accountId) || accountId < 1 || accountId > 0xffffffff) throw Error('Invalid account ID');
  return Buffer.concat([intField(1, 54), intField(2, accountId)]);
}
function decodeStats(payload) {
  const map = fields(payload), result = integer(map, 1, 0);
  if (result !== 1) throw Error('Dota rejected the progress request (result ' + result + ')');
  const stats = repeatedIntegers(map, 2);
  if (stats.length < 11) throw Error('Dota returned an incomplete statistics schema');
  return {statValues: stats, souvenirIds: repeatedIntegers(map, 3, true), antiqueIds: repeatedIntegers(map, 4, true)};
}
function decodeEventPoints(payload, accountId) {
  const map = fields(payload), result = integer(map, 1, 0);
  if (result !== 1) throw Error('Dota rejected the event request (result ' + result + ')');
  const nested = messages(map, 2);
  if (nested.length !== 1) throw Error('Missing event progress');
  const event = nested[0];
  if (integer(event, 1) !== accountId || integer(event, 2) !== 54) throw Error('Event account or event ID mismatch');
  const actions = {};
  for (const entry of messages(event, 7)) {
    const id = integer(entry, 1), count = integer(entry, 2, 1);
    if (Object.hasOwn(actions, id)) throw Error('Duplicate event action');
    actions[id] = count;
  }
  return actions;
}
module.exports = {MAX_BYTES, fields, varint, intField, clientHello, requestEventPoints, decodeStats, decodeEventPoints};
