"""Check CSV structure without printing cell contents."""
import argparse
import csv
import io
import json
import sys
import unicodedata


__version__ = "0.2.0"


def normalize(label):
    return unicodedata.normalize("NFC", label.strip()).casefold()


def check(stream, delimiter=",", limit=20, *, required=(), unique=()):
    """Scan a text stream. Supply iterables of column names for optional rules."""
    if limit < 0:
        raise ValueError("limit must be non-negative")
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
        positions = {}
        for i, label in enumerate(header, 1):
            name = normalize(label)
            if "\x00" in label:
                flag("nul_character", i)
            if not name:
                flag("blank_header", i)
            elif name in positions:
                flag("duplicate_header", i)
                positions[name] = None
            else:
                positions[name] = i

        mandatory = {normalize(label) for label in required}
        distinct = {normalize(label) for label in unique}
        requested = mandatory | distinct
        for key in sorted(requested):
            if key not in positions:
                flag("missing_column")
        checks = {}
        for key, index in positions.items():
            if index and key in requested:
                checks[index] = (key in mandatory, set() if key in distinct else None)

        for row in reader:
            report["records"] += 1
            if not row:
                flag("empty_record")
            elif len(row) != len(header):
                flag("wrong_width")
            for i, (needed, values) in checks.items():
                value = row[i - 1].strip() if i <= len(row) else ""
                if not value:
                    if needed:
                        flag("empty_required", i)
                elif values is not None:
                    if value in values:
                        flag("duplicate_value", i)
                    else:
                        values.add(value)
            for i, value in enumerate(row, 1):
                if "\x00" in value:
                    flag("nul_character", i)
    except csv.Error:
        flag("csv_parse_error")
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("file", help="UTF-8 file path or - for standard input")
    parser.add_argument("--version", action="version", version="%(prog)s " + __version__)
    parser.add_argument("--require", action="append", default=[], metavar="NAME",
                        help="require a column and nonblank values (repeatable)")
    parser.add_argument("--unique", action="append", default=[], metavar="NAME",
                        help="check nonblank values for duplicates (repeatable)")
    parser.add_argument("--limit", type=int, default=20, help="maximum examples to show")

    parser.add_argument("--delimiter", choices=["comma", "tab", "semicolon"], default="comma")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()
    if args.limit < 0 or any(not name.strip() for name in args.require + args.unique):
        parser.error("use a non-negative limit and nonblank column names")
    delimiter = {"comma": ",", "tab": "\t", "semicolon": ";"}[args.delimiter]
    try:
        stream = (io.TextIOWrapper(sys.stdin.buffer, encoding="utf-8-sig", newline="")
                  if args.file == "-" else open(args.file, encoding="utf-8-sig", newline=""))
        with stream:
            report = check(stream, delimiter, args.limit,
                           required=args.require, unique=args.unique)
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
