import unittest
from scripts.build_web import catalog, plain

class WebCatalogTests(unittest.TestCase):
    def test_pairs_categories_case_and_fallback(self):
        en = {'DOTA_Tooltip_Ability_item_dark_carnival_relic_example':'Example',
              'DOTA_Tooltip_ability_item_dark_carnival_relic_example_Description':'Gain %power%<br>damage',
              'DOTA_Tooltip_ability_item_dc_test':'Item',
              'DOTA_Tooltip_ability_item_dc_test_Description':'Description',
              'DOTA_Tooltip_ability_item_dark_carnival_affix_test':'Augment',
              'DOTA_Tooltip_ability_item_dark_carnival_affix_test_Description':'Boost',
              'DOTA_Tooltip_ability_axe_test':'Skill',
              'DOTA_Tooltip_ability_axe_test_Description':'Skill description',
              'DOTA_Tooltip_ability_item_dc_orphan':'Orphan'}
        ru = {'dota_tooltip_ability_item_dark_carnival_relic_example':'Пример',
              'dota_tooltip_ability_item_dark_carnival_relic_example_description':'Потерянный параметр'}
        result = catalog(en, ru)
        self.assertEqual(len(result), 4)
        self.assertEqual({e['category'] for e in result}, {'souvenir','item','augment','ability'})
        souvenir = next(e for e in result if e['category']=='souvenir')
        self.assertEqual(souvenir['name'], 'Пример')
        self.assertEqual(souvenir['description'], 'Gain %power%\ndamage')
        self.assertTrue(souvenir['unresolved'])
        self.assertTrue(souvenir['englishFallback'])

    def test_plain_and_conflict(self):
        self.assertEqual(plain('<b>Test</b><br>&amp;'), 'Test\n&')
        with self.assertRaises(ValueError):
            catalog({'A':'1','a':'2'}, {})
