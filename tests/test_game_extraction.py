import struct
import tempfile
import unittest
import zlib
from pathlib import Path
from src.game_resource_index import list_resources
from src.game_recipes import explicit_recipes
from scripts.extract_game_data import config_candidate, matching_textures, safe_output

class GameExtractionTests(unittest.TestCase):
    def test_list_index_read_only(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp)/'sample_dir.vpk'
            raw = b'123'
            tree = b'txt\0scripts/npc\0npc_items\0'+struct.pack('<IHHIIH',zlib.crc32(raw),0,0x7fff,0,len(raw),0xffff)+b'\0\0\0'
            original=struct.pack('<7I',0x55aa1234,2,len(tree),len(raw),0,0,0)+tree+raw
            path.write_bytes(original)
            self.assertEqual(list_resources(path)['scripts/npc/npc_items.txt']['size'],3)
            self.assertEqual(path.read_bytes(),original)
            self.assertTrue(config_candidate('scripts/npc/npc_items.txt'))
            self.assertTrue(config_candidate('scripts/npc/dark_carnival/pool.vdata_c'))
            self.assertFalse(config_candidate('scripts/items/items_game.txt'))
            with self.assertRaises(ValueError):
                safe_output(Path(temp)/'steamapps'/'new',path)
    def test_explicit_recipes_preserve_duplicate_components_and_alternatives(self):
        raw=b'"DOTAAbilities" { "item_recipe_example" { "ItemResult" "item_example" "ItemCost" "500" "ItemRequirements" { "01" "item_a;item_a" "02" "item_b;item_c*" } } }'
        records, bad=explicit_recipes(raw,'sample.txt')
        self.assertEqual(bad,[])
        self.assertEqual(records[0]['alternatives'],[['item_a','item_a'],['item_b','item_c*']])
        self.assertEqual(records[0]['recipe_cost'],500)
        self.assertEqual(records[0]['result_id'],'item_example')
        with self.assertRaises(ValueError):
            explicit_recipes(b'#base "other.txt"','test')
    def test_no_guessed_texture(self):
        entry={'id':'dota_tooltip_ability_item_dark_carnival_relic_moon_glaive','category':'souvenir','english':'Nightsilver Glaive'}
        paths={'panorama/images/items/dark_carnival_relic_moon_glaive_png.vtex_c':{},'panorama/images/items/other_moon_glaive_png.vtex_c':{}}
        self.assertEqual(matching_textures([entry],paths)[0]['status'],'unique')
        paths['panorama/images/events/dark_carnival/item_dark_carnival_relic_moon_glaive_png.vtex_c']={}
        self.assertEqual(matching_textures([entry],paths)[0]['status'],'ambiguous')

    def test_recipe_trailing_semicolon(self):
        raw=b'"item_recipe_example" { "ItemResult" "item_example" "ItemRequirements" { "01" "item_a;item_b;" } }'
        recipes, unresolved=explicit_recipes(raw,'sample.txt')
        self.assertEqual(unresolved,[])
        self.assertEqual(recipes[0]['alternatives'],[['item_a','item_b']])

    def test_portrait_matching_prefers_full_and_handles_future_aliases(self):
        from src.hero_assets import match_hero_portraits
        paths = {p:{} for p in ['panorama/images/heroes/npc_dota_hero_axe_png.vtex_c',
                                'panorama/images/heroes/icons/npc_dota_hero_axe_png.vtex_c',
                                'panorama/images/heroes/npc_dota_hero_shredder_png.vtex_c',
                                'panorama/images/heroes/npc_dota_hero_windrunner_png.vtex_c']}
        matches = {m['id']:m for m in match_hero_portraits(paths)}
        self.assertEqual(len(matches),29)
        self.assertEqual(matches['axe']['candidates'],['panorama/images/heroes/npc_dota_hero_axe_png.vtex_c'])
        self.assertEqual(matches['timbersaw']['status'],'unique')
        self.assertEqual(matches['windranger']['status'],'unique')
        self.assertEqual(matches['arc-warden']['status'],'missing')
        paths['panorama/images/heroes/axe_png.vtex_c']={}
        self.assertEqual(next(m for m in match_hero_portraits(paths) if m['id']=='axe')['status'],'ambiguous')

    def test_event_ability_and_verified_souvenir_alias(self):
        ability={'id':'dota_tooltip_ability_shredder_whirling_death_dc','category':'ability','english':'Whirling Death'}
        souvenir={'id':'dota_tooltip_ability_item_dark_carnival_relic_whirlwind_rig','category':'souvenir','english':'Whirlwind Rig'}
        base='panorama/images/spellicons/shredder_whirling_death_png.vtex_c'
        event='panorama/images/spellicons/shredder/dark_carnival/shredder_whirling_death_dark_carnival_png.vtex_c'
        paths={base:{},'panorama/images/items/dark_carnival_game_mode/dark_carnival_relic_whirling_death_png.vtex_c':{}}
        a,b=matching_textures([ability,souvenir],paths)
        self.assertEqual(a['match_kind'],'base_ability_fallback')
        self.assertEqual(a['candidates'],[base])
        self.assertEqual(b['status'],'unique')
        self.assertEqual(b['match_kind'],'visually_verified_shared_ability_icon')
        self.assertEqual(b['candidates'],[base])
        only_saw = {'panorama/images/items/dark_carnival_game_mode/dark_carnival_relic_whirling_death_png.vtex_c':{}}
        self.assertEqual(matching_textures([souvenir],only_saw)[0]['status'],'missing')
        direct = 'panorama/images/items/dark_carnival_game_mode/dark_carnival_relic_whirlwind_rig_png.vtex_c'
        self.assertEqual(matching_textures([souvenir],{**paths,direct:{}})[0]['candidates'],[direct])
        paths[event]={}
        a=matching_textures([ability],paths)[0]
        self.assertEqual(a['match_kind'],'event_alias')
        self.assertEqual(a['candidates'],[event])

    def test_incremental_reports_and_explicit_ids(self):
        import json
        from scripts.extract_game_data import select_matches
        a={'id':'axe','category':'hero','status':'unique'}
        b={'id':'lina','category':'hero','status':'unique'}
        with tempfile.TemporaryDirectory() as temp:
            path=Path(temp)/'report.json'
            path.write_text(json.dumps({'schema':1,'directory_sha256':'test','texture_matches':[{**a,'status':'exported'}]}))
            self.assertEqual(select_matches([a,b],previous_reports=[path],archive_sha='test'),[b])
            self.assertEqual(select_matches([a,b],only_ids=['axe']),[a])
            with self.assertRaises(ValueError):
                select_matches([a,b],previous_reports=[path],archive_sha='other')
            with self.assertRaises(ValueError):
                select_matches([a,b],only_ids=['not-found'])

    def test_pool_entries_keep_existing_and_add_relics(self):
        from scripts.extract_game_data import pool_texture_entries
        existing={'id':'dota_tooltip_ability_item_a','category':'item','english':'A'}
        data='const data={"schema":1,"items":{"item_a":"A","item_b":"B"},"relics":{"item_dc_c":"C"}};'
        result=pool_texture_entries([existing],data)
        self.assertEqual(len(result),3)
        self.assertEqual(result[0],existing)
        self.assertEqual(result[2]['category'],'relic')
        matches=matching_textures(result,{'panorama/images/items/dc_c_png.vtex_c':{}})
        self.assertEqual(matches[2]['status'],'unique')
