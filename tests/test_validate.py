import unittest
from scripts.validate import validate

class ValidatorTests(unittest.TestCase):
    def test_reordered_tokens(self):
        self.assertEqual(validate({'x':{'a':'%damage% {s:name}'}}, {'x':{'a':'{s:name} %damage%'}})[1], [])
    def test_missing_token(self):
        self.assertTrue(validate({'x':{'a':'%damage%%%'}}, {'x':{'a':'урон %damage%'}})[1])
    def test_missing_key(self):
        self.assertTrue(validate({'x':{'a':'text'}}, {'x':{}})[1])
    def test_intentionally_empty_source(self):
        self.assertEqual(validate({'x':{'a':''}}, {'x':{'a':''}})[1:], ([], []))
        self.assertTrue(validate({'x':{'a':'Text'}}, {'x':{'a':''}})[1])
    def test_extra_key_warning(self):
        self.assertTrue(validate({'x':{}}, {'x':{'a':'текст'}})[2])
    def test_tag_mismatch(self):
        self.assertTrue(validate({'x':{'a':'<b>text</b>'}}, {'x':{'a':'текст'}})[1])

    def test_preserve_time_variables(self):
        self.assertTrue(validate({'x':{'a':'{t:r:e:end}'}}, {'x':{'a':'{t:r:remaining}'}})[1])

    def test_preserve_stat_tokens_and_positional_parameters(self):
        self.assertTrue(validate({'x':{'a':'%+$damage'}}, {'x':{'a':'+$damage'}})[1])
        self.assertTrue(validate({'x':{'a':'%s1 %s2'}}, {'x':{'a':'%s1'}})[1])
        self.assertFalse(validate({'x':{'a':'%s1 %s2'}}, {'x':{'a':'%s2 %s1'}})[1])

if __name__ == '__main__':
    unittest.main()
