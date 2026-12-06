"""Reader/writer for flat Valve localization KeyValues files.

Source values retain their wire representation, including actual multiline
strings and literal escapes. Newly authored translations still use the
stricter quoted() validation unless multiline=True is explicitly requested.
"""
import re

LEX = re.compile(r'\s+|//[^\r\n]*|/\*[\s\S]*?\*/|"(?:[^"\\\x00]|\\[^\x00])*"|[{}]')
QUOTED = re.compile(r'"(?:[^"\\\r\n\x00]|\\[^\r\n\x00])*"')
SOURCE_QUOTED = re.compile(r'"(?:[^"\\\x00]|\\[^\x00])*"')

def decode(data):
    if data.startswith((b'\xff\xfe', b'\xfe\xff')):
        return data.decode('utf-16')
    return data.decode('utf-8-sig')

def lex(text):
    pos = 0
    while pos < len(text):
        match = LEX.match(text, pos)
        if not match:
            line = text.count('\n', 0, pos) + 1
            col = pos - text.rfind('\n', 0, pos)
            context = text[max(0, pos-60):pos+100]
            raise ValueError(f'Unsupported KeyValues syntax at character {pos}, '
                             f'line {line}, column {col}; context: {context!r}')
        token = match.group()
        pos = match.end()
        if not token.isspace() and not token.startswith(('//', '/*')):
            yield token

def quoted(value, *, multiline=False):
    token = '"' + value + '"'
    pattern = SOURCE_QUOTED if multiline else QUOTED
    if not pattern.fullmatch(token):
        raise ValueError('Unsafe or unsupported KeyValues string')
    return token

def parse(data, *, source=None, key_filter=None):
    """Parse flat localization, optionally selecting only specified token keys.

    The entire input is syntax-checked. Only selected keys are retained and
    checked for duplicates; unrelated duplicates in shared dota files do not
    affect the event. Source names are attached to parsing errors.
    """
    try:
        return _parse(data, key_filter)
    except ValueError as error:
        if source is not None:
            raise ValueError(f'{source}: {error}') from error
        raise

def _parse(data, key_filter):
    tokens = iter(lex(decode(data)))

    def take():
        try:
            return next(tokens)
        except StopIteration:
            raise ValueError('Unexpected end of KeyValues') from None

    def expect(value):
        if take().lower() != value.lower():
            raise ValueError(f'Expected {value}')

    def string(token, *, multiline=False):
        pattern = SOURCE_QUOTED if multiline else QUOTED
        if not pattern.fullmatch(token):
            raise ValueError(f'Expected quoted string, got {token[:160]!r}')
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
                value = string(take(), multiline=True)
                if key_filter is not None and not key_filter(key):
                    continue
                if key in entries:
                    raise ValueError(f'Duplicate localization key: {key}')
                entries[key] = value
        else:
            raise ValueError(f'Unsupported or duplicate lang field: {name}')
    if next(tokens, None) is not None or not language or entries is None:
        raise ValueError('Invalid localization structure')
    return language, entries

def render(entries, language='russian'):
    """Serialize UTF-8 BOM, CRLF framing; preserve source value contents."""
    lines = ['"lang"', '{', '\t"Language"\t' + quoted(language), '\t"Tokens"', '\t{']
    lines += ['\t\t' + quoted(key) + '\t\t' + quoted(value, multiline=True)
              for key, value in entries.items()]
    lines += ['\t}', '}', '']
    return '\r\n'.join(lines).encode('utf-8-sig')
