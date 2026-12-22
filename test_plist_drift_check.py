import pathlib
import plistlib
import subprocess
import sys
import tempfile
import unittest

from plist_drift_check import check


def xml(value):
    return ('<?xml version="1.0" encoding="UTF-8"?>\n<plist version="1.0">\n'
            '<dict><key>Label</key>' + value + '</dict>\n</plist>\n').encode()


class PlistDriftTests(unittest.TestCase):
    def test_empty_string_spellings_are_same_value(self):
        result = check(xml("<string></string>"), xml("<string/>"))
        self.assertEqual(result["changed_keys"], [])
        self.assertFalse(result["byte_identical"])
        self.assertIsInstance(result["first_different_byte"], int)

    def test_crlf_and_comments_change_only_bytes(self):
        before = xml("<string>demo</string>")
        after = before.replace(b"<plist", b"<!-- info -->\n<plist").replace(b"\n", b"\r\n")
        self.assertEqual(check(before, after)["changed_keys"], [])

    def test_order_only_changes_bytes_even_in_binary(self):
        before = plistlib.dumps({"b": 1, "a": 2}, sort_keys=False)
        after = plistlib.dumps({"a": 2, "b": 1}, fmt=plistlib.FMT_BINARY)
        self.assertEqual(check(before, after)["unexpected_keys"], [])

    def test_allowed_key_is_not_a_pass_for_unrelated_changes(self):
        start = plistlib.dumps({"Name": "Old", "Nested": [True], "Removed": ""})
        finish = plistlib.dumps({"Name": "New", "Nested": [1], "New": b""})
        result = check(start, finish, {"Name"})
        self.assertEqual(result["unexpected_keys"], ["Nested", "New", "Removed"])

    def test_identical_and_only_trailing_byte(self):
        before = xml("<string/>")
        self.assertTrue(check(before, before)["byte_identical"])
        self.assertEqual(check(before, before+b"\n")["first_different_byte"], len(before))

    def test_reject_non_dictionary(self):
        with self.assertRaises(ValueError):
            check(plistlib.dumps([1]), plistlib.dumps([1]))

    def test_cli_passes_cosmetic_drift_and_rejects_value_drift(self):
        script = pathlib.Path(__file__).with_name("plist_drift_check.py")
        with tempfile.TemporaryDirectory() as folder:
            a, b = [pathlib.Path(folder) / i for i in ("a.plist", "b.plist")]
            a.write_bytes(xml("<string></string>"))
            for data, status in [(xml("<string/>"), 0), (xml("<string>new</string>"), 1), (b"bad", 2)]:
                b.write_bytes(data)
                proc = subprocess.run([sys.executable, str(script), str(a), str(b)],
                                      capture_output=True, text=True)
                self.assertEqual(proc.returncode, status, proc.stderr)
