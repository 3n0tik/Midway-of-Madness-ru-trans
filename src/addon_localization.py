"""Read and translate the event's loose localization after the December update.

The addon's tokens stay separate from the base event resource: Valve uses
some identical keys with different values in the two files.
"""
import hashlib
from pathlib import Path

from .keyvalues import parse, render
from .localization import merge
from .quality import english_candidates
from .vpk_reader import MAX_RESOURCE

DIRECTORY = Path('dota_addons/dark_carnival/resource')
EN_NAME = 'addon_english.txt'
RU_NAME = 'addon_russian.txt'
EN = (DIRECTORY/EN_NAME).as_posix()
RU = (DIRECTORY/RU_NAME).as_posix()
SOURCES = (EN, RU)
SECTION = 'dark_carnival_game_mode'
ADDON_SECTION = 'dark_carnival_addon'


def read_addon_inputs(source, *, vpk=False):
    """Return the optional, complete EN/RU pair from this installation only."""
    source = Path(source)
    if vpk:
        # A standalone archive must not cause unrelated sibling files to be read.
        if (source.name.lower() != 'pak01_dir.vpk'
                or source.parent.name.lower() != 'dota'
                or source.parent.parent.name.lower() != 'game'):
            return {}
        directory = source.parent.parent/DIRECTORY
    else:
        # --source-dir accepts the two additional extracted files beside base EN/RU.
        directory = source
    paths = {EN: directory/EN_NAME, RU: directory/RU_NAME}
    present = {key for key, path in paths.items() if path.exists()}
    if not present:
        return {}
    if present != set(SOURCES):
        missing = ', '.join(paths[key].name for key in SOURCES if key not in present)
        raise ValueError(f'Incomplete Dark Carnival addon localization: missing {missing}')
    raw = {}
    for key, path in paths.items():
        if not path.is_file() or path.stat().st_size > MAX_RESOURCE:
            raise ValueError(f'Invalid addon localization file: {path}')
        raw[key] = path.read_bytes()
    if vpk:
        # Our installed translation must never become the "official Russian"
        # baseline on a subsequent build. Ownership and backup hashes are checked.
        from .addon_install import original_russian
        raw[RU] = original_russian(source, raw[RU])
    return raw


def build_addon(raw, english, russian):
    """Build a separate Russian TXT using the same conservative merge policy."""
    if EN not in raw and RU not in raw:
        return None, None
    en_language, en = parse(raw[EN], source=EN)
    ru_language, ru = parse(raw[RU], source=RU)
    if en_language.lower() != 'english' or ru_language.lower() != 'russian':
        raise ValueError('Addon input language mismatch')
    if not en:
        raise ValueError('English addon localization contains no tokens')
    reference = {**english.get(SECTION, {}), **english.get(ADDON_SECTION, {})}
    translations = {**russian.get(SECTION, {}), **russian.get(ADDON_SECTION, {})}
    merged, counts, issues = merge(en, ru, reference, translations)
    payload = render(merged)
    if parse(payload) != ('russian', merged):
        raise ValueError('Addon localization failed round-trip validation')
    report = {
        'section': 'dark_carnival_addon', 'english_keys': len(en),
        'official_russian_keys': len(ru), 'output_keys': len(merged),
        'counts': counts, 'issues': issues,
        'source_sha256': {key: hashlib.sha256(raw[key]).hexdigest() for key in SOURCES},
        'output_sha256': hashlib.sha256(payload).hexdigest(),
        'latin_only': english_candidates(merged),
    }
    return payload, report


def require_complete_sources(base_english, addon_raw):
    """Do not silently build just the HUD from a post-migration installation."""
    _, entries = parse(base_english)
    has_event_ui = ('DarkCarnival_Hud_Souvenirs' in entries
                    and 'DarkCarnival_HeroSelect_RecentChanges_Notes_1_Header' in entries)
    has_descriptions = any(key.lower().startswith('dota_tooltip_ability_item_dark_carnival_relic_')
                           and key.lower().endswith('_description') for key in entries)
    if has_event_ui and not has_descriptions and EN not in addon_raw:
        raise ValueError('Dark Carnival descriptions moved to addon_english.txt and addon_russian.txt. '
                         'Select the original game/dota/pak01_dir.vpk inside the installed game, '
                         'or include both addon files in --source-dir.')
