import io
import unittest
from rowlantern import check


class Tests(unittest.TestCase):
    def scan(self, text, **kwargs):
        return check(io.StringIO(text), **kwargs)

    def test_multiline(self):
        r = self.scan('a,b\n"red,\nblue",2\n3\n')
        self.assertEqual(r["examples"], [dict(line=4, column=None, code="wrong_width")])

    def test_unicode(self):
        self.assertEqual(self.scan("É, e\u0301 , \n")["issues"], 2)

    def test_blank(self):
        self.assertEqual(self.scan("")["issues"], 1)

    def test_parse(self):
        self.assertEqual(self.scan('a\n"oops')["examples"][0]["code"], "csv_parse_error")

    def test_privacy(self):
        r = self.scan("secret\nprivate,extra\n\n\x00\n", limit=1)
        self.assertEqual(r["issues"], 3)
        self.assertEqual(len(r["examples"]), 1)
        for word in ("secret", "private", "extra"):
            self.assertNotIn(word, str(r))

    def test_tab(self):
        r = self.scan("x\ty\n1\t2\n", delimiter="\t")
        self.assertEqual((r["columns"], r["issues"]), (2, 0))
