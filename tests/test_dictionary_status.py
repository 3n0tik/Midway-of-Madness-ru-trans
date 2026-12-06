import json
from pathlib import Path
import tempfile
import unittest
from scripts.build import SECTION, NAMES
from scripts.package import package, dictionary_status, verify, MANIFEST
from src.keyvalues import render

class DictionaryStatusTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        root = Path(temp.name).resolve()
        source = root/'source'
        source.mkdir()
        (source/NAMES[0]).write_bytes(render({'x':'Hello'}, 'english'))
        (source/NAMES[1]).write_bytes(render({}))
        self.en, self.ru = root/'en.json', root/'ru.json'
        self.en.write_text(json.dumps({SECTION:{'x':'Hello'}}), encoding='utf-8')
        self.ru.write_text(json.dumps({SECTION:{'x':'Привет'}}), encoding='utf-8')
        self.pkg = root/'pkg'
        package(source, self.pkg, english=self.en, russian=self.ru)

    def check(self):
        return dictionary_status(self.pkg, english=self.en, russian=self.ru)

    def test_fresh_then_changed_dictionary(self):
        self.assertEqual(self.check()['state'], 'fresh')
        self.ru.write_text(json.dumps({SECTION:{'x':'Здравствуй'}}), encoding='utf-8')
        self.assertEqual(self.check(), {'state':'stale','changed_dictionaries':['russian']})

    def test_legacy_package(self):
        path = self.pkg/MANIFEST
        manifest = verify(self.pkg)
        del manifest['dictionary_sha256']
        path.write_text(json.dumps(manifest), encoding='utf-8')
        self.assertEqual(self.check()['state'], 'unknown')
        self.assertTrue(verify(self.pkg))

    def test_invalid_hash_metadata(self):
        path = self.pkg/MANIFEST
        manifest = verify(self.pkg)
        manifest['dictionary_sha256']['russian'] = 'bad'
        path.write_text(json.dumps(manifest), encoding='utf-8')
        with self.assertRaises(ValueError):
            verify(self.pkg)
