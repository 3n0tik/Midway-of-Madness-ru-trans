import unittest
from src.quality import exact_label, latin_only, shared_candidates
from src.localization import merge
from src.keyvalues import render
from src.dota_extras import collect_extras

class QualityTests(unittest.TestCase):
    def test_labels(self):
        self.assertEqual(exact_label('DarkCarnival_AugmentCooldown', 'COOLDOWN:'), 'ПЕРЕЗАРЯДКА:')
        self.assertEqual(exact_label('DarkCarnival_AugmentManaCost', 'MANA COST'), 'РАСХОД МАНЫ')
        self.assertIsNone(exact_label('DOTA_Tooltip_ability_venomancer_plague_ward', 'Plague Ward'))
        self.assertIsNone(exact_label('unrelated', 'COOLDOWN'))
        self.assertIsNone(exact_label('DarkCarnival_Test', 'COOLDOWN: -8%'))

    def test_merge_and_official_priority(self):
        key = 'DarkCarnival_AugmentCooldown'
        en = {key: 'COOLDOWN'}
        merged, counts, _ = merge(en, {}, {}, {})
        self.assertEqual(merged[key], 'ПЕРЕЗАРЯДКА')
        self.assertEqual(counts['translated'], 1)
        self.assertEqual(merge(en, {key: 'Откат'}, {}, {})[0][key], 'Откат')

    def test_shared_only_event_scope(self):
        en = {'DarkCarnival_AugmentManaCost': 'MANA COST', 'General_mana_cost': 'MANA COST'}
        raw_en, raw_ru = render(en, 'english'), render({})
        additions, _ = collect_extras(raw_en, raw_ru, set(), {}, {})
        self.assertEqual(additions, {'DarkCarnival_AugmentManaCost': 'РАСХОД МАНЫ'})
        self.assertEqual(len(shared_candidates(raw_en, raw_ru)), 2)

    def test_audit(self):
        self.assertTrue(latin_only('Plague Ward'))
        self.assertTrue(latin_only('COOLDOWN: -8%'))
        self.assertFalse(latin_only('{s:value}'))
        self.assertFalse(latin_only('%AbilityCooldown%'))
        self.assertFalse(latin_only('Урон от Plague Ward'))
