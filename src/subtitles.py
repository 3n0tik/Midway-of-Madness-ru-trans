"""Prepare and merge event subtitles without importing a third-party dictionary."""
from .keyvalues import parse, render
from .localization import merge, compatible

EN = 'resource/subtitles/subtitles_event_dark_carnival_pve_english.txt'
RU = 'resource/subtitles/subtitles_event_dark_carnival_pve_russian.txt'

def build_subtitles(raw_en, raw_ru=None, dictionary=None):
    """Return payload (or None), report, and editable bilingual template.

    Only pack subtitles when at least one of our translations can be applied.
    Official subtitles are preserved if present; never replace them just to
    repack an English-only resource.
    """
    language, en = parse(raw_en, source=EN)
    if language.lower() != 'english' or not en:
        raise ValueError('Expected nonempty English subtitle resource')
    official = {}
    if raw_ru is not None:
        language, official = parse(raw_ru, source=RU)
        if language.lower() != 'russian':
            raise ValueError('Expected Russian subtitle resource')
    dictionary = dictionary or {'english': {}, 'russian': {}}
    if set(dictionary) != {'english', 'russian'}:
        raise ValueError('Subtitle dictionary must contain english and russian sections')
    reference, translations = dictionary['english'], dictionary['russian']
    merged, counts, issues = merge(en, official, reference, translations)
    # Template keeps existing exact-match, technically valid translations.
    # Stale/invalid entries remain in the original dictionary for human review.
    template = {'english': en, 'russian': {}}
    for key, source in en.items():
        candidate = translations.get(key, '')
        template['russian'][key] = (candidate if reference.get(key) == source
                                    and compatible(source, candidate) else '')
    packed = counts.get('translated', 0) > 0
    payload = render(merged) if packed else None
    if payload is not None and parse(payload) != ('russian', merged):
        raise ValueError('Subtitle round-trip check failed')
    report = {'english_keys': len(en), 'official_russian_keys': len(official),
              'counts': counts, 'issues': issues, 'packed': packed,
              'obsolete_reference_keys': sorted(reference.keys() - en.keys())}
    return payload, report, template
