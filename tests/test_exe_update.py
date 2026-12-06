import hashlib
import io
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from src.exe_update import release_asset, download_update, trusted_url
from src.release_check import RELEASES_URL

class DownloadTests(unittest.TestCase):
    def setUp(self):
        self.payload = b'MZ' + b'example'
        self.tag = 'v9.0.0'
        self.url = RELEASES_URL+'/download/'+self.tag+'/MidwayRU.exe'
        self.releases = [{'tag_name':self.tag, 'draft':False, 'prerelease':False,
                          'assets':[{'name':'MidwayRU.exe','state':'uploaded','size':len(self.payload),
                                     'digest':'sha256:'+hashlib.sha256(self.payload).hexdigest(),
                                     'browser_download_url':self.url}]}]
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name).resolve()

    def download(self, payload):
        class Response(io.BytesIO):
            def geturl(self):
                return 'https://release-assets.githubusercontent.com/example'
        with patch('src.exe_update.fetch_releases', return_value=self.releases), \
                patch('src.exe_update.build_opener') as opener:
            opener.return_value.open.return_value = Response(payload)
            return download_update(self.home, expected_tag=self.tag)

    def test_valid_download_no_overwrite(self):
        result = self.download(self.payload)
        self.assertEqual(Path(result['path']).read_bytes(), self.payload)
        self.assertEqual(self.download(self.payload), result)
        Path(result['path']).write_bytes(b'changed')
        with self.assertRaises(ValueError):
            self.download(self.payload)

    def test_bad_digest_no_exe(self):
        with self.assertRaises(ValueError):
            self.download(b'MZbad')
        self.assertFalse((self.home/'MidwayUpdates'/self.tag/'MidwayRU.exe').exists())

    def test_reject_untrusted_metadata(self):
        self.releases[0]['assets'][0]['browser_download_url'] = 'https://evil.example/x.exe'
        with self.assertRaises(ValueError):
            release_asset(self.releases)
        self.assertFalse(trusted_url('http://github.com/x'))
        self.assertFalse(trusted_url('https://github.com.evil.example/x'))
        self.assertFalse(trusted_url('https://user@github.com/x'))
        self.assertTrue(trusted_url('https://release-assets.githubusercontent.com/x'))

    def test_confirmed_tag_required(self):
        with patch('src.exe_update.fetch_releases', return_value=self.releases):
            with self.assertRaises(ValueError):
                download_update(self.home, expected_tag='v8.0.0')
        self.assertFalse((self.home/'MidwayUpdates').exists())
