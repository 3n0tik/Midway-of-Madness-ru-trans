"""Download a newer published EXE into a separate directory after consent.

The existing running EXE is never overwritten. The caller must explicitly
choose to launch the downloaded file. SHA-256 checks integrity, not authorship.
"""
import hashlib
from pathlib import Path
import re
import tempfile
import os
from urllib.parse import urlsplit
from urllib.request import Request, build_opener, HTTPRedirectHandler

from src.release_check import fetch_releases, evaluate, RELEASES_URL
from src.sandbox_install import reject_links, exists, regular, FORBIDDEN
from src.version import VERSION

MAX_EXE = 64 * 1024 * 1024
ASSET = 'MidwayRU.exe'
HOSTS = {'github.com', 'release-assets.githubusercontent.com', 'objects.githubusercontent.com'}

def release_asset(releases, current=VERSION):
    result = evaluate(releases, current)
    if result['state'] != 'new_release':
        raise ValueError('No newer stable release')
    tag = result['latest']
    url = RELEASES_URL + '/download/' + tag + '/' + ASSET
    matches = [a for r in releases if r.get('tag_name') == tag
               and r.get('draft') is False and r.get('prerelease') is False
               for a in r.get('assets', []) if isinstance(a, dict) and a.get('name') == ASSET]
    if len(matches) != 1:
        raise ValueError('Release must contain exactly one MidwayRU.exe')
    asset = matches[0]
    sha = asset.get('digest')
    size = asset.get('size')
    if (asset.get('state') != 'uploaded' or asset.get('browser_download_url') != url
            or not isinstance(sha, str) or not re.fullmatch(r'sha256:[a-f0-9]{64}', sha)
            or type(size) is not int or not 1 <= size <= MAX_EXE):
        raise ValueError('Release asset metadata or checksum is missing/invalid')
    return {'tag': tag, 'url': url, 'sha256': sha[7:], 'size': size}

def trusted_url(url):
    p = urlsplit(url)
    return (p.scheme == 'https' and p.hostname in HOSTS and p.port in (None, 443)
            and p.username is None and p.password is None)

class RestrictedRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        if not trusted_url(newurl):
            raise ValueError('Untrusted update redirect')
        return super().redirect_request(req, fp, code, msg, headers, newurl)

def download_update(home=None, *, expected_tag=None):
    info = release_asset(fetch_releases())
    if expected_tag is None or expected_tag != info['tag']:
        raise ValueError('Release changed or was not confirmed; check again')
    home = Path.home() if home is None else Path(home)
    root = Path(os.path.abspath(home/'MidwayUpdates'))
    target = root/info['tag']
    reject_links(target)
    if any(p.lower() in FORBIDDEN for p in target.parts):
        raise ValueError('Update destination must be outside game/Steam')
    root.mkdir(exist_ok=True)
    target.mkdir(exist_ok=True)
    output = target/ASSET
    if exists(output):
        raw = regular(output)
        if len(raw) != info['size'] or hashlib.sha256(raw).hexdigest() != info['sha256']:
            raise ValueError('Existing update differs; refusing overwrite')
        return dict(info, state='downloaded', path=str(output))
    request = Request(info['url'], headers={'User-Agent':'MidwayRU/'+VERSION})
    with tempfile.TemporaryDirectory(prefix='.midway-download-', dir=target) as temp:
        stage = Path(temp)/ASSET
        sha = hashlib.sha256()
        total = 0
        with build_opener(RestrictedRedirect()).open(request, timeout=15) as response:
            if not trusted_url(response.geturl()):
                raise ValueError('Untrusted update source')
            with stage.open('xb') as stream:
                while True:
                    data = response.read(65536)
                    if not data:
                        break
                    total += len(data)
                    if total > info['size']:
                        raise ValueError('Update exceeds declared size')
                    sha.update(data)
                    stream.write(data)
        if total != info['size'] or sha.hexdigest() != info['sha256']:
            raise ValueError('Update checksum or size mismatch')
        with stage.open('rb') as stream:
            if stream.read(2) != b'MZ':
                raise ValueError('Update is not a Windows executable')
        # Publish only complete verified bytes without overwriting existing EXE.
        os.link(stage, output)
        stage.unlink()
    return dict(info, state='downloaded', path=str(output))
