"""Check CSV structure without printing cell contents."""
import argparse
import csv
import json
import sys
import unicodedata


def check(stream, delimiter=",", limit=20):
    reader = csv.reader(stream, delimiter=delimiter, strict=True)
    report = dict(records=0, columns=0, issues=0, examples=[])

    def flag(code, column=None):
        report["issues"] += 1
        if len(report["examples"]) < limit:
            report["examples"].append(dict(line=reader.line_num, column=column, code=code))

    try:
        header = next(reader, None)
        if not header:
            flag("missing_header")
            return report
        report["columns"] = len(header)
        seen = set()
        for i, label in enumerate(header, 1):
            name = unicodedata.normalize("NFC", label.strip()).casefold()
            if not name:
                flag("blank_header", i)
            elif name in seen:
                flag("duplicate_header", i)
            seen.add(name)
        for row in reader:
            report["records"] += 1
            if not row:
                flag("empty_record")
            elif len(row) != len(header):
                flag("wrong_width")
            for i, value in enumerate(row, 1):
                if "\x00" in value:
                    flag("nul_character", i)
    except csv.Error:
        flag("csv_parse_error")
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("file")
    parser.add_argument("--delimiter", choices=["comma", "tab", "semicolon"], default="comma")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()
    try:
        with open(args.file, encoding="utf-8-sig", newline="") as stream:
            report = check(stream, {"comma": ",", "tab": "\t", "semicolon": ";"}[args.delimiter])
    except (OSError, UnicodeError):
        print("Cannot read input as UTF-8.", file=sys.stderr)
        return 2
    if args.json:
        print(json.dumps(report))
    else:
        print("{records} records | {columns} columns | {issues} issues".format(**report))
        for item in report["examples"]:
            print("Line {line}, column {col}: {code}".format(col=item["column"] or "-", **item))
    return int(bool(report["issues"]))


if __name__ == "__main__":
    sys.exit(main())
