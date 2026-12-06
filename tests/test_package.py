import hashlib
import json
from pathlib import Path
import struct
import tempfile
import unittest

from scripts.build import NAMES, SECTION
from scripts.package import package, verify, status, INDEX, CHUNK, MANIFEST, TEMPLATE, SUB_TXT
from src.keyvalues import render, parse
from src.subtitles import EN, RU
from src.vpk_writer import EVENT, SUBTITLES, encode_package, BLOCK

class PackageTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.source = self.root/'source'
        self.source.mkdir()
        (self.source/NAMES[0]).write_bytes(render({'x':'Damage %x%', 'y':'Hello'}, 'english'))
        (self.source/NAMES[1]).write_bytes(render({'y':'Привет'}))
        self.english = self.root/'en.json'
        self.russian = self.root/'ru.json'
        self.dictionary = self.root/'sub.json'
        self.english.write_text(json.dumps({SECTION: {'x':'Damage %x%'}}), encoding='utf-8')
        self.russian.write_text(json.dumps({SECTION: {'x':'Урон %x%'}}), encoding='utf-8')
        self.dictionary.write_text(json.dumps({'english': {}, 'russian': {}}), encoding='utf-8')
        self.output = self.root/'package'

    def make(self, **kwargs):
        return package(self.source, self.output, english=self.english,
                       russian=self.russian, subtitle_dictionary=self.dictionary, **kwargs)

    def test_build_verify_status(self):
        manifest = self.make()
        self.assertEqual(manifest['resources'], [EVENT])
        self.assertEqual(manifest, verify(self.output))
        self.assertEqual(status(self.output, self.source)['state'], 'fresh')
        (self.source/NAMES[0]).write_bytes(render({'x':'Changed', 'y':'Hello'}, 'english'))
        self.assertEqual(status(self.output, self.source)['state'], 'stale')
        with self.assertRaises(ValueError):
            self.make()

    def test_subtitle_template_without_translations(self):
        (self.source/EN.rsplit('/',1)[-1]).write_bytes(render({'line':'Hello!'}, 'english'))
        manifest = self.make(subtitles=True)
        self.assertEqual(manifest['resources'], [EVENT])
        self.assertEqual(json.loads((self.output/TEMPLATE).read_text(encoding='utf-8')),
                         {'english':{'line':'Hello!'}, 'russian':{'line':''}})
        self.assertFalse((self.output/SUB_TXT).exists())

    def test_two_resources_and_official_subtitles(self):
        (self.source/EN.rsplit('/',1)[-1]).write_bytes(render({'a':'Hello!', 'b':'Bye!'}, 'english'))
        (self.source/RU.rsplit('/',1)[-1]).write_bytes(render({'b':'До встречи!'}))
        self.dictionary.write_text(json.dumps({'english':{'a':'Hello!', 'b':'Bye!'},
                                                'russian':{'a':'Привет!', 'b':'Пока!'}}), encoding='utf-8')
        manifest = self.make(subtitles=True)
        self.assertEqual(set(manifest['resources']), {EVENT, SUBTITLES})
        self.assertEqual(parse((self.output/SUB_TXT).read_bytes())[1],
                         {'a':'Привет!', 'b':'До встречи!'})
        self.assertEqual(manifest, verify(self.output))

    def test_tamper_index_or_chunk(self):
        self.make()
        for name in (INDEX, CHUNK):
            path = self.output/name
            original = path.read_bytes()
            path.write_bytes(original[:-1] + bytes([original[-1] ^ 1]))
            with self.assertRaises(ValueError):
                verify(self.output)
            path.write_bytes(original)
        self.assertEqual(verify(self.output)['resources'], [EVENT])

    def test_no_extra_resources(self):
        data = render({'x':'Текст'})
        with self.assertRaises(ValueError):
            encode_package({EVENT:data, 'scripts/other.txt':data})
        with self.assertRaises(ValueError):
            encode_package({EVENT:render({'x':'English'}, 'english')})

    def test_v2_header_and_hashes(self):
        data = render({'long':'я'*(BLOCK//2+100)})
        index, chunk = encode_package({EVENT:data})
        magic, version, tree_size, embed, hashes, other, signature = struct.unpack_from('<7I', index)
        self.assertEqual((magic, version, embed, hashes, other, signature),
                         (0x55AA1234, 2, 0, 56, 48, 0))
        start = 28+tree_size
        self.assertEqual(index[start+hashes:start+hashes+16], hashlib.md5(index[28:start]).digest())
        self.assertEqual(index[start+hashes+16:start+hashes+32], hashlib.md5(index[start:start+hashes]).digest())
        self.assertEqual(index[-16:], hashlib.md5(index[:-16]).digest())
        for record in range(2):
            archive, kind, offset, length = struct.unpack_from('<HHII', index, start+28*record)
            self.assertEqual((archive, kind, offset), (0,0,BLOCK*record))
            self.assertEqual(index[start+28*record+12:start+28*record+28],
                             hashlib.md5(chunk[offset:offset+length]).digest())

    def test_refuse_game_output(self):
        with self.assertRaises(ValueError):
            package(self.source, self.root/'steamapps'/'new',
                    english=self.english, russian=self.russian)

    def test_invalid_subtitle_no_output(self):
        (self.source/EN.rsplit('/',1)[-1]).write_bytes(b'broken')
        with self.assertRaises(ValueError):
            self.make(subtitles=True)
        self.assertFalse(self.output.exists())

    def test_invalid_manifest_paths(self):
        self.make()
        path = self.output/MANIFEST
        manifest = json.loads(path.read_text(encoding='utf-8'))
        manifest['files']['../outside.txt'] = {'size':0, 'sha256':''}
        path.write_text(json.dumps(manifest), encoding='utf-8')
        with self.assertRaises(ValueError):
            verify(self.output)
