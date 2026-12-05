import codecs
from pathlib import Path
import unittest

from tools.check_retarget_order import forward_calls
from tools.check_source_encoding import check


class RepositoryChecks(unittest.TestCase):
    def test_forward_call(self):
        source = '''rollout rolBsRetarget "UI" (
            fn first = ( -- later
                print "later"
                obj.later()
                LATER()
            )
            fn later = 1
        )'''
        self.assertEqual(forward_calls(source), [("later",5)])

    def test_source_encodings(self):
        chinese = "中文".encode()
        for name, data in [("installer.nsi", codecs.BOM_UTF8+b"Unicode true"),
                           ("run.ps1", codecs.BOM_UTF8+chinese),
                           ("tools/run.ps1", b"exit 0"), ("plugin.ms", chinese)]:
            check(Path(name), data)
        for name, data in [("installer.nsi", b"Unicode true"), ("run.ps1", chinese),
                           ("tools/run.ps1", codecs.BOM_UTF8+chinese), ("plugin.ms", b"\xff"),
                           ("plugin.ms", codecs.BOM_UTF8+chinese), ("run.py", b"a\0b"),
                           ("ShowDotNetProperty.ini", chinese)]:
            with self.subTest(name=name), self.assertRaises(ValueError):
                check(Path(name), data)
