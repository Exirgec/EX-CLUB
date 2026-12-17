import unittest
from skills.catalog import validate, describe
from phoenix.worker import execute

class SkillTests(unittest.TestCase):
    def test_registered(self):
        self.assertEqual(len(describe()),2)
        self.assertEqual(execute({"kind":"health"})["status"],"ok")
    def test_unknown(self):
        with self.assertRaises(ValueError):
            execute({"kind":"shell"})
    def test_extra_fields(self):
        with self.assertRaises(ValueError):
            validate({"kind":"health","command":"anything"})
    def test_invalid_text(self):
        for payload in ({"kind":"sha256"},{"kind":"sha256","text":42},{"kind":"sha256","text":"x"*100001}):
            with self.assertRaises(ValueError):
                validate(payload)
