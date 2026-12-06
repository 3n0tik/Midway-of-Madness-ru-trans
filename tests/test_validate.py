import unittest
from scripts.validate import validate

class ValidatorTests(unittest.TestCase):
    def test_reordered_tokens(self):
        self.assertEqual(validate({'x':{'a':'%damage% {s:name}'}}, {'x':{'a':'{s:name} %damage%'}})[1], [])
    def test_missing_token(self):
        self.assertTrue(validate({'x':{'a':'%damage%%%'}}, {'x':{'a':'урон %damage%'}})[1])
    def test_missing_key(self):
        self.assertTrue(validate({'x':{'a':'text'}}, {'x':{}})[1])
    def test_extra_key_warning(self):
        self.assertTrue(validate({'x':{}}, {'x':{'a':'текст'}})[2])
    def test_tag_mismatch(self):
        self.assertTrue(validate({'x':{'a':'<b>text</b>'}}, {'x':{'a':'текст'}})[1])

if __name__ == '__main__':
    unittest.main()
