"""Build a static helper from the existing event localization snapshot."""
import argparse
import html
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from src.localization import compatible

PREFIX = 'dota_tooltip_ability_'
VARIABLE = re.compile(r'%[a-zA-Z_][\w]*%|\{[sdt]:[^{}]+\}|\$[A-Za-z_]\w*')

def plain(value):
    value = re.sub(r'<br\s*/?>', '\n', value, flags=re.I)
    return html.unescape(re.sub(r'<[^<>]+>', '', value)).strip()

def category(key):
    if not key.startswith(PREFIX):
        return None
    name = key[len(PREFIX):]
    if name.startswith('item_dark_carnival_relic_'):
        return 'souvenir'
    if name.startswith('item_dark_carnival_affix_'):
        return 'augment'
    if name.startswith(('item_dc_', 'item_dark_carnival_')):
        return 'item'
    # Exclude event mechanics, non-hero-specific abilities and special bonuses.
    if name.startswith(('item_', 'dark_carnival_', 'special_bonus_')):
        return None
    return 'ability'

def index(values):
    result = {}
    for key, value in values.items():
        low = key.lower()
        if low in result and result[low] != value:
            raise ValueError(f'Conflicting case variants: {key}')
        if not isinstance(value, str):
            raise ValueError(f'Non-text localization: {key}')
        result[low] = value
    return result

def catalog(english, russian):
    en, ru = index(english), index(russian)
    entries = []
    for key in sorted(en):
        if not key.endswith('_description'):
            continue
        base = key[:-len('_description')]
        kind = category(base)
        if kind is None or not en.get(base, '').strip() or not en[key].strip():
            continue
        def choose(k):
            candidate = ru.get(k, '')
            return candidate if candidate.strip() and compatible(en[k], candidate) else en[k]
        name, desc = choose(base), choose(key)
        entries.append({'id': base, 'category': kind, 'name': plain(name),
                        'english': plain(en[base]), 'description': plain(desc),
                        'unresolved': bool(VARIABLE.search(desc)),
                        'englishFallback': name == en[base] or desc == en[key]})
    return entries

def load(path):
    return json.loads(path.read_text(encoding='utf-8'))['dark_carnival_game_mode']

def build(out, asset_dirs=()):
    out = out.resolve()
    if out.exists():
        raise ValueError(f'Output already exists: {out}')
    if out == ROOT or ROOT.is_relative_to(out):
        raise ValueError('Output must not contain repository')
    entries = catalog(load(ROOT/'localization/english.json'), load(ROOT/'localization/translations.json'))
    counts = {kind: sum(e['category'] == kind for e in entries)
              for kind in ('souvenir', 'augment', 'item', 'ability')}
    if not all(counts.values()):
        raise ValueError(f'Missing expected catalog category: {counts}')
    revision = subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip()
    out.mkdir(parents=True)
    for name in ('index.html', 'style.css', 'model.js', 'app.js', 'pick-model.js', 'pick-ui.js', 'hero-gallery.js', 'guides-data.js', 'guides-model.js', 'guides-ui.js', 'icons.js', 'progress-data.js', 'progress-model.js', 'progress-store.js', 'progress-ui.js', 'profile.css', 'sync-bootstrap.js', 'sync-ui.js', 'exchange.css', 'exchange-data.js', 'exchange-model.js', 'exchange-ui.js', 'directory.css', 'hero-directory.js', 'game-pools.js', 'relic-pools.js'):
        shutil.copyfile(ROOT/'web'/name, out/name)
    # Keep one release's UI and storage models together in previously cached tabs.
    index_path = out/'index.html'
    versioned = re.sub(r'((?:src|href)=")([a-z][a-z0-9-]*\.(?:js|css))(")',
                       lambda m: m[1]+m[2]+'?v='+revision[:12]+m[3],
                       index_path.read_text(encoding='utf-8'))
    index_path.write_text(versioned, encoding='utf-8')
    (out/'assets').mkdir()
    for name in ('icon.png', 'mascot.png', 'banner.png'):
        shutil.copyfile(ROOT/'MidwayTheme'/name, out/'assets'/name)
    # Optional owner-provided PNGs; no third-party website is scraped.
    asset_paths = []
    games = [ROOT/'web/game-assets', *[Path(p).resolve(strict=True) for p in asset_dirs]]
    for game in games:
        if not game.is_dir():
            if game == ROOT/'web/game-assets':
                continue
            raise ValueError(f'Asset directory is not a directory: {game}')
        for path in sorted(game.glob('*/*.png')):
            relative = path.relative_to(game)
            if path.is_symlink() or path.parent.is_symlink() or relative.parts[0] not in ('hero','item','relic','souvenir','augment','ability','achievement') or not re.fullmatch(r'[a-z0-9_-]+\.png', path.name):
                continue
            if path.stat().st_size > 2_000_000 or path.read_bytes()[:8] != b'\x89PNG\r\n\x1a\n':
                raise ValueError(f'Invalid optional PNG: {relative}')
            target = out/'assets/game'/relative
            target.parent.mkdir(parents=True, exist_ok=True)
            if target.exists():
                if target.read_bytes() != path.read_bytes():
                    raise ValueError(f'Conflicting PNG for {relative}')
                continue
            shutil.copyfile(path, target)
            asset_paths.append(relative.as_posix())
    (out/'assets-manifest.js').write_text('globalThis.MIDWAY_ASSETS = '+json.dumps(asset_paths)+';\n', encoding='utf-8')
    payload = {'schema': 1, 'revision': revision, 'entries': entries}
    (out/'catalog.js').write_text('globalThis.MIDWAY_CATALOG = '+json.dumps(payload, ensure_ascii=False)+';\n', encoding='utf-8')
    (out/'.nojekyll').touch()
    print(json.dumps(counts, ensure_ascii=False))

if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--assets', type=Path, action='append', default=[], help='Local game-assets directory (repeatable); no upload to GitHub')
    args = parser.parse_args()
    build(args.out, args.assets)
