import unittest
from fish.browser import origin, read_page

class FishTests(unittest.TestCase):
    def test_origin(self):
        self.assertEqual(origin("https://example.com/path"), ("https","example.com",443))
    def test_http_rejected(self):
        with self.assertRaises(ValueError):
            origin("http://example.com")
    def test_credentials_rejected(self):
        with self.assertRaises(ValueError):
            origin("https://user:pass@example.com")
    def test_unapproved_origin(self):
        with self.assertRaises(PermissionError):
            read_page("https://example.org", ["https://example.com"])
    def test_live_read(self):
        result = read_page("https://raw.githubusercontent.com/Exirgec/EX-CLUB/ex-phoenix/fish/README.md", ["https://raw.githubusercontent.com"])
        self.assertEqual(result["status"], 200)
        self.assertIn("EX Fish", result["text"])

if __name__ == "__main__":
    unittest.main()
