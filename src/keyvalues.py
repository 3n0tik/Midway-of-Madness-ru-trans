"""Strict reader/writer for flat Valve localization KeyValues files.

Values are kept in their wire representation (including literal \n and \").
This matches the strings in localization/english.json and translations.json.
"""
import re

LEX = re.compile(r'\s+|//[^\r\n]*|"(?:[^"\\\r\n]|\\[^\r\n])*"|[{}]')
QUOTED = re.compile(r'"(?:[^"\\\r\n]|\\[^\r\n])*"')

def decode(data):
    if data.startswith((b'\xff\xfe', b'\xfe\xff')):
        return data.decode('utf-16')
    return data.decode('utf-8-sig')

def lex(text):
    pos = 0
    while pos < len(text):
        match = LEX.match(text, pos)
        if not match:
            raise ValueError(f'Unsupported KeyValues syntax at character {pos}')
        token = match.group()
        pos = match.end()
        if not token.isspace() and not token.startswith('//'):
            yield token

def quoted(value):
    token = '"' + value + '"'
    if not QUOTED.fullmatch(token):
        raise ValueError('Unsafe or unsupported KeyValues string')
    return token

def parse(data):
    """Return language and tokens, rejecting duplicate or unexpected fields."""
    tokens = iter(lex(decode(data)))

    def take():
        try:
            return next(tokens)
        except StopIteration:
            raise ValueError('Unexpected end of KeyValues') from None

    def expect(value):
        if take().lower() != value.lower():
            raise ValueError(f'Expected {value}')

    def string(token):
        if not QUOTED.fullmatch(token):
            raise ValueError(f'Expected quoted string, got {token}')
        return token[1:-1]

    expect('"lang"')
    expect('{')
    language = None
    entries = None
    while True:
        key = take()
        if key == '}':
            break
        name = string(key).lower()
        if name == 'language' and language is None:
            language = string(take())
        elif name == 'tokens' and entries is None:
            expect('{')
            entries = {}
            while True:
                key = take()
                if key == '}':
                    break
                key = string(key)
                if key in entries:
                    raise ValueError(f'Duplicate localization key: {key}')
                entries[key] = string(take())
        else:
            raise ValueError(f'Unsupported or duplicate lang field: {name}')
    if next(tokens, None) is not None or not language or entries is None:
        raise ValueError('Invalid localization structure')
    return language, entries

def render(entries, language='russian'):
    """Serialize a new flat resource, UTF-8 BOM + CRLF; do not write files."""
    lines = ['"lang"', '{', '\t"Language"\t' + quoted(language), '\t"Tokens"', '\t{']
    lines += ['\t\t' + quoted(key) + '\t\t' + quoted(value)
              for key, value in entries.items()]
    lines += ['\t}', '}', '']
    return '\r\n'.join(lines).encode('utf-8-sig')
