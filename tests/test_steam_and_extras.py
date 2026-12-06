import json
from pathlib import Path
import tempfile
import unittest

from scripts.build import NAMES, SECTION
from scripts.package import package, status, EVENT_TXT
from src.dota_extras import collect_extras, EN, RU
from src.keyvalues import parse, render
from src.steam_locator import find_archives, locate_archive, library_paths, ARCHIVE, RELATIVE_DOTA

class SteamAndExtrasTests(unittest.TestCase):
    def test_find_multiple_libraries(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            steam = root/'steam'
            library = root/'games'
            config = steam/'steamapps/libraryfolders.vdf'
            config.parent.mkdir(parents=True)
            escaped = str(library).replace('\\','\\\\')
            config.write_text('"libraryfolders"\n{\n "1" {\n "path" "'+escaped+'"\n }\n}\n',
                              encoding='utf-8')
            dota = library/RELATIVE_DOTA
            original = dota/ARCHIVE
            original.parent.mkdir(parents=True)
            original.write_bytes(b'original')
            self.assertEqual(find_archives([steam]), [original.resolve()])
            self.assertEqual(locate_archive(dota), original.resolve())
            self.assertEqual(original.read_bytes(), b'original')

    def test_old_library_paths(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            escaped = str(root).replace('\\','\\\\')
            text = '"0" "'+escaped+'"\n"1" "570"\n'
            self.assertEqual(list(library_paths(text)), [root])

    def test_missing_dota_path(self):
        with tempfile.TemporaryDirectory() as temp:
            with self.assertRaises(ValueError):
                locate_archive(Path(temp))

    def test_extras_only_allowed_missing_and_compatible(self):
        en = {'DOTA_HUD_BlessingChosen':'Blessed {s:name}',
              'DOTA_HUD_UnknownBlessing':'Unknown?',
              'DOTA_DarkCarnival_Round':'Round',
              'DOTA_DarkCarnival_WhackAMole_X':'Mole',
              'Unrelated':'Other',
              'DOTA_DarkCarnival_Existing':'Existing',
              'DOTA_DarkCarnival_Old':'New'}
        ru = {'DOTA_HUD_UnknownBlessing':'Неизвестно'}
        ref = dict(en, DOTA_DarkCarnival_Old='Old')
        tr = {key:'Перевод' for key in en}
        tr['DOTA_HUD_BlessingChosen'] = 'Благословлён {s:name}'
        additions, report = collect_extras(render(en,'english'),render(ru),
                                            {'DOTA_DarkCarnival_Existing'},ref,tr)
        self.assertEqual(additions, {'DOTA_HUD_BlessingChosen':'Благословлён {s:name}',
                                     'DOTA_DarkCarnival_Round':'Перевод'})
        self.assertEqual(report['counts']['official'],1)
        self.assertEqual(report['counts']['stale'],1)

    def test_package_extra_keys_and_freshness(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            source = root/'source'
            source.mkdir()
            (source/NAMES[0]).write_bytes(render({'a':'Hello'},'english'))
            (source/NAMES[1]).write_bytes(render({}))
            (source/EN.rsplit('/',1)[-1]).write_bytes(render({'DOTA_HUD_UnknownBlessing':'Unknown?'},'english'))
            (source/RU.rsplit('/',1)[-1]).write_bytes(render({}))
            reference = root/'en.json'
            translations = root/'ru.json'
            reference.write_text(json.dumps({SECTION:{'a':'Hello'},'dota':{'DOTA_HUD_UnknownBlessing':'Unknown?'}}),encoding='utf-8')
            translations.write_text(json.dumps({SECTION:{'a':'Привет'},'dota':{'DOTA_HUD_UnknownBlessing':'Неизвестно?'}}),encoding='utf-8')
            out = root/'output'
            manifest = package(source,out,english=reference,russian=translations,dota_keys=True)
            self.assertTrue(manifest['requested_dota_keys'])
            self.assertEqual(parse((out/EVENT_TXT).read_bytes())[1],
                             {'a':'Привет','DOTA_HUD_UnknownBlessing':'Неизвестно?'})
            self.assertEqual(status(out,source)['state'],'fresh')
            (source/RU.rsplit('/',1)[-1]).write_bytes(render({'DOTA_HUD_UnknownBlessing':'Официальный'}))
            self.assertEqual(status(out,source)['state'],'stale')
