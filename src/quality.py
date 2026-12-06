"""Conservative translation of exact, standalone UI labels and read-only audit."""
import re
from .keyvalues import parse

LABELS = {
    'cooldown': 'Перезарядка', 'cooldown reduction': 'Сокращение перезарядки',
    'mana cost': 'Расход маны', 'mana cost reduction': 'Снижение расхода маны',
    'damage': 'Урон', 'attack damage': 'Урон от атак', 'attack speed': 'Скорость атаки',
    'movement speed': 'Скорость передвижения', 'cast range': 'Дальность применения',
    'attack range': 'Дальность атаки', 'duration': 'Длительность',
    'area of effect': 'Радиус действия', 'radius': 'Радиус',
    'spell amplification': 'Усиление заклинаний', 'spell damage': 'Урон заклинаний',
    'health': 'Здоровье', 'mana': 'Мана', 'health regeneration': 'Восстановление здоровья',
    'mana regeneration': 'Восстановление маны', 'armor': 'Броня',
    'magic resistance': 'Сопротивление магии', 'status resistance': 'Сопротивление эффектам',
    'strength': 'Сила', 'agility': 'Ловкость', 'intelligence': 'Интеллект',
    'all attributes': 'Все атрибуты', 'evasion': 'Уклонение',
    'lifesteal': 'Вампиризм', 'spell lifesteal': 'Вампиризм от заклинаний',
    'projectile speed': 'Скорость снаряда', 'charges': 'Заряды',
    'critical strike': 'Критический удар', 'critical damage': 'Критический урон',
    'healing': 'Лечение', 'heal amplification': 'Усиление лечения',
    'damage reduction': 'Снижение урона', 'bonus damage': 'Дополнительный урон',
    'slow': 'Замедление', 'stun duration': 'Длительность оглушения',
    'debuff duration': 'Длительность отрицательных эффектов',
    'buff duration': 'Длительность положительных эффектов',
    'gold': 'Золото', 'experience': 'Опыт',
}
# Restrict automatic translation to event UI and characteristic fields, never
# arbitrary ability names, lore, full descriptions or general Dota keys.
UI_KEY = re.compile(r'^(?:dark_?carnival_|dota_dark_?carnival_)|'
                    r'^dota_tooltip_ability_.*_(?:cooldown|mana_?cost|manacost|'
                    r'attack_speed|cast_range|damage|duration|radius|armor)$', re.I)
EVENT_SHARED = re.compile(r'^(?:dark_?carnival_|dota_dark_?carnival_)', re.I)
LATIN = re.compile(r'[A-Za-z]{2,}')
CYRILLIC = re.compile(r'[А-Яа-яЁё]')
FORMATTING = re.compile(r'%[A-Za-z_][A-Za-z_0-9]*%{1,3}|\{[^{}]+\}|<[^<>]+>|\$[A-Za-z_]\w*|\\n|%s[0-9]+')

def exact_label(key, source):
    if not UI_KEY.search(key):
        return None
    match = re.fullmatch(r'([A-Za-z]+(?: [A-Za-z]+)*)(:?)', source)
    if not match:
        return None
    label, colon = match.groups()
    translated = LABELS.get(label.lower())
    if not translated:
        return None
    return (translated.upper() if label.isupper() else translated) + colon

def latin_only(value):
    clean = FORMATTING.sub('', value)
    return bool(LATIN.search(clean) and not CYRILLIC.search(clean))

def english_candidates(entries):
    return [{'key': key, 'value': value} for key, value in entries.items()
            if latin_only(value)]

def shared_candidates(raw_en, raw_ru):
    # All selected keys are read, never exported wholesale. Scope the scan by
    # key to avoid duplicate unrelated tokens in the shared resources.
    relevant = re.compile(r'dark_?carnival|augment|plague_ward|cooldown|mana_?cost|manacost|'
                          r'attack_speed|cast_range|damage|duration|armor|radius', re.I)
    _, en = parse(raw_en, key_filter=relevant.search)
    _, ru = parse(raw_ru, key_filter=relevant.search)
    rows = []
    for key, value in en.items():
        normalized = value.rstrip(':').lower()
        if normalized in LABELS or normalized == 'plague ward':
            rows.append({'key': key, 'english': value, 'official_russian': ru.get(key),
                         'event_scoped': bool(EVENT_SHARED.match(key))})
    return rows
