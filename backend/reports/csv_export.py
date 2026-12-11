"""
reports/csv_export.py
=====================
WHAT THIS FILE DOES
  Writes the current experiment, or the table of recorded readings, to a CSV file (opens in Excel).
"""

import csv

from reports.formatting import input_rows, key_rows, tap_table


def export_result_to_csv(result, file_path):
    """One experiment -> inputs, key results, tap table, Bernoulli checks and warnings."""
    with open(file_path, "w", newline="", encoding="utf-8-sig") as file:
        writer = csv.writer(file)
        writer.writerow(["Virtual Venturi Laboratory - experiment export"])
        writer.writerow(["Run time", result["run_time"]])
        writer.writerow(["Result type", "Mathematical model prediction (NOT a physical measurement)"])
        writer.writerow([])
        writer.writerow(["INPUTS AND GEOMETRY"])
        writer.writerows(input_rows(result))
        writer.writerow([])
        writer.writerow(["KEY RESULTS"])
        writer.writerows(key_rows(result))
        writer.writerow([])
        writer.writerow(["TAPPING POINTS"])
        headers, rows = tap_table(result)
        writer.writerow(headers)
        writer.writerows(rows)
        writer.writerow([])
        writer.writerow(["BERNOULLI VALIDITY"])
        for name, status, detail in result["bernoulli"]:
            writer.writerow([name, status, detail])
        writer.writerow([])
        writer.writerow(["WARNINGS"])
        for warning in (result["warnings"] or ["None"]):
            writer.writerow([warning])


READING_COLUMNS = ["Time", "Shape", "Fluid", "T [C]", "Q [L/min]", "h1 [mm]", "h throat [mm]", "dh [mm]",
                   "Q theory [L/min]", "Cd", "Mass flow [g/s]", "Re throat"]


def export_readings_to_csv(readings, file_path):
    """The recorded-readings table (list of lists) -> CSV."""
    with open(file_path, "w", newline="", encoding="utf-8-sig") as file:
        writer = csv.writer(file)
        writer.writerow(READING_COLUMNS)
        writer.writerows(readings)
