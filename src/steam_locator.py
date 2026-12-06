"""Locate Steam's Dota 2 installation for read-only access to localization."""
import os
from pathlib import Path
import re

ARCHIVE = Path('game/dota/pak01_dir.vpk')
RELATIVE_DOTA = Path('steamapps/common/dota 2 beta')
PATH_LINE = re.compile(r'^\s*"(?:path|[0-9]+)"\s+"((?:[^"\\]|\\.)*)"\s*(?://.*)?$', re.I | re.M)

def library_paths(vdf_text):
    """Extract absolute library paths from old and new libraryfolders.vdf."""
    for match in PATH_LINE.finditer(vdf_text):
        raw = match.group(1).replace('\\\\', '\\').replace('\\"', '"')
        # Numeric entries can also hold app IDs or metadata; skip nonpaths.
        if Path(raw).is_absolute():
            yield Path(raw)

def steam_roots():
    if os.name == 'nt':
        import winreg
        registry = (
            (winreg.HKEY_CURRENT_USER, r'Software\Valve\Steam', 'SteamPath'),
            (winreg.HKEY_LOCAL_MACHINE, r'SOFTWARE\WOW6432Node\Valve\Steam', 'InstallPath'),
            (winreg.HKEY_LOCAL_MACHINE, r'SOFTWARE\Valve\Steam', 'InstallPath'),
        )
        for hive, key, value in registry:
            try:
                with winreg.OpenKey(hive, key) as handle:
                    path, _ = winreg.QueryValueEx(handle, value)
                if isinstance(path, str) and path:
                    yield Path(path)
            except OSError:
                continue
        for env in ('ProgramFiles(x86)', 'ProgramFiles'):
            if os.environ.get(env):
                yield Path(os.environ[env])/'Steam'
    else:
        yield Path.home()/'.steam/steam'
        yield Path.home()/'.local/share/Steam'
        yield Path.home()/'.var/app/com.valvesoftware.Steam/.local/share/Steam'
        yield Path.home()/'Library/Application Support/Steam'

def find_archives(roots=None):
    """Return all discovered original directory archives, without writing."""
    found = set()
    for root in steam_roots() if roots is None else roots:
        root = Path(root)
        libraries = [root]
        config = root/'steamapps/libraryfolders.vdf'
        try:
            libraries.extend(library_paths(config.read_text(encoding='utf-8-sig')))
        except (OSError, UnicodeError):
            pass
        for library in libraries:
            candidate = (library/RELATIVE_DOTA/ARCHIVE).resolve()
            if candidate.is_file():
                found.add(candidate)
    return sorted(found)

def locate_archive(dota_path=None):
    if dota_path is not None:
        candidate = (Path(dota_path)/ARCHIVE).resolve()
        if not candidate.is_file():
            raise ValueError(f'Original Dota archive not found: {candidate}')
        return candidate
    found = find_archives()
    if not found:
        raise ValueError('Dota 2 not found. Specify --dota-path or --vpk.')
    if len(found) > 1:
        raise ValueError('Multiple Dota installations found; specify --dota-path: '
                         + ', '.join(str(p.parent.parent.parent) for p in found))
    return found[0]
