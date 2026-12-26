#!/usr/bin/env python3
"""Independently verify shipped raw runs, aggregates, and figure artifacts."""
from __future__ import annotations

import csv
import json
import math
import statistics
from collections import defaultdict
from pathlib import Path

from PIL import Image

BASE = Path(__file__).resolve().parent
RESULTS = BASE / "journal_revision_results"
FIGURES = BASE / "journal_revision_figures"


def fnum(value):
    return float(value) if value not in (None, "") else 0.0


def close(a, b, tol=1e-9):
    assert math.isclose(float(a), float(b), rel_tol=tol, abs_tol=tol), (a, b)


def stats(rows, fields):
    result = {"reps": len(rows)}
    for field in fields:
        values = [fnum(row[field]) for row in rows]
        result[f"{field}_mean"] = statistics.fmean(values)
        result[f"{field}_std"] = statistics.stdev(values)
        result[f"{field}_ci95"] = 1.96 * statistics.stdev(values) / math.sqrt(len(values))
    return result


with (RESULTS / "results.json").open(encoding="utf-8") as handle:
    saved = json.load(handle)
assert saved["metadata"]["seed"] == 20261226
assert saved["metadata"]["reps"] == 200
assert saved["metadata"]["quick"] is False

protocol_fields = [
    "arr_slots", "makespan_min", "residual_operational", "residual_all",
    "delivery_coverage_operational", "confirmation_coverage_operational",
    "confirmation_coverage_all", "mean_tx_per_node", "max_tx_any_node",
    "originator_tx", "gossip_data", "gossip_ack", "arr_data", "arr_ack",
]
serial_fields = ["makespan_min", "mean_tx_per_node", "max_tx_any_node", "originator_tx"]

with (RESULTS / "protocol_runs.csv").open(encoding="utf-8", newline="") as handle:
    protocol_runs = list(csv.DictReader(handle))
with (RESULTS / "serial_runs.csv").open(encoding="utf-8", newline="") as handle:
    serial_runs = list(csv.DictReader(handle))
assert len(protocol_runs) == 8800
assert len(serial_runs) == 2000

protocol_groups = defaultdict(list)
for row in protocol_runs:
    key = (row["scenario"], int(row["n"]), float(row["eps"]), float(row["p"]), float(row["failure_rate"]))
    protocol_groups[key].append(row)
serial_groups = defaultdict(list)
for row in serial_runs:
    serial_groups[(int(row["n"]), float(row["eps"]))].append(row)
assert len(protocol_groups) == 44
assert len(serial_groups) == 10
assert all(len(rows) == 200 for rows in protocol_groups.values())
assert all(len(rows) == 200 for rows in serial_groups.values())

recomputed_protocol = {}
for key, rows in protocol_groups.items():
    aggregate = stats(rows, protocol_fields)
    aggregate["termination_with_nonempty_U_rate"] = statistics.fmean(
        float(fnum(row["residual_all"]) > 0) for row in rows
    )
    recomputed_protocol[key] = aggregate
recomputed_serial = {key: stats(rows, serial_fields) for key, rows in serial_groups.items()}

for aggregate in saved["protocol"]:
    key = (aggregate["scenario"], aggregate["n"], aggregate["eps"], aggregate["p"], aggregate["failure_rate"])
    fresh = recomputed_protocol[key]
    assert aggregate["reps"] == fresh["reps"] == 200
    for field in protocol_fields:
        for suffix in ("mean", "std", "ci95"):
            close(aggregate[f"{field}_{suffix}"], fresh[f"{field}_{suffix}"])
    close(aggregate["termination_with_nonempty_U_rate"], fresh["termination_with_nonempty_U_rate"])
    assert aggregate["r_g"] == math.ceil(3 * math.log2(aggregate["n"]))
    assert aggregate["base_rounds"] == 2 * aggregate["r_g"] + aggregate["k_ack"] - 1
for aggregate in saved["serial"]:
    fresh = recomputed_serial[(aggregate["n"], aggregate["eps"])]
    for field in serial_fields:
        for suffix in ("mean", "std", "ci95"):
            close(aggregate[f"{field}_{suffix}"], fresh[f"{field}_{suffix}"])

protocol_1000 = recomputed_protocol[("full", 1000, 0.05, 1.0, 0.0)]
serial_1000 = recomputed_serial[(1000, 0.05)]
protocol_1000_high_loss = recomputed_protocol[("full", 1000, 0.20, 1.0, 0.0)]
serial_1000_high_loss = recomputed_serial[(1000, 0.20)]
headline = {
    "protocol_1000_eps005_min": protocol_1000["makespan_min_mean"],
    "serial_1000_eps005_min": serial_1000["makespan_min_mean"],
    "speedup_1000_eps005": serial_1000["makespan_min_mean"] / protocol_1000["makespan_min_mean"],
    "speedup_1000_eps020": serial_1000_high_loss["makespan_min_mean"] / protocol_1000_high_loss["makespan_min_mean"],
}
# The manuscript reports rounded values; compare at the same precision.
assert round(headline["protocol_1000_eps005_min"], 2) == 62.12
assert round(headline["serial_1000_eps005_min"], 2) == 1107.58
assert round(headline["speedup_1000_eps005"], 1) == 17.8
assert round(headline["speedup_1000_eps020"], 1) == 21.0

stems = ["fig1_state", "fig2_framework", "fig3_flow", "fig4_makespan", "fig5_speedup", "fig6_energy"]
for stem in stems:
    png = FIGURES / f"{stem}.png"
    pdf = FIGURES / f"{stem}.pdf"
    assert png.is_file() and png.stat().st_size > 10000
    assert pdf.is_file() and pdf.read_bytes().startswith(b"%PDF")
    with Image.open(png) as image:
        assert image.width >= 2000 and image.height >= 1500
        if stem in stems[:3]:
            # Framework figures are grayscale anti-aliased black-and-white artwork.
            rgb = image.convert("RGB")
            assert all(r == g == b for r, g, b in rgb.getdata()), f"Non-grayscale pixel in {png.name}"

report = {
    "status": "PASSED",
    "protocol_runs": len(protocol_runs),
    "serial_runs": len(serial_runs),
    "protocol_configurations": len(protocol_groups),
    "serial_configurations": len(serial_groups),
    "repetitions_per_configuration": 200,
    "master_seed": 20261226,
    "aggregate_metrics_recomputed": True,
    "figures_png_and_vector_pdf": 6,
    "framework_figures_grayscale": True,
    "headline": headline,
}
with (BASE / "verification_report.json").open("w", encoding="utf-8") as handle:
    json.dump(report, handle, indent=2)
print(json.dumps(report, indent=2))
