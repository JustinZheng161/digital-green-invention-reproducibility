"""Recompute the released aggregate screening adjustments without raw data."""

import csv
import json
from math import isclose, isfinite
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TABLES = ROOT / "results/reviewer_r3/tables"
METHODS = (
    ("Holm", "p_value", "holm"),
    ("Bonferroni", "p_value", "bonferroni"),
    ("BH-FDR", "q_value", "bh_fdr"),
)


def require(condition, message):
    if not condition:
        raise ValueError(message)


def verify_inventory(table=TABLES / "r3_global_association_test_inventory.csv",
                     summary=TABLES / "r3_global_multiplicity_summary.json"):
    with table.open(newline="", encoding="utf-8") as stream:
        rows = list(csv.DictReader(stream, strict=True))
    published = json.loads(summary.read_text(encoding="utf-8"))
    size = len(rows)
    require(size == published["distinct_association_tests_in_global_inventory"] == 33,
            "Expected all 33 published association tests")
    require([row["Unique test ID"] for row in rows] == [f"G{i:02d}" for i in range(1, size+1)],
            "Unexpected test IDs")
    require(len({row["Reported model"] for row in rows}) == size, "Duplicate statistical test")
    raw = [float(row["Unadjusted p_value"]) for row in rows]
    require(all(isfinite(p) and 0 <= p <= 1 for p in raw), "Non-finite or invalid raw p-value")
    order = sorted(range(size), key=raw.__getitem__)
    ordered = [raw[i] for i in order]
    index_of_minimum = order[0]
    require(isclose(raw[index_of_minimum], published["minimum_unadjusted_p"], abs_tol=1e-13)
            and rows[index_of_minimum]["Reported model"] == published["minimum_p_model"],
            "Unadjusted minimum does not match the public summary")
    holm = [min(1., max((size-j)*ordered[j] for j in range(i+1))) for i in range(size)]
    bonferroni = [min(1., size*p) for p in ordered]
    bh = [min(1., min(size*ordered[j]/(j+1) for j in range(i, size))) for i in range(size)]
    for (label, suffix, summary_key), adjusted in zip(METHODS, (holm, bonferroni, bh)):
        for row_index, value in zip(order, adjusted):
            row = rows[row_index]
            stored = float(row[f"{label} {suffix} (global exploratory)"])
            significant = value < 0.05
            require(isclose(value, stored, rel_tol=1e-12, abs_tol=1e-13)
                    and row[f"{label} significant at 0.05 (global exploratory)"] == str(significant),
                    f"{row['Unique test ID']}: invalid {label} value or decision flag")
        require(sum(value < .05 for value in adjusted) ==
                published[f"n_global_{summary_key}_significant_at_005"] == 0,
                f"{label}: selection summary does not match the screening calculations")
    return size, raw[index_of_minimum]


if __name__ == "__main__":
    try:
        count, smallest = verify_inventory()
    except (OSError, ValueError, KeyError, csv.Error) as exc:
        raise SystemExit(f"Public aggregate check failed: {exc}") from exc
    print(f"PASS: {count} released tests; {count * 3} adjusted values independently recomputed. "
          f"Minimum raw p={smallest:.10f}; no adjusted p/q below 0.05.")
