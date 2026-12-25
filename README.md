# Rowlantern

**Check a CSV before importing it.** Rowlantern reports the line, column and
type of each problem without printing the contents of the cells. It reads
local files or standard input and never modifies the source file.

Python 3.10+ · Standard library only · MIT · Version 0.2.0

## Try it in a minute

Download and extract the repository, or clone it with Git.

    git clone https://github.com/sumeetjadhav701/rowlantern.git
    cd rowlantern
    python3 rowlantern.py clean.csv
    python3 rowlantern.py inventory.csv --require colour --unique sku

On Windows, use py -3 in place of python3. The inventory example deliberately
fails with exit code 1 and prints the following report.

    4 records | 3 columns | 2 issues
    Line 4, column 1: duplicate_value
    Line 5, column 2: empty_required

The second occurrence of the SKU is on line 4. The colour on line 5 contains
only whitespace. Correct these two cells in a copy and rerun the command.
For a separate example of structural problems, run the following command.

    python3 rowlantern.py issues.csv --json

## Choose the rules

| Option | Behaviour |
| --- | --- |
| --require NAME | Require a header and a nonblank value in every row. Repeat for more columns. |
| --unique NAME | Require a header and flag each repeated nonblank value after the first. Repeat to check columns independently. |
| --delimiter comma, tab or semicolon | Choose one of these three names. Default is comma. |
| --limit N | Show up to N examples. Default 20. Use 0 for totals only. |
| --json | Write one JSON report to standard output for a completed check. |
| --version | Print the release version. |
| - | Read UTF-8 data from standard input instead of a file. |

Combine both rules to require a nonempty identifier that never repeats.

    cat inventory.csv | python3 rowlantern.py - --require sku --unique sku --json --limit 1

Column names ignore surrounding whitespace, case and canonical Unicode
differences. Quote names containing spaces. Data values are compared after
trimming surrounding whitespace, preserving case and leading zeroes.
Thus A01 and a01 differ. Duplicate headers are reported and rules on ambiguous
columns are skipped. Multiple unique rules do not create a composite key.

## Automation

Use the exit code in a build or import script. A report can contain more
issues than records because several rules can fail on one line.

| Exit | Meaning |
| --- | --- |
| 0 | No issues detected under the selected rules |
| 1 | Data or parsing issues found |
| 2 | Invalid command, unreadable path or invalid UTF-8. Check standard error. |

    python3 rowlantern.py clean.csv --json

    {"records": 2, "columns": 2, "issues": 0, "examples": []}

Each example contains line, column and code. Lines refer to the last physical
line of a record, including quoted multiline fields. Columns start at 1.
A null column means there is no specific column position. An empty file
reports line 0. Records exclude the header and include blank records.

## Diagnose an issue

| Code | What to check |
| --- | --- |
| missing_header | Empty file or blank first record |
| blank_header | Header cell with no name |
| duplicate_header | Repeated normalized name |
| missing_column | A requested header is absent. Check spelling and delimiter. |
| empty_required | Required cell is empty, whitespace only or absent |
| duplicate_value | Earlier row contains the same trimmed identifier |
| wrong_width | Row contains fewer or more fields than the header |
| empty_record | Blank line outside a quoted field |
| nul_character | Header or data contains a NUL character |
| csv_parse_error | Check quoting and the Python CSV field size limit |

A missing header record or parser error stops the scan. Counts can be partial.
An empty record can also trigger required-field issues.

## Python API

    from rowlantern import check

    with open("inventory.csv", encoding="utf-8-sig", newline="") as source:
        report = check(source, required=["colour"], unique=["sku"], limit=5)
    assert report["issues"] == 2

Pass a text stream, a single delimiter character and lists of column names.
UTF-8 with or without a byte order mark works in the CLI.

## Privacy and limits

No network access or telemetry. Reports disclose counts, positions and issue
types. Keep sensitive names out of shell history and shared command logs.
The scanner reads one record at a time. Uniqueness checks additionally keep
distinct trimmed values in memory for each selected column. Limiting examples
does not limit these sets. The tool cannot verify data types, business rules
or spreadsheet formula safety.

## Development

    python3 -m unittest -v

Run from the repository root. For bug reports, include the version, expected
result and a small invented CSV. Include regression tests with fixes.
Never attach private datasets. See [release notes](CHANGELOG.md) and [MIT licence](LICENSE).
