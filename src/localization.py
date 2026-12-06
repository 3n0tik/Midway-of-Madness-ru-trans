"""Conservative merge: official Russian first, then reviewed translations."""
from collections import Counter
import re
from .keyvalues import quoted
from .quality import exact_label

# Preserve case and multiplicity of parameters, tags and wire line breaks.
TOKEN = re.compile(r'%[A-Za-z_][A-Za-z_0-9]*%{1,3}|\{[sdt]:[^{}]+\}|<[^<>]+>|\\n|[%+\-]*\$[A-Za-z_]\w*|%s[0-9]+')
TAG = re.compile(r'<[^<>]+>')

def compatible(source, candidate):
    try:
        quoted(candidate)
    except ValueError:
        return False
    return (Counter(TOKEN.findall(source)) == Counter(TOKEN.findall(candidate))
            and TAG.findall(source) == TAG.findall(candidate))

def merge(current_en, official_ru, reference_en, translations):
    result = dict(official_ru)
    counts = Counter()
    issues = []
    for key, source in current_en.items():
        official = official_ru.get(key)
        candidate = translations.get(key)
        if official and official.strip() and official != source:
            status = 'official'
            result[key] = official
        elif not source.strip():
            status = 'empty'
            result[key] = source
        elif (candidate is None or not candidate.strip() or candidate == source) and exact_label(key, source):
            status = 'translated'
            result[key] = exact_label(key, source)
        elif candidate is None or not candidate.strip():
            status = 'missing'
            result[key] = source
        elif reference_en.get(key) != source:
            status = 'stale'
            result[key] = source
        elif not compatible(source, candidate):
            status = 'invalid'
            result[key] = source
        elif candidate == source:
            status = 'unchanged'
            result[key] = source
        else:
            status = 'translated'
            result[key] = candidate
        counts[status] += 1
        if status in ('missing', 'stale', 'invalid', 'unchanged'):
            issues.append({'key': key, 'status': status, 'english': source})
    counts['official_only'] = len(official_ru.keys() - current_en.keys())
    return result, dict(counts), issues
