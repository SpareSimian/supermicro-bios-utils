# Supermicro BIOS utilities

Utilities for manipulating BIOS dumps generated with the SUM utility.

# sum2csv

Dump a SUM XML file as a comma-separated-values (CSV) file.

Usage: `sum2csv.py sum-file [csv-file]`

# csv2sum

Generate a SUM XML file from the CSV file with only modified settings,
suitable for use with `sum -c ChangeBiosCfg`.

Usage: `csv2sum.py csv-file [sum-file]`

# SUM utility

Supermicro provides the Supermicro Update Manager (SUM) utility here:

https://www.supermicro.com/en/solutions/management-software/supermicro-update-manager
