import io
import json
import unittest
from unittest.mock import patch, MagicMock
from urllib.error import URLError
from src.release_check import evaluate, version_key, check_releases, RELEASES_URL, API_URL, LIMIT

def release(tag, draft=False, prerelease=False):
    return {'tag_name': tag, 'draft': draft, 'prerelease': prerelease,
            'html_url': 'https://example.invalid/untrusted'}

class ReleaseChecks(unittest.TestCase):
    def test_numeric_version_order(self):
        self.assertGreater(version_key('v0.10.0'), version_key('0.9-dev'))
        self.assertGreater(version_key('0.10.0'), version_key('0.10.0-dev'))
        self.assertIsNone(version_key('v1.0.0-rc1'))

    def test_no_public_stable_release(self):
        result = evaluate([release('v1.0.0', draft=True), release('v2.0.0', prerelease=True),
                           release('v3.0-dev'), release('unexpected')])
        self.assertEqual(result['state'], 'no_release')

    def test_newest_numeric_release_and_fixed_url(self):
        result = evaluate([release('v0.11.0'), release('v0.9.0'), release('v0.10.0')],
                          current='0.10.0-dev')
        self.assertEqual(result['state'], 'new_release')
        self.assertEqual(result['latest'], 'v0.11.0')
        self.assertEqual(result['releases_url'], RELEASES_URL)

    def test_no_downgrade(self):
        self.assertEqual(evaluate([release('v0.9.0')])['state'], 'up_to_date')

    def test_malformed_response(self):
        with self.assertRaises(ValueError):
            evaluate({'message': 'rate limit'})

    def test_fixed_endpoint_and_timeout(self):
        with patch('src.release_check.build_opener') as opener:
            opener.return_value.open.return_value = io.BytesIO(json.dumps([]).encode())
            self.assertEqual(check_releases()['state'], 'no_release')
            args, kwargs = opener.return_value.open.call_args
            self.assertEqual(args[0].full_url, API_URL)
            self.assertEqual(kwargs['timeout'], 8)
            self.assertIsNone(args[0].get_header('Authorization'))

    def test_network_failure(self):
        with patch('src.release_check.build_opener') as opener:
            opener.return_value.open.side_effect = URLError('offline')
            with self.assertRaises(ValueError):
                check_releases()

    def test_response_limit(self):
        with patch('src.release_check.build_opener') as opener:
            opener.return_value.open.return_value = io.BytesIO(b'x' * (LIMIT + 1))
            with self.assertRaises(ValueError):
                check_releases()
