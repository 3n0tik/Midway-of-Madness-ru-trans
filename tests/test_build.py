import json
import struct
import tempfile
import unittest
import zlib
from pathlib import Path
from src.keyvalues import parse, render
from src.localization import merge
from src.vpk_reader import read_files
from scripts.build import build, NAMES, RESOURCES, SECTION, safe_output

class BuilderTests(unittest.TestCase):
    def test_roundtrip(self):
        data = {'a': r'Line\nwith \"quotes\"', 'b': 'Русский текст {s:name}'}
        self.assertEqual(parse(render(data)), ('russian', data))
        self.assertEqual(parse(render(data).decode('utf-8-sig').encode('utf-16')),
                         ('russian', data))

    def test_reject_duplicate_and_unclosed(self):
        with self.assertRaises(ValueError):
            parse(b'"lang" {"Language" "english" "Tokens" {"x" "1" "x" "2"}}')
        with self.assertRaises(ValueError):
            parse(b'"lang" {"Language" "english" "Tokens" {"x" "1"}')

    def test_merge_precedence_stale_missing_invalid(self):
        en = {'a':'New %x%', 'b':'Same', 'c':'New', 'd':'Text %x%', 'e':'Only', 'f':'Hello'}
        ru = {'a':'Официальный %x%', 'b':'Same', 'extra':'Сохранить'}
        ref = {'a':'New %x%', 'b':'Same', 'c':'Old', 'd':'Text %x%', 'f':'Hello'}
        tr = {'a':'Мой %x%', 'b':'Перевод', 'c':'Старый', 'd':'Текст', 'f':'Hello'}
        result, counts, issues = merge(en, ru, ref, tr)
        self.assertEqual(result, {'a':'Официальный %x%', 'b':'Перевод', 'extra':'Сохранить',
                                  'c':'New', 'd':'Text %x%', 'e':'Only', 'f':'Hello'})
        self.assertEqual(counts, {'official':1,'translated':1,'stale':1,'invalid':1,
                                  'missing':1,'unchanged':1,'official_only':1})
        self.assertEqual(len(issues), 4)

    def test_reject_broken_tags(self):
        out, counts, _ = merge({'a':'<b>Text</b>'}, {}, {'a':'<b>Text</b>'},
                               {'a':'</b>Текст<b>'})
        self.assertEqual(counts['invalid'], 1)
        self.assertEqual(out['a'], '<b>Text</b>')

    def test_directory_and_vpk_build(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            source = root/'input'
            source.mkdir()
            ref = root/'ref.json'
            tr = root/'tr.json'
            ref.write_text(json.dumps({SECTION:{'a':'Hello','b':'Bye'}}), encoding='utf-8')
            tr.write_text(json.dumps({SECTION:{'a':'Привет','b':'Пока'}}), encoding='utf-8')
            raw = [render({'a':'Hello','b':'Bye'}, 'english'), render({'b':'До встречи'})]
            for name, data in zip(NAMES, raw):
                (source/name).write_bytes(data)
            output = root/'out'
            report = build(source, output, english=ref, russian=tr)
            self.assertEqual(report['counts']['translated'], 1)
            self.assertEqual(parse((output/NAMES[1]).read_bytes())[1],
                             {'a':'Привет','b':'До встречи'})
            with self.assertRaises(ValueError):
                build(source, output, english=ref, russian=tr)
            # Synthetic v2 VPK: one external chunk, with preload bytes.
            tree = b'txt\0resource/localization\0'
            chunk = b''
            for name, data in zip(NAMES, raw):
                pre = data[:3]
                rest = data[3:]
                tree += name[:-4].encode()+b'\0'+struct.pack(
                    '<IHHIIH',zlib.crc32(data),len(pre),0,len(chunk),len(rest),0xffff)+pre
                chunk += rest
            tree += b'\0\0\0'
            index = root/'sample_dir.vpk'
            index.write_bytes(struct.pack('<7I',0x55aa1234,2,len(tree),0,0,0,0)+tree)
            chunk_file = root/'sample_000.vpk'
            chunk_file.write_bytes(chunk)
            self.assertEqual(list(read_files(index, RESOURCES).values()), raw)
            report2 = build(index, root.parent/(root.name+'-output'), vpk=True, english=ref, russian=tr)
            import shutil
            try:
                self.assertEqual(report['output_sha256'], report2['output_sha256'])
            finally:
                shutil.rmtree(root.parent/(root.name+'-output'))
            chunk_file.write_bytes(b'X'+chunk[1:])
            with self.assertRaises(ValueError):
                read_files(index, RESOURCES)

    def test_output_guard(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            with self.assertRaises(ValueError):
                safe_output(root/'steamapps'/'out', root/'source')
            with self.assertRaises(ValueError):
                safe_output(root/'new', root)

    def test_v1_and_v2_embedded_resource(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp)/'sample_dir.vpk'
            data = b'abc123'
            tree = b'txt\0resource/localization\0sample\0' + struct.pack(
                '<IHHIIH',zlib.crc32(data),2,0x7fff,0,len(data)-2,0xffff)
            tree += data[:2] + b'\0\0\0'
            name = 'resource/localization/sample.txt'
            for version in (1, 2):
                with self.subTest(version=version):
                    header = struct.pack('<III',0x55aa1234,version,len(tree))
                    if version == 2:
                        header += struct.pack('<IIII',len(data)-2,0,0,0)
                    original = header + tree + data[2:]
                    path.write_bytes(original)
                    self.assertEqual(read_files(path,[name]), {name:data})
                    self.assertEqual(path.read_bytes(), original)
                    with self.assertRaises(ValueError):
                        read_files(path,['missing.txt'])

    def test_literal_newline_is_rejected(self):
        _, counts, _ = merge({'a':r'Text\n'}, {}, {'a':r'Text\n'}, {'a':'Текст\n'})
        self.assertEqual(counts['invalid'], 1)
