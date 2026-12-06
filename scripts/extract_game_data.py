#!/usr/bin/env python3
"""Local discovery and optional extraction. Never writes to Steam/Dota."""
import argparse
from collections import defaultdict
import hashlib
import json
from pathlib import Path, PurePosixPath
import re
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from src.game_resource_index import list_resources
from src.game_recipes import explicit_recipes
from src.vpk_reader import read_files, MAX_RESOURCE
from src.steam_locator import locate_archive
from src.hero_assets import match_hero_portraits
from scripts.build_web import catalog, load

PNG = b'\x89PNG\r\n\x1a\n'
EVENT = re.compile(r'dark[_-]?carnival|funhouse|midway', re.I)
CONFIG_SUFFIXES = ('.txt', '.kv', '.kv3', '.vdata', '.vdata_c', '.json', '.vdf')
MAX_CONFIG_TOTAL = 96 * 1024 * 1024
MAX_TEXTURE = 8 * 1024 * 1024
# Whirlwind Rig reuses this ordinary ability icon. Visually matched against
# the owner's event screenshot and original VPK export; Rizzrak's Saw is different.
VERIFIED_TEXTURE_ALIASES = {
    'dota_tooltip_ability_item_dark_carnival_relic_whirlwind_rig':
        ('souvenir', 'panorama/images/spellicons/shredder_whirling_death_png.vtex_c'),
}

def safe_output(out, archive):
    out = out.resolve()
    if out.exists():
        raise ValueError('Output must be a new directory')
    if any(p.lower() in {'steam', 'steamapps', 'dota 2 beta', 'dota', 'dota_russian'} for p in out.parts):
        raise ValueError('Output must be outside Steam and Dota')
    if out.is_relative_to(archive.parent) or archive.is_relative_to(out) or out == ROOT or ROOT.is_relative_to(out):
        raise ValueError('Output would overlap source files')
    return out

def config_candidate(name):
    low = name.lower()
    if not low.startswith('scripts/') or not low.endswith(CONFIG_SUFFIXES):
        return False
    if EVENT.search(low):
        return True
    return PurePosixPath(low).name in {
        'npc_items.txt', 'npc_heroes.txt', 'items.txt', 'heroes.txt',
        'npc_items_custom.txt', 'items.vdata', 'items.vdata_c',
        'heroes.vdata', 'heroes.vdata_c', 'npc_items.vdata_c', 'npc_heroes.vdata_c'
    }

def texture_stem(name):
    base = PurePosixPath(name.lower()).name
    if base.endswith('.vtex_c'):
        return re.sub(r'_(png|psd|tga|webp)$', '', base[:-7])
    if base.endswith('.png'):
        return base[:-4]
    return None

def matching_textures(entries, resources):
    lookup = defaultdict(list)
    for name in resources:
        if not name.lower().startswith('panorama/images/'):
            continue
        stem = texture_stem(name)
        if stem:
            lookup[stem].append(name)
    result = []
    for entry in entries:
        key, kind = entry['id'], entry['category']
        stem = key.removeprefix('dota_tooltip_ability_')
        aliases = {stem}
        if kind in ('item', 'souvenir', 'augment', 'relic'):
            aliases.add(stem.removeprefix('item_'))
        candidates = sorted({path for alias in aliases for path in lookup.get(alias, [])
                             if (kind == 'ability' and '/spellicons/' in path.lower()) or
                             (kind != 'ability' and ('/items/' in path.lower() or EVENT.search(path)))})
        match_kind = 'exact'
        # Event abilities often append _dc to the normal ability ID. Prefer the
        # event art if it exists; normal ability art is explicitly a fallback.
        # Do not apply generic suffix rules to souvenirs: different items can share names.
        if not candidates and kind == 'ability' and stem.endswith('_dc'):
            base = stem[:-3]
            for suffix, label in (('_dark_carnival', 'event_alias'), ('', 'base_ability_fallback')):
                candidates = sorted({path for path in lookup.get(base + suffix, [])
                                     if '/spellicons/' in path.lower()})
                if candidates:
                    match_kind = label
                    break
        alias = VERIFIED_TEXTURE_ALIASES.get(key)
        if not candidates and alias and alias[0] == kind and alias[1] in resources:
            candidates = [alias[1]]
            match_kind = 'visually_verified_shared_ability_icon'
        result.append({'id': key, 'category': kind, 'name': entry['english'],
                       'candidates': candidates, 'match_kind': match_kind if candidates else None,
                       'status': 'unique' if len(candidates)==1 else 'ambiguous' if candidates else 'missing'})
    return result

def write_json(path, obj):
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')

def digest(data):
    return hashlib.sha256(data).hexdigest()

def pool_texture_entries(entries, snapshot):
    """Add factual pool IDs, including ordinary items absent from event localization."""
    data, _ = json.JSONDecoder().raw_decode(snapshot.split('const data=', 1)[1].lstrip())
    if data.get('schema') != 1:
        raise ValueError('Unsupported pool snapshot schema')
    result = list(entries)
    known = {(e['category'], e['id']) for e in result}
    for field, kind in (('items','item'),('relics','relic')):
        for item, name in data[field].items():
            if not re.fullmatch(r'item_[a-z0-9_]+', item) or not isinstance(name,str):
                raise ValueError('Invalid pool item')
            key = 'dota_tooltip_ability_' + item
            if (kind,key) not in known:
                result.append({'id':key,'category':kind,'english':name})
                known.add((kind,key))
    return result

def select_matches(matches, only_ids=(), previous_reports=(), archive_sha=None):
    known = {m['id'] for m in matches}
    if set(only_ids) - known:
        raise ValueError('Unknown requested texture IDs: ' + ', '.join(sorted(set(only_ids)-known)))
    done = set()
    for path in previous_reports:
        report = json.loads(Path(path).read_text(encoding='utf-8-sig'))
        if report.get('schema') != 1 or report.get('directory_sha256') != archive_sha:
            raise ValueError(f'Previous report belongs to a different VPK or schema: {path}')
        for m in report['texture_matches']:
            if m.get('status') == 'exported':
                done.add((m['category'], m['id']))
    return [m for m in matches if (not only_ids or m['id'] in only_ids)
            and (m['category'],m['id']) not in done]

def extract(archive, out, *, vrf=None, configs=False, limit=500, heroes_only=False,
            only_ids=(), previous_reports=(), pool_items=False):
    archive = archive.resolve(strict=True)
    out = safe_output(out, archive)
    if vrf is not None:
        vrf = vrf.resolve(strict=True)
        if not vrf.is_file():
            raise ValueError('--vrf must name Source2Viewer-CLI executable')
    resources = list_resources(archive)
    entries = catalog(load(ROOT/'localization/english.json'), load(ROOT/'localization/translations.json'))
    if pool_items and not heroes_only:
        entries = pool_texture_entries(entries, (ROOT/'web/game-pools.js').read_text(encoding='utf-8'))
    portraits = match_hero_portraits(resources)
    matches = portraits if heroes_only else matching_textures(entries, resources) + portraits
    archive_sha = digest(archive.read_bytes())
    matches = select_matches(matches, only_ids, previous_reports, archive_sha)
    config_names = sorted(n for n in resources if config_candidate(n))
    inventory = [{'path': n, **resources[n]} for n in config_names]
    event_images = [{'path': n, **resources[n]} for n in sorted(resources)
                    if n.lower().startswith('panorama/images/') and EVENT.search(n) and texture_stem(n)]
    out.mkdir(parents=True)
    report = {'schema':1, 'archive':archive.name, 'directory_sha256':archive_sha,
              'resource_count':len(resources), 'config_candidates':inventory,
              'event_image_candidates':event_images, 'texture_matches':matches,
              'recipes':[], 'config_results':[], 'hero_pool_status':'not_parsed',
              'note':'A recipe definition does not establish event availability. Pool schema must be verified separately.'}
    if configs:
        consumed = 0
        for name in config_names:
            size = resources[name]['size']
            if size > MAX_RESOURCE or consumed + size > MAX_CONFIG_TOTAL:
                report['config_results'].append({'path':name,'status':'size_limit'})
                continue
            consumed += size
            try:
                raw = read_files(archive, [name])[name]
                target = out/'configs'/Path(*PurePosixPath(name).parts)
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(raw)
                record = {'path':name,'sha256':digest(raw),'status':'extracted'}
                if name.lower().endswith(('.txt','.kv','.vdf')):
                    try:
                        recipes, unresolved = explicit_recipes(raw, name)
                        report['recipes'].extend(recipes)
                        record.update(recipe_count=len(recipes), unresolved=unresolved)
                    except (ValueError, UnicodeError) as err:
                        record.update(parse_status='review_required', error=str(err))
                else:
                    record['parse_status'] = 'review_required'
                report['config_results'].append(record)
            except (OSError, ValueError) as err:
                report['config_results'].append({'path':name,'status':'error','error':str(err)})
    if vrf is not None:
        selected = [m for m in matches if m['status']=='unique'][:limit]
        for i, m in enumerate(selected, 1):
            print(f'[{i}/{len(selected)}] {m["category"]}: {m["name"]}', file=sys.stderr, flush=True)
            name = m['candidates'][0]
            if resources[name]['size'] > MAX_TEXTURE:
                m['status'] = 'size_limit'
                continue
            target = out/'game-assets'/m['category']/(m['id']+'.png')
            target.parent.mkdir(parents=True, exist_ok=True)
            try:
                raw = read_files(archive, [name])[name]
                with tempfile.TemporaryDirectory(prefix='midway-texture-') as tmp:
                    src = Path(tmp)/('texture.png' if name.endswith('.png') else 'texture.vtex_c')
                    src.write_bytes(raw)
                    dst = Path(tmp)/'converted.png'
                    if name.endswith('.png'):
                        shutil.copyfile(src, dst)
                    else:
                        subprocess.run([str(vrf), '-i', str(src), '-o', str(dst)], check=True,
                                       timeout=60, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
                    image = dst.read_bytes()
                    if not image.startswith(PNG) or len(image)>2_000_000:
                        raise ValueError('Not a supported size PNG')
                    target.write_bytes(image)
                m.update(status='exported', sha256=digest(image), output=target.relative_to(out).as_posix())
            except (OSError, ValueError, subprocess.SubprocessError) as err:
                m.update(status='conversion_error',error=str(err))
    write_json(out/'report.json', report)
    summary = {'config_candidates':len(config_names),'event_images':len(event_images),
               'texture_matches':{status:sum(m['status']==status for m in matches) for status in sorted({m['status'] for m in matches})},
               'explicit_recipes':len(report['recipes']), 'hero_pools':report['hero_pool_status'],
               'hero_portraits': {status: sum(m['category']=='hero' and m['status']==status for m in matches) for status in sorted({m['status'] for m in matches if m['category']=='hero'})}}
    print(json.dumps(summary, ensure_ascii=False))
    return report

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    source = parser.add_mutually_exclusive_group()
    source.add_argument('--vpk', type=Path)
    source.add_argument('--dota-path', type=Path)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--heroes-only', action='store_true', help='Only match and convert portraits of the 29 event heroes')
    parser.add_argument('--pool-items', action='store_true', help='Include 45 item and 22 relic IDs from the local game-pool snapshot')
    parser.add_argument('--only-id', action='append', default=[], help='Extract just this catalog ID; repeatable')
    parser.add_argument('--missing-from', type=Path, action='append', default=[], help='Skip exported IDs listed in a prior report for this exact VPK; repeatable')
    parser.add_argument('--configs', action='store_true', help='Extract candidate configs locally and parse supported explicit KV1 recipes')
    parser.add_argument('--vrf', type=Path, help='Optional installed Source2Viewer-CLI.exe path')
    parser.add_argument('--limit', type=int, default=500, help='Maximum unique texture conversions')
    args = parser.parse_args()
    if not 1<=args.limit<=1000:
        parser.error('--limit must be 1..1000')
    try:
        extract(args.vpk or locate_archive(args.dota_path), args.out, vrf=args.vrf, configs=args.configs, limit=args.limit, heroes_only=args.heroes_only,
                only_ids=args.only_id, previous_reports=args.missing_from, pool_items=args.pool_items)
    except (OSError, ValueError) as error:
        parser.exit(1, f'Extraction error: {error}\n')

if __name__ == '__main__':
    main()
