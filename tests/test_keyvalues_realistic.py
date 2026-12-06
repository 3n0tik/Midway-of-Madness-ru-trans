import tempfile
import unittest
from pathlib import Path
from src.keyvalues import parse, render, quoted
from src.localization import compatible
from src.dota_extras import collect_extras, EN
from scripts.build import NAMES
from scripts.package import diagnose

class RealisticKeyValuesTests(unittest.TestCase):
    def test_literal_multiline_official_values_preserved(self):
        raw = ('"lang" { "Language" "russian" "Tokens" {'
               '"a" "строка 1\r\nстрока 2" // comment\n'
               '"b" "другая\nстрока" }}').encode('utf-8-sig')
        language, data = parse(raw)
        self.assertEqual(language, 'russian')
        self.assertEqual(data, {'a':'строка 1\r\nстрока 2','b':'другая\nстрока'})
        self.assertEqual(parse(render(data)), (language, data))

    def test_candidates_still_reject_literal_newlines(self):
        with self.assertRaises(ValueError):
            quoted('text\ntext')
        self.assertFalse(compatible(r'Hello\n', 'Привет\n'))

    def test_shared_duplicate_unrelated_key(self):
        raw = b'"lang" { "Language" "english" "Tokens" { "other" "1" "other" "2" "DOTA_DarkCarnival_Example" "New" }}'
        additions, report = collect_extras(raw, render({}), set(),
            {'DOTA_DarkCarnival_Example':'New'}, {'DOTA_DarkCarnival_Example':'Новое'})
        self.assertEqual(additions, {'DOTA_DarkCarnival_Example':'Новое'})
        with self.assertRaisesRegex(ValueError, 'Duplicate'):
            parse(raw)

    def test_selected_duplicate_rejected(self):
        raw = b'"lang" { "Language" "english" "Tokens" { "DOTA_DarkCarnival_Example" "1" "DOTA_DarkCarnival_Example" "2" }}'
        with self.assertRaisesRegex(ValueError, 'dota_english.txt.*Duplicate'):
            collect_extras(raw, render({}), set(), {}, {})

    def test_block_comments(self):
        raw = b'"lang" {/* comment */"Language" "english" "Tokens" {"x" "value // not a comment" /* another */}}'
        self.assertEqual(parse(raw), ('english', {'x':'value // not a comment'}))

    def test_diagnostics_include_resource_line_and_context(self):
        raw = b'"lang" {\n"Language" "english"\n"Tokens" { @ }}'
        with self.assertRaisesRegex(ValueError, 'example.txt: .*line 3.*context'):
            parse(raw, source='example.txt')

    def test_diagnose_reports_success_and_failure_independently(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp)
            (path/NAMES[0]).write_bytes(render({'x':'hi'}, 'english'))
            (path/NAMES[1]).write_bytes(b'"lang" { @ }')
            result = diagnose(path)
            self.assertTrue(result['resource/localization/'+NAMES[0]]['ok'])
            self.assertFalse(result['resource/localization/'+NAMES[1]]['ok'])
            self.assertIn(NAMES[1], result['resource/localization/'+NAMES[1]]['error'])
            self.assertEqual(sorted(p.name for p in path.iterdir()), sorted(NAMES))
