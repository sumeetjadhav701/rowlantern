import json
from pathlib import Path
import subprocess
import sys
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

    def test_required_short_and_blank(self):
        r = self.scan("id,key\n1\n2,  \n", required=[" KEY ", "key"])
        self.assertEqual([x["code"] for x in r["examples"]],
                         ["wrong_width", "empty_required", "empty_required"])

    def test_missing_once(self):
        r = self.scan("id\n1\n2\n", required=["a"], unique=["A"])
        self.assertEqual(r["examples"], [dict(line=1, column=None, code="missing_column")])

    def test_unique(self):
        r = self.scan("id,x\nA,1\na,1\n,2\n,2\n A ,3\nA,4\n", unique=["ID"])
        self.assertEqual([x["line"] for x in r["examples"]], [6, 7])

    def test_independent_unique_columns(self):
        r = self.scan("a,b\n1,2\n2,1\n1,1\n", unique=["a", "b"])
        self.assertEqual([x["column"] for x in r["examples"]], [1, 2])

    def test_ambiguous_header(self):
        r = self.scan("a,A,a\n,,\n", required=["a"])
        self.assertEqual(r["issues"], 2)

    def test_limit(self):
        self.assertRaises(ValueError, self.scan, "a", limit=-1)
        self.assertEqual(self.scan("a\n\n", limit=0)["examples"], [])

    def test_nul_header(self):
        self.assertEqual(self.scan("a\x00,b")["examples"][0]["code"], "nul_character")

    def test_multiline_location(self):
        r = self.scan('id,note\n1,x\n1,"a\nb"\n', unique=["id"])
        self.assertEqual(r["examples"][0]["line"], 4)


class CommandTests(unittest.TestCase):
    def cli(self, *args, data=b"", status=0):
        result = subprocess.run([sys.executable, "rowlantern.py", *args],
                                cwd=Path(__file__).resolve().parent,
                                input=data, capture_output=True, timeout=10)
        self.assertEqual(result.returncode, status, result.stderr)
        return result.stdout.decode(), result.stderr.decode()

    def test_examples(self):
        self.assertIn("0 issues", self.cli("clean.csv")[0])
        self.assertIn("3 issues", self.cli("issues.csv", status=1)[0])
        out, _ = self.cli("inventory.csv", "--unique", "sku", "--require",
                          "colour", "--json", status=1)
        self.assertEqual(json.loads(out)["issues"], 2)

    def test_stdin_bom_crlf(self):
        self.cli("-", "--delimiter", "semicolon", "--require", "a",
                 data=b"\xef\xbb\xbfa;b\r\n1;2\r\n")

    def test_private(self):
        out, err = self.cli("-", "--unique", "id", "--json", "--limit", "0",
                            data=b"id\nsecret\nsecret\n", status=1)
        self.assertNotIn("secret", out + err)
        self.assertEqual(json.loads(out)["examples"], [])
        self.assertEqual(json.loads(out)["issues"], 1)

    def test_bad_inputs(self):
        for args in [("missing-file.csv",), ("-", "--limit", "-1"),
                     ("-", "--require", " "), ("-", "--delimiter", "pipe")]:
            self.cli(*args, status=2)
        self.cli("-", data=b"\xff", status=2)

    def test_version(self):
        self.assertIn("0.2.0", self.cli("--version")[0])
