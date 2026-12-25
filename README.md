# Rowlantern

Check a CSV before importing it or accepting a data change in CI. Reports show
locations and issue codes without printing headers or cell values. Files stay
local and unchanged. Python 3.10+ with the standard library is sufficient.

    python3 rowlantern.py clean.csv
    python3 rowlantern.py issues.csv --json
    python3 -m unittest -v

The second command intentionally returns 1. It finds a duplicate header in
column 3, a short second line and a blank third line. Use --delimiter tab or
--delimiter semicolon for other separators. Input must be UTF-8, optionally
with a BOM. The first record is the header.

## Reading reports

Exit 0 means no issues detected, 1 means issues found and 2 means invalid
arguments or unreadable input. JSON includes records (excluding the header),
columns, issues and the first 20 examples. Lines indicate the last physical
line of each record. Columns start at 1. A null column applies to a whole row.
An empty file reports line 0.

Header comparisons ignore outer whitespace, case and canonical Unicode
differences. Checks cover missing, blank and repeated headers, row widths,
empty records, NULs in data and errors detected by Python's strict CSV reader.
A missing header row or parser error stops scanning. Counts can be partial.
Python's field size limit applies. Memory use depends on the widest record.
A clean result says nothing about data types or spreadsheet formula safety.

## Contributing

Include a small invented example and a regression test with fixes. Keep
real datasets and private values out of issues and pull requests.

MIT licensed.
