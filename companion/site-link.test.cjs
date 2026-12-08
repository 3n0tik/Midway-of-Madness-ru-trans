'use strict';
const test = require('node:test');
const assert = require('node:assert/strict');
const {EventEmitter} = require('node:events');
const {execFileSync} = require('node:child_process');
const path = require('node:path');
const os = require('node:os');
const {SITE_URL, buildSiteLink, browserCommand, openSiteLink} = require('./site-link.cjs');
const code = 'b'.repeat(64);

test('pairing link keeps the public cache version in query and the one-use code in fragment', () => {
  const url = buildSiteLink(code, 57322), parsed = new URL(url);
  assert.equal(url, SITE_URL + '?midwaySync=2#progress?midwayPair=' + code + '&port=57322');
  assert.equal(parsed.origin, 'https://3n0tik.github.io');
  assert.equal(parsed.pathname, '/Midway-of-Madness-ru-trans/');
  assert.equal(parsed.search, '?midwaySync=2');
  for (const badCode of ['', code + '\n', code.slice(1), 'x'.repeat(64)]) assert.throws(() => buildSiteLink(badCode), /code/);
  for (const port of [0, 80, 65536, 57321.5, '57321']) assert.throws(() => buildSiteLink(code, port), /port/);
});

test('operating-system launchers receive the entire URL as one argument without a shell', async () => {
  const url = buildSiteLink(code), calls = [];
  const spawnImpl = (command, args, options) => {
    calls.push({command, args, options});
    const child = new EventEmitter(); child.unref = () => {};
    queueMicrotask(() => { child.emit('spawn'); child.emit('exit', 0); });
    return child;
  };
  for (const platform of ['win32', 'darwin', 'linux']) await openSiteLink(url, {platform, spawnImpl});
  assert.deepEqual(calls.map(c => [c.command, c.args]), [
    ['rundll32.exe', ['url.dll,FileProtocolHandler', url]],
    ['/usr/bin/open', [url]],
    ['xdg-open', [url]]
  ]);
  for (const call of calls) {
    assert.equal(call.options.shell, false);
    assert.equal(call.options.stdio, 'ignore');
    assert.equal(call.options.windowsHide, true);
  }
});

test('the browser opener cannot be repurposed for another address or shell input', () => {
  const url = buildSiteLink(code);
  for (const bad of [
    url.replace('https:', 'http:'), url.replace('3n0tik.github.io', '3n0tik.github.io.evil.example'),
    url.replace('/Midway-of-Madness-ru-trans/', '/another-project/'),
    url.replace('?midwaySync=2', '?secret=1'), url.replace('?midwaySync=2', '?midwaySync=3'),
    url.replace('?midwaySync=2', ''), url + '&extra=1',
    url + ' & calc.exe', 'javascript:alert(1)', 'file:///C:/Windows/System32/calc.exe'
  ]) assert.throws(() => browserCommand(bad, 'win32'));
  assert.throws(() => browserCommand(url, 'unrecognized-os'));
});

test('immediate browser launch errors reach the CLI fallback', async () => {
  const url = buildSiteLink(code);
  await assert.rejects(openSiteLink(url, {spawnImpl() { throw Error('missing launcher'); }}), /missing launcher/);
  await assert.rejects(openSiteLink(url, {spawnImpl() {
    const child = new EventEmitter(); child.unref = () => {};
    queueMicrotask(() => child.emit('error', Error('not installed')));
    return child;
  }}), /not installed/);
  await assert.rejects(openSiteLink(url, {spawnImpl() {
    const child = new EventEmitter(); child.unref = () => {};
    queueMicrotask(() => { child.emit('spawn'); child.emit('exit', 1); });
    return child;
  }}), /launcher failed/);
});

test('CLI can explain the no-open option without starting Steam from an unrelated directory', () => {
  const text = execFileSync(process.execPath, [path.join(__dirname, 'cli.cjs'), '--no-open', '--help'], {cwd: os.tmpdir(), encoding: 'utf8'});
  assert.match(text, /--no-open/);
  assert.match(text, /Enter/);
  assert.doesNotMatch(text, /Midway Sync работает/);
});
