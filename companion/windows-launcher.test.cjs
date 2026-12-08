'use strict';
const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const os = require('node:os');
const path = require('node:path');
const crypto = require('node:crypto');
const {spawnSync} = require('node:child_process');
const {runBootstrap, STAMP} = require('./bootstrap.cjs');

const quiet = {log() {}, error() {}};
function fixture(t) {
  const temporary = fs.mkdtempSync(path.join(os.tmpdir(), 'midway-launcher-'));
  t.after(() => fs.rmSync(temporary, {recursive: true, force: true}));
  const directory = path.join(temporary, 'Синк Dota & ! (проверка)');
  fs.mkdirSync(directory);
  fs.writeFileSync(path.join(directory, 'package.json'), JSON.stringify({dependencies: {}}));
  fs.writeFileSync(path.join(directory, 'package-lock.json'), JSON.stringify({lockfileVersion: 3}));
  return directory;
}
function stamp(directory) {
  fs.mkdirSync(path.join(directory, 'node_modules'), {recursive: true});
  const hash = crypto.createHash('sha256').update(fs.readFileSync(path.join(directory, 'package-lock.json'))).digest('hex');
  fs.writeFileSync(path.join(directory, 'node_modules', STAMP), hash);
}

test('downloaded CMD preserves ASCII and CRLF instead of relying on local Git conversion', () => {
  const bytes = fs.readFileSync(path.join(__dirname, 'Start-MidwaySync.cmd'));
  assert.ok([...bytes].every(byte => byte < 128), 'Batch syntax must contain no UTF-8 multibyte characters or BOM');
  assert.ok(bytes.includes(Buffer.from('\r\n')), 'The stored file must use CRLF, including ZIP downloads');
  assert.ok(!bytes.toString('ascii').replaceAll('\r\n', '').includes('\n'), 'No bare LF lines');
  assert.ok(!bytes.toString('ascii').includes('node -e'), 'Keep JavaScript out of cmd.exe quoting');
});

test('bootstrap installs once, repeats after a changed lock, and uses the launcher directory', t => {
  const directory = fixture(t), calls = [];
  const npm = path.join(directory, 'Node with spaces', 'npm-cli.js');
  const run = (command, args, options) => { calls.push({command, args, options}); return {status: 0}; };
  const options = {directory, args: ['--out', 'снимок с пробелами.json'], nodeVersion: '22.0.0', run, locateNpm: () => npm, output: quiet};
  assert.equal(runBootstrap(options), 0);
  assert.equal(calls.length, 2);
  assert.deepEqual(calls[0].args, [npm, 'ci', '--ignore-scripts', '--no-fund', '--no-audit']);
  assert.deepEqual(calls[1].args, [path.join(directory, 'cli.cjs'), '--out', 'снимок с пробелами.json']);
  assert.ok(calls.every(call => call.options.cwd === directory && !call.options.shell));
  calls.length = 0;
  assert.equal(runBootstrap(options), 0);
  assert.equal(calls.length, 1, 'Unchanged installed dependencies must not trigger npm');
  fs.appendFileSync(path.join(directory, 'package-lock.json'), '\n');
  calls.length = 0;
  assert.equal(runBootstrap(options), 0);
  assert.equal(calls.length, 2, 'A changed lock must invalidate the installation stamp');
});

test('failed or incomplete installation cannot launch Steam or retain a success stamp', t => {
  const directory = fixture(t), calls = [];
  stamp(directory);
  const options = {directory, nodeVersion: '22.0.0', output: quiet, locateNpm: () => 'npm-cli.js',
    checkDependencies: () => false, run: (...args) => { calls.push(args); return {status: 7}; }};
  assert.equal(runBootstrap(options), 7);
  assert.equal(calls.length, 1);
  assert.equal(fs.existsSync(path.join(directory, 'node_modules', STAMP)), false);
  calls.length = 0;
  options.run = (...args) => { calls.push(args); return {status: 0}; };
  assert.equal(runBootstrap(options), 1, 'npm success with missing modules is not a successful installation');
  assert.equal(calls.length, 1);
  assert.equal(fs.existsSync(path.join(directory, 'node_modules', STAMP)), false);
});

test('missing Node/npm prerequisites stop before any install or login', t => {
  const directory = fixture(t), calls = [], messages = [];
  const options = {directory, nodeVersion: '20.0.0', run: (...args) => { calls.push(args); return {status: 0}; }, output: {log() {}, error: text => messages.push(text)}};
  assert.equal(runBootstrap(options), 1);
  assert.match(messages.pop(), /Node\.js.*22/);
  assert.equal(calls.length, 0);
  options.nodeVersion = '22.0.0'; options.locateNpm = () => null;
  assert.equal(runBootstrap(options), 1);
  assert.match(messages.pop(), /npm/);
  assert.equal(calls.length, 0);
});

test('real Windows cmd launches from a Unicode path, ignores caller cwd and preserves arguments', {skip: process.platform !== 'win32'}, t => {
  const directory = fixture(t);
  for (const file of ['Start-MidwaySync.cmd', 'bootstrap.cjs']) fs.copyFileSync(path.join(__dirname, file), path.join(directory, file));
  fs.writeFileSync(path.join(directory, 'cli.cjs'), "require('node:fs').writeFileSync('probe.json', JSON.stringify({cwd:process.cwd(),args:process.argv.slice(2)})); console.log('Готово');\n");
  stamp(directory);
  const command = '""' + path.join(directory, 'Start-MidwaySync.cmd') + '" --probe "Привет & !""';
  const result = spawnSync(process.env.ComSpec || 'cmd.exe', ['/d', '/v:off', '/s', '/c', command], {
    cwd: os.tmpdir(), encoding: 'utf8', windowsVerbatimArguments: true, input: '\r\n', timeout: 15000,
    env: {...process.env, PATH: path.dirname(process.execPath) + path.delimiter + process.env.PATH}
  });
  assert.equal(result.error, undefined, result.error && result.error.message);
  assert.equal(result.status, 0, result.stdout + '\n' + result.stderr);
  assert.doesNotMatch(result.stdout + result.stderr, /not recognized|не является внутренней/i);
  assert.deepEqual(JSON.parse(fs.readFileSync(path.join(directory, 'probe.json'), 'utf8')), {cwd: directory, args: ['--probe', 'Привет & !']});
});
