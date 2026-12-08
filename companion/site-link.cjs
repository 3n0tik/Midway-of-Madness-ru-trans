'use strict';
const {spawn} = require('node:child_process');
const SITE_URL = 'https://3n0tik.github.io/Midway-of-Madness-ru-trans/';
const SITE_QUERY = '?midwaySync=2';

function buildSiteLink(code, port = 57321) {
  if (typeof code !== 'string' || !/^[a-f0-9]{64}$/.test(code)) throw Error('Invalid one-time pairing code');
  if (!Number.isInteger(port) || port < 1024 || port > 65535) throw Error('Invalid local port');
  // The public version query avoids loading an old cached HTML entry point.
  // Fragments are not sent to GitHub. The page removes this one-use code before
  // its router starts, then exchanges it with the loopback helper in memory.
  return SITE_URL + SITE_QUERY + '#progress?midwayPair=' + code + '&port=' + port;
}

function browserCommand(url, platform = process.platform) {
  if (typeof url !== 'string') throw Error('Invalid site URL');
  const match = url.match(/#progress\?midwayPair=([a-f0-9]{64})&port=([0-9]{4,5})$/);
  if (!match || url !== buildSiteLink(match[1], Number(match[2]))) throw Error('Only the Midway site can be opened');
  if (platform === 'win32') return {command: 'rundll32.exe', args: ['url.dll,FileProtocolHandler', url]};
  if (platform === 'darwin') return {command: '/usr/bin/open', args: [url]};
  if (platform === 'linux') return {command: 'xdg-open', args: [url]};
  throw Error('Open the link in your browser');
}

function openSiteLink(url, {platform = process.platform, spawnImpl = spawn} = {}) {
  const {command, args} = browserCommand(url, platform);
  return new Promise((resolve, reject) => {
    let child, timer, settled = false;
    function finish(error) {
      if (settled) return;
      settled = true; clearTimeout(timer);
      if (error) reject(error); else resolve();
    }
    try { child = spawnImpl(command, args, {shell: false, stdio: 'ignore', windowsHide: true, detached: true}); }
    catch (error) { return finish(error); }
    child.once('error', finish);
    child.once('exit', code => finish(code === 0 ? null : Error('The system browser launcher failed')));
    child.once('spawn', () => {
      child.unref();
      // Some browser launchers remain attached to the browser. Do not keep the
      // helper waiting for that window to close; still catch immediate errors.
      timer = setTimeout(() => finish(), 1500);
      timer.unref();
    });
  });
}

module.exports = {SITE_URL, buildSiteLink, browserCommand, openSiteLink};
