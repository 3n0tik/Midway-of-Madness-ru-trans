"""Match canonical Dota hero portrait resources, preferring full portraits to icons."""
HERO_KEYS = {
    "crystal-maiden": "crystal_maiden",
    "dark-seer": "dark_seer",
    "gyrocopter": "gyrocopter",
    "hoodwink": "hoodwink",
    "kunkka": "kunkka",
    "legion-commander": "legion_commander",
    "lina": "lina",
    "timbersaw": "shredder",
    "axe": "axe",
    "kez": "kez",
    "largo": "largo",
    "marci": "marci",
    "mirana": "mirana",
    "muerta": "muerta",
    "sniper": "sniper",
    "snapfire": "snapfire",
    "techies": "techies",
    "troll-warlord": "troll_warlord",
    "venomancer": "venomancer",
    "void-spirit": "void_spirit",
    "arc-warden": "arc_warden",
    "dazzle": "dazzle",
    "invoker": "invoker",
    "keeper-of-the-light": "keeper_of_the_light",
    "mars": "mars",
    "oracle": "oracle",
    "spirit-breaker": "spirit_breaker",
    "ursa": "ursa",
    "windranger": "windrunner"
}

# The resource names are candidates, not an assertion that the installed VPK has them.
# Keep priority groups distinct and never silently choose between two matches in one group.
def match_hero_portraits(resources):
    lookup = {}
    for path in resources:
        low = path.lower()
        if low.startswith('panorama/images/heroes/'):
            lookup.setdefault(low, []).append(path)
    matches = []
    for hero, key in HERO_KEYS.items():
        stems = ('npc_dota_hero_' + key, key)
        groups = (
            ('panorama/images/heroes/',),
            ('panorama/images/heroes/selection/',),
            ('panorama/images/heroes/icons/',),
        )
        candidates = []
        for folders in groups:
            possible = {path for folder in folders for stem in stems
                        for suffix in ('_png.vtex_c', '_psd.vtex_c', '.vtex_c', '.png')
                        for path in lookup.get(folder + stem + suffix, [])}
            if possible:
                candidates = sorted(possible)
                break
        matches.append({'id':hero,'category':'hero','name':hero,'candidates':candidates,
                        'status':'unique' if len(candidates)==1 else 'ambiguous' if candidates else 'missing'})
    return matches
