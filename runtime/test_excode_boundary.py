import tempfile
import unittest
from pathlib import Path
from runtime.excode import apply, digest

class BoundaryTests(unittest.TestCase):
    def test_symlink_escape(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d) / 'checkout'
            (root / 'runtime').mkdir(parents=True)
            outside = Path(d) / 'outside.py'
            outside.write_bytes(b'x=1\n')
            (root / 'runtime' / 'link.py').symlink_to(outside)
            with self.assertRaises(ValueError):
                apply(root, {'path':'runtime/link.py','before_sha256':digest(outside.read_bytes()),'content':'x=2\n'})
            self.assertEqual(outside.read_bytes(), b'x=1\n')
    def test_oversize_preserves_file(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            (root / 'runtime').mkdir()
            f = root / 'runtime' / 'a.py'
            f.write_bytes(b'x=1\n')
            with self.assertRaises(ValueError):
                apply(root, {'path':'runtime/a.py','before_sha256':digest(f.read_bytes()),'content':'#' * 100001})
            self.assertEqual(f.read_bytes(), b'x=1\n')
