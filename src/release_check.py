"""Read-only public release discovery. No downloads or executable replacement."""
import json
import re
from urllib.request import Request, build_opener, HTTPRedirectHandler
from urllib.error import URLError
from src.version import VERSION

RELEASES_URL = 'https://github.com/3n0tik/Midway-of-Madness-ru-trans/releases'
API_URL = 'https://api.github.com/repos/3n0tik/Midway-of-Madness-ru-trans/releases?per_page=30'
LIMIT = 1024 * 1024
TAG = re.compile(r'v?(0|[1-9]\d*)\.(0|[1-9]\d*)(?:\.(0|[1-9]\d*))?(-dev)?', re.ASCII)

def version_key(tag):
    if not isinstance(tag, str) or len(tag) > 40:
        return None
    match = TAG.fullmatch(tag)
    if not match:
        return None
    major, minor, patch, dev = match.groups()
    return int(major), int(minor), int(patch or 0), 0 if dev else 1

def evaluate(releases, current=VERSION):
    now = version_key(current)
    if now is None or not isinstance(releases, list):
        raise ValueError('Некорректные данные о версиях.')
    candidates = []
    for item in releases:
        if not isinstance(item, dict):
            raise ValueError('Некорректный ответ GitHub.')
        if item.get('draft') is not False or item.get('prerelease') is not False:
            continue
        tag = item.get('tag_name')
        key = version_key(tag)
        if key is not None and key[-1] == 1:
            candidates.append((key, tag))
    result = {'current': current, 'releases_url': RELEASES_URL}
    if not candidates:
        return dict(result, state='no_release', latest=None)
    key, tag = max(candidates)
    return dict(result, state='new_release' if key > now else 'up_to_date', latest=tag)

class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None

def fetch_releases():
    request = Request(API_URL, headers={'Accept': 'application/vnd.github+json',
                      'User-Agent': 'MidwayRU/' + VERSION,
                      'X-GitHub-Api-Version': '2022-11-28'})
    try:
        # Fixed HTTPS endpoint, no credentials, no local data sent.
        with build_opener(NoRedirect()).open(request, timeout=8) as response:
            data = response.read(LIMIT + 1)
        if len(data) > LIMIT:
            raise ValueError('Слишком большой ответ GitHub.')
        return json.loads(data)
    except (URLError, OSError, UnicodeError, json.JSONDecodeError) as error:
        raise ValueError('Не удалось проверить релизы GitHub: ' + str(error)) from error


def check_releases():
    return evaluate(fetch_releases())
