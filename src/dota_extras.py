"""Select additional event-only keys from the shared dota localization resources.

The generated package still contains only the event resource, never the entire
dota_russian.txt. Existing event keys and official general translations win.
"""
import re
from .keyvalues import parse
from .localization import compatible
from .quality import exact_label, EVENT_SHARED

EN = 'resource/localization/dota_english.txt'
RU = 'resource/localization/dota_russian.txt'
EVENT_KEY = re.compile(r'^(?:DOTA_HUD_(?:BlessingChosen|UnknownBlessing)$|DOTA_DarkCarnival_(?!WhackAMole)|Dark_?Carnival_)', re.I)

def collect_extras(raw_en, raw_ru, event_keys, reference, translations):
    language, en = parse(raw_en, source=EN, key_filter=EVENT_KEY.match)
    ru_language, ru = parse(raw_ru, source=RU, key_filter=EVENT_KEY.match)
    if language.lower() != 'english' or ru_language.lower() != 'russian':
        raise ValueError('Shared dota resource language mismatch')
    additions = {}
    counts = {'translated': 0, 'official': 0, 'missing': 0,
              'stale': 0, 'invalid': 0, 'unchanged': 0}
    issues = []
    for key, source in en.items():
        if not EVENT_KEY.match(key) or key in event_keys or not source.strip():
            continue
        official = ru.get(key)
        candidate = translations.get(key)
        if official and official.strip() and official != source:
            state = 'official'
        elif (not candidate or not candidate.strip() or candidate == source) and EVENT_SHARED.match(key) and exact_label(key, source):
            state = 'translated'
            additions[key] = exact_label(key, source)
        elif not candidate or not candidate.strip():
            state = 'missing'
        elif reference.get(key) != source:
            state = 'stale'
        elif not compatible(source, candidate):
            state = 'invalid'
        elif source == candidate:
            state = 'unchanged'
        else:
            state = 'translated'
            additions[key] = candidate
        counts[state] += 1
        if state not in ('translated', 'official'):
            issues.append({'key': key, 'status': state, 'english': source})
    return additions, {'counts': counts, 'issues': issues}
