"""UI-independent actions for the offline desktop manager."""
from datetime import datetime
import json
from pathlib import Path
from uuid import uuid4

from scripts.package import package, verify, status as source_status, REPORT, dictionary_status
from src.steam_locator import locate_archive
from src.release_check import check_releases
from src.exe_update import download_update
from src.game_install import deploy_game, game_status
from src.install_audit import audit_install
from src.sandbox_install import deploy, status as deployment_status

def selected_archive(value=''):
    if value.strip():
        path = Path(value.strip()).expanduser()
        if path.is_file() and path.name.lower() == 'pak01_dir.vpk':
            return path.resolve()
        return locate_archive(path)
    return locate_archive()

def selected_package(value):
    if not value.strip():
        raise ValueError('Сначала соберите или выберите папку пакета.')
    return Path(value.strip()).expanduser()

def summarize(folder):
    folder = Path(folder)
    manifest = verify(folder)
    report = json.loads((folder/REPORT).read_text(encoding='utf-8'))
    return {'package': str(folder.resolve()), 'verified': True,
            'resources': manifest['resources'], 'event': report['counts'],
            'extra': report.get('dota_extras', {}).get('counts', {}),
            'addon': report.get('addon', {}).get('counts', {}),
            'subtitles': report.get('subtitles', {}).get('counts', {}),
            'quality': {'latin_only': len(report['quality']['latin_only']) if 'quality' in report else None,
                        'addon_latin_only': len(report.get('addon', {}).get('latin_only', [])),
                        'shared_candidates': len(report.get('quality', {}).get('shared_label_candidates', []))}}

def run_action(action, *, archive='', folder='', subtitles=True, dota_keys=True,
               dry_run=False, home=None, confirmed=False, expected_tag=None):
    """UI-independent actions. Game writes only through the explicit opt-in manager."""
    home = Path.home() if home is None else Path(home)
    target = home/'MidwayInstallTest'
    if action == 'releases':
        return check_releases()
    if action == 'download_update':
        return download_update(home, expected_tag=expected_tag)
    if action == 'game_audit':
        return audit_install(selected_archive(archive), selected_package(folder), home)
    if action == 'game_status':
        return game_status(selected_archive(archive), selected_package(folder) if folder.strip() else None)
    if action in ('game_install', 'game_remove'):
        return deploy_game(action[5:], selected_archive(archive),
                           selected_package(folder) if action == 'game_install' else None,
                           dry_run=dry_run, confirmed=confirmed)
    if action == 'locate':
        return {'archive': str(selected_archive(archive))}
    if action == 'build':
        source = selected_archive(archive)
        name = 'MidwayPackage-' + datetime.now().strftime('%Y%m%d-%H%M%S') + '-' + uuid4().hex[:8]
        output = home/'MidwayBuilds'/name
        package(source, output, vpk=True, subtitles=subtitles, dota_keys=dota_keys)
        return summarize(output)
    if action == 'verify':
        return summarize(selected_package(folder))
    if action == 'dictionaries':
        return dictionary_status(selected_package(folder))
    if action == 'freshness':
        return source_status(selected_package(folder), selected_archive(archive), vpk=True)
    if action == 'status':
        return deployment_status(target, selected_package(folder) if folder.strip() else None)
    if action in ('install', 'update', 'remove'):
        source = None if action == 'remove' else selected_package(folder)
        return deploy(action, target, source, dry_run=dry_run)
    raise ValueError('Unknown action')
