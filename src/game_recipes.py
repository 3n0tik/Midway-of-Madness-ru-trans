"""Conservative extraction of explicit KV1 recipe records; not a hero-pool parser."""
import re
from .keyvalues import decode

TOKEN = re.compile(r'\s+|//[^\r\n]*|/\*[\s\S]*?\*/|"(?:[^"\\\x00]|\\[^\x00])*"|[{}]|[^\s{}"\[\]#\x00]+')
ITEM = re.compile(r'item_[a-zA-Z0-9_]+')
REQUIREMENT = re.compile(r'item_[a-zA-Z0-9_]+\*?')

def parse_pairs(raw):
    text = decode(raw)
    tokens = []
    pos = 0
    while pos < len(text):
        match = TOKEN.match(text, pos)
        if not match:
            raise ValueError(f'Unsupported KV1 syntax at {pos} (includes/conditionals/KV3 require review)')
        token = match.group()
        pos = match.end()
        if token.isspace() or token.startswith(('//', '/*')):
            continue
        tokens.append(token)
        if len(tokens) > 400000:
            raise ValueError('Too many KV1 tokens')
    i = 0
    def scalar(t):
        return t[1:-1] if t.startswith('"') else t
    def block(nested=False, depth=0):
        nonlocal i
        if depth > 64:
            raise ValueError('KV1 nesting too deep')
        result = []
        while i < len(tokens):
            key = tokens[i]
            i += 1
            if key == '}':
                if not nested:
                    raise ValueError('Unexpected KV1 closing brace')
                return result
            if key == '{' or i >= len(tokens):
                raise ValueError('Invalid KV1 pair')
            value = tokens[i]
            i += 1
            if value == '}':
                raise ValueError('Missing KV1 value')
            result.append((scalar(key), block(True, depth+1) if value == '{' else scalar(value)))
        if nested:
            raise ValueError('Unclosed KV1 block')
        return result
    return block()

def explicit_recipes(raw, source):
    pairs = parse_pairs(raw)
    results, unresolved = [], []
    def walk(nodes, trail):
        for key, value in nodes:
            if not isinstance(value, list):
                continue
            fields = {}
            duplicate = False
            for k, v in value:
                if k.lower() in fields:
                    duplicate = True
                fields[k.lower()] = v
            if key.lower().startswith('item_recipe_') or 'itemresult' in fields:
                result = fields.get('itemresult')
                requirements = fields.get('itemrequirements')
                cost = fields.get('itemcost')
                location = '/'.join([*trail, key])
                if duplicate or not isinstance(result, str) or not ITEM.fullmatch(result) or not isinstance(requirements, list) or not requirements:
                    unresolved.append({'path': location, 'reason':'missing/ambiguous explicit recipe fields'})
                else:
                    routes = []
                    for _, route in requirements:
                        if not isinstance(route, str):
                            break
                        parts = [s.strip() for s in route.split(';')]
                        # Valve sometimes terminates the requirement list with a delimiter.
                        if parts and parts[-1] == '':
                            parts.pop()
                        if not parts or not all(REQUIREMENT.fullmatch(s) for s in parts):
                            break
                        routes.append(parts)
                    if len(routes) != len(requirements):
                        unresolved.append({'path': location, 'reason':'unsupported requirement syntax'})
                    else:
                        results.append({'recipe_id': key, 'result_id': result, 'alternatives': routes,
                                        'recipe_cost': int(cost) if isinstance(cost, str) and cost.isdecimal() else None,
                                        'source': source, 'path': location})
            walk(value, [*trail, key])
    walk(pairs, [])
    return results, unresolved
