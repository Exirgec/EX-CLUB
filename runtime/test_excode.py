import tempfile
import unittest
from pathlib import Path
from runtime.excode import apply,digest

class CodeTests(unittest.TestCase):
    def test_edit(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            (root/"runtime").mkdir()
            f=root/"runtime/a.py"
            f.write_bytes(b"x=1\n")
            req={"path":"runtime/a.py","before_sha256":digest(f.read_bytes()),"content":"x=2\n"}
            result=apply(root,req)
            self.assertEqual(f.read_bytes(),b"x=2\n")
            self.assertEqual(result["after_sha256"],digest(f.read_bytes()))
            with self.assertRaises(ValueError):
                apply(root,req)
            req["before_sha256"]=digest(f.read_bytes())
            req["content"]="x="
            with self.assertRaises(SyntaxError):
                apply(root,req)
            self.assertEqual(f.read_bytes(),b"x=2\n")
    def test_path(self):
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaises(ValueError):
                apply(d,{"path":"../outside.py","before_sha256":"","content":"x=1"})
