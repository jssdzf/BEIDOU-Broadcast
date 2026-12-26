from __future__ import annotations

import csv
import hashlib
import json
import math
import re
import statistics
import zipfile
from collections import defaultdict
from pathlib import Path

from docx import Document
from docx.oxml.ns import qn

BASE = Path(__file__).resolve().parent
RESULTS = BASE / "journal_revision_results"
SUBMISSION = BASE / "AdHoc_Networks_最终提交材料"
DOCX = SUBMISSION / "Manuscript_AdHoc_Networks.docx"
REPORT = BASE / "work_journal_revision" / "adhoc_audit.json"


def close(a, b, tol=1e-9):
    assert math.isclose(float(a), float(b), rel_tol=tol, abs_tol=tol), (a, b)


def number(value):
    return float(value) if value not in (None, "") else 0.0


def summarize(rows, fields):
    out = {"reps": len(rows)}
    for field in fields:
        values = [number(row[field]) for row in rows]
        mean = statistics.fmean(values)
        std = statistics.stdev(values) if len(values) > 1 else 0.0
        out[f"{field}_mean"] = mean
        out[f"{field}_std"] = std
        out[f"{field}_ci95"] = 1.96 * std / math.sqrt(len(values))
    return out


with (RESULTS / "results.json").open(encoding="utf-8") as f:
    data = json.load(f)

protocol_fields = [
    "arr_slots", "makespan_min", "residual_operational", "residual_all",
    "delivery_coverage_operational", "confirmation_coverage_operational",
    "confirmation_coverage_all", "mean_tx_per_node", "max_tx_any_node",
    "originator_tx", "gossip_data", "gossip_ack", "arr_data", "arr_ack",
]
serial_fields = ["makespan_min", "mean_tx_per_node", "max_tx_any_node", "originator_tx"]

protocol_groups = defaultdict(list)
with (RESULTS / "protocol_runs.csv").open(encoding="utf-8", newline="") as f:
    protocol_runs = list(csv.DictReader(f))
for row in protocol_runs:
    key = (row["scenario"], int(row["n"]), float(row["eps"]), float(row["p"]), float(row["failure_rate"]))
    protocol_groups[key].append(row)
assert len(protocol_runs) == 8800
assert len(protocol_groups) == 44
assert all(len(rows) == 200 for rows in protocol_groups.values())

serial_groups = defaultdict(list)
with (RESULTS / "serial_runs.csv").open(encoding="utf-8", newline="") as f:
    serial_runs = list(csv.DictReader(f))
for row in serial_runs:
    key = (int(row["n"]), float(row["eps"]))
    serial_groups[key].append(row)
assert len(serial_runs) == 2000
assert len(serial_groups) == 10
assert all(len(rows) == 200 for rows in serial_groups.values())

recomputed_protocol = {}
for key, rows in protocol_groups.items():
    summary = summarize(rows, protocol_fields)
    summary["termination_with_nonempty_U_rate"] = statistics.fmean(
        1.0 if number(row["residual_all"]) > 0 else 0.0 for row in rows
    )
    recomputed_protocol[key] = summary

recomputed_serial = {key: summarize(rows, serial_fields) for key, rows in serial_groups.items()}

# Independently compare every aggregate metric in results.json with fresh CSV calculations.
for saved in data["protocol"]:
    key = (saved["scenario"], saved["n"], saved["eps"], saved["p"], saved["failure_rate"])
    fresh = recomputed_protocol[key]
    assert saved["reps"] == fresh["reps"] == 200
    for field in protocol_fields:
        for suffix in ("mean", "std", "ci95"):
            close(saved[f"{field}_{suffix}"], fresh[f"{field}_{suffix}"])
    close(saved["termination_with_nonempty_U_rate"], fresh["termination_with_nonempty_U_rate"])
    assert saved["r_g"] == math.ceil(3 * math.log2(saved["n"]))
    assert saved["base_rounds"] == 2 * saved["r_g"] + saved["k_ack"] - 1
for saved in data["serial"]:
    key = (saved["n"], saved["eps"])
    fresh = recomputed_serial[key]
    assert saved["reps"] == fresh["reps"] == 200
    for field in serial_fields:
        for suffix in ("mean", "std", "ci95"):
            close(saved[f"{field}_{suffix}"], fresh[f"{field}_{suffix}"])


def proto(n, eps, p=1.0, scenario="full", failure=0.0):
    return recomputed_protocol[(scenario, n, eps, p, failure)]


def serial(n, eps):
    return recomputed_serial[(n, eps)]


def pct(value, digits):
    return f"{100 * value:.{digits}f}%"


def speed(n, eps):
    return serial(n, eps)["makespan_min_mean"] / proto(n, eps)["makespan_min_mean"]


doc = Document(DOCX)
assert len(doc.tables) == 8
assert len(doc.inline_shapes) == 6
paragraphs = [p.text for p in doc.paragraphs]
body = "\n".join(paragraphs)
assert "Input: D, s, R_g, K, p; local informed=false, ack_count=0; originator A=empty" in body

# Legacy protocol/data remnants must be absent. Negated asymptotic claims are checked separately.
for token in ("t_list", "t_cnt", "67×", "no fixed infrastructure", "33356", "4462"):
    assert token.lower() not in body.lower(), token
assert not re.search(r"(?<!\d)6-byte", body, re.I)
assert "neither an O(log n)+o(n) total-makespan bound nor an unconditional Ω(n/log n) speedup theorem" in body
assert "ARR is not claimed to guarantee coverage under loss or failure" in body
assert not re.search(r"\b(?:TODO|TBD|PLACEHOLDER)\b", body, re.I)

captions = [text for text in paragraphs if re.match(r"^(?:Table|Fig\.)\s+\d+\.", text)]
for i in range(1, 9):
    assert sum(text.startswith(f"Table {i}.") for text in captions) == 1
for i in range(1, 7):
    assert sum(text.startswith(f"Fig. {i}.") for text in captions) == 1

# Journal-specific abstract, highlights, declarations, and cross-references.
abstract = paragraphs[paragraphs.index("Abstract") + 1]
abstract_words = len(abstract.split())
assert abstract_words <= 250, abstract_words
assert "Highlights" not in paragraphs
for heading in (
    "Funding", "Data Availability", "CRediT authorship contribution statement",
    "Declaration of Competing Interest",
    "Declaration of generative AI and AI-assisted technologies in the writing process",
):
    assert heading in paragraphs, heading
for i in range(1, 9):
    assert len(re.findall(rf"\bTable {i}\b", main_text if "main_text" in globals() else "\n".join(paragraphs[:paragraphs.index('References')]))) >= 2, i
for i in range(1, 7):
    assert re.search(rf"\bFigure {i}\b", "\n".join(paragraphs[:paragraphs.index("References")])), i

highlights_doc = Document(SUBMISSION / "Highlights_AdHoc_Networks.docx")
highlights = [p.text for p in highlights_doc.paragraphs if p.style.name.startswith("List Bullet")]
assert 3 <= len(highlights) <= 5
assert all(len(item) <= 85 for item in highlights), [len(item) for item in highlights]
caption_doc = Document(SUBMISSION / "Figure_Captions_AdHoc_Networks.docx")
caption_text = [p.text for p in caption_doc.paragraphs]
assert sum(text.startswith("Fig. ") for text in caption_text) == 6

# Horizontal table rules only, no vertical rules or cell shading.
for table in doc.tables:
    borders = table._tbl.tblPr.find(qn("w:tblBorders"))
    assert borders is not None
    for edge in ("left", "right", "insideV"):
        element = borders.find(qn(f"w:{edge}"))
        assert element is not None and element.get(qn("w:val")) == "nil", edge
    for cell in table._tbl.iter(qn("w:tc")):
        tc_pr = cell.find(qn("w:tcPr"))
        assert tc_pr is None or tc_pr.find(qn("w:shd")) is None

formula_paragraphs = [text for text in paragraphs if re.search(r"\(\d\)\s*$", text)]
assert len(formula_paragraphs) == 8, formula_paragraphs
assert [int(re.search(r"\((\d)\)\s*$", text).group(1)) for text in formula_paragraphs] == list(range(1, 9))

ref_heading = paragraphs.index("References")
reference_numbers = []
for text in paragraphs[ref_heading + 1:]:
    match = re.match(r"^\[(\d+)\]\s", text)
    if match:
        reference_numbers.append(int(match.group(1)))
assert reference_numbers == list(range(1, 33)), reference_numbers
main_text = "\n".join(paragraphs[:ref_heading])
cited = set()
for content in re.findall(r"\[([0-9,–\-\s]+)\]", main_text):
    for part in content.split(","):
        part = part.strip()
        if not part:
            continue
        bounds = re.split(r"[–-]", part)
        if len(bounds) == 1:
            cited.add(int(bounds[0]))
        else:
            assert len(bounds) == 2
            lo, hi = map(int, bounds)
            cited.update(range(lo, hi + 1))
assert cited == set(range(1, 33)), sorted(set(range(1, 33)) - cited)


def table_rows(index):
    return [[cell.text.strip() for cell in row.cells] for row in doc.tables[index].rows]


# Table 3: independent byte-budget calculations.
assert table_rows(2)[1:] == [
    ["BDS-2", "100 B", "16 B", "84 B", "21,420 B"],
    ["BDS-3", "1000 B", "16 B", "984 B", "250,920 B"],
]
assert (100 - 16) * 255 == 21420
assert (1000 - 16) * 255 == 250920

expected4 = [["n", "Serial mean (min)", "Protocol mean (min)", "Protocol 95% CI", "Observed speedup"]]
for n in (50, 100, 200, 500, 1000):
    g, s = proto(n, 0.05), serial(n, 0.05)
    expected4.append([str(n), f"{s['makespan_min_mean']:.2f}", f"{g['makespan_min_mean']:.2f}",
                      f"±{g['makespan_min_ci95']:.2f}", f"{speed(n, 0.05):.1f}×"])
assert table_rows(3) == expected4, (table_rows(3), expected4)

expected5 = [["ε", "p", "T mean (min)", "95% CI", "ARR slots", "C_ack, operating", "S/n"]]
for eps in (0.05, 0.20):
    for p in (1.0, 0.6):
        g = proto(500, eps, p)
        expected5.append([f"{eps:.2f}", f"{p:.1f}", f"{g['makespan_min_mean']:.2f}",
                          f"±{g['makespan_min_ci95']:.2f}", f"{g['arr_slots_mean']:.2f}",
                          pct(g["confirmation_coverage_operational_mean"], 2),
                          f"{g['mean_tx_per_node_mean']:.2f}"])
assert table_rows(4) == expected5, (table_rows(4), expected5)

expected6 = [["n", "Protocol S/n, p=1", "Protocol S/n, p=0.6", "Mean max node Sᵢ, p=1", "Serial S/n"]]
for n in (50, 100, 200, 500, 1000):
    g1, g06, s = proto(n, 0.05, 1.0), proto(n, 0.05, 0.6), serial(n, 0.05)
    expected6.append([str(n), f"{g1['mean_tx_per_node_mean']:.2f}", f"{g06['mean_tx_per_node_mean']:.2f}",
                      f"{g1['max_tx_any_node_mean']:.2f}", f"{s['mean_tx_per_node_mean']:.2f}"])
assert table_rows(5) == expected6, (table_rows(5), expected6)

expected7 = [["n", "Variant", "T mean (min)", "ARR slots", "C_ack, operating", "Runs with U≠∅"]]
for n in (500, 1000):
    for scenario, label in (("full", "K=3 + ARR"), ("one_shot_ack", "K=1 + ARR"), ("no_arr", "K=3, no ARR")):
        g = proto(n, 0.20, 1.0, scenario)
        expected7.append([str(n), label, f"{g['makespan_min_mean']:.2f}", f"{g['arr_slots_mean']:.2f}",
                          pct(g["confirmation_coverage_operational_mean"], 3),
                          pct(g["termination_with_nonempty_U_rate"], 1)])
assert table_rows(6) == expected7, (table_rows(6), expected7)

expected8 = [["ε", "Failed |F|/|D|", "T mean", "ARR slots", "C_ack, operating", "C_ack, all", "Mean |U|"]]
for eps in (0.05, 0.20):
    for failure in (0.01, 0.05):
        g = proto(500, eps, 1.0, "permanent_failure", failure)
        expected8.append([f"{eps:.2f}", pct(failure, 0), f"{g['makespan_min_mean']:.2f}",
                          f"{g['arr_slots_mean']:.2f}", pct(g["confirmation_coverage_operational_mean"], 2),
                          pct(g["confirmation_coverage_all_mean"], 2), f"{g['residual_all_mean']:.2f}"])
assert table_rows(7) == expected8, (table_rows(7), expected8)

# Verify all headline prose values against fresh calculations rather than saved prose constants.
headline = {
    "protocol_1000_005": f"{proto(1000, 0.05)['makespan_min_mean']:.2f}",
    "serial_1000_005": f"{serial(1000, 0.05)['makespan_min_mean']:.2f}",
    "speed_1000_005": f"{speed(1000, 0.05):.1f}×",
    "speed_1000_020": f"{speed(1000, 0.20):.1f}×",
    "one_shot_arr_1000": f"{proto(1000, 0.20, 1.0, 'one_shot_ack')['arr_slots_mean']:.2f}",
    "full_arr_1000": f"{proto(1000, 0.20, 1.0, 'full')['arr_slots_mean']:.2f}",
}
assert headline == {
    "protocol_1000_005": "62.12", "serial_1000_005": "1107.58",
    "speed_1000_005": "17.8×", "speed_1000_020": "21.0×",
    "one_shot_arr_1000": "310.13", "full_arr_1000": "12.37",
}
for value in headline.values():
    assert value in body, value
assert "99.18%" in body

figure_stems = ["fig1_state", "fig2_framework", "fig3_flow", "fig4_makespan", "fig5_speedup", "fig6_energy"]
figure_files = [BASE / "journal_revision_figures" / f"{stem}.png" for stem in figure_stems]
assert all(path.is_file() and path.stat().st_size > 10000 for path in figure_files)
source_png_hashes = sorted(hashlib.sha256(path.read_bytes()).hexdigest() for path in figure_files)
with zipfile.ZipFile(DOCX) as zf:
    assert zf.testzip() is None
    media = [name for name in zf.namelist() if name.startswith("word/media/")]
    assert len(media) == 6, media
    embedded_png_hashes = sorted(hashlib.sha256(zf.read(name)).hexdigest() for name in media)
    assert embedded_png_hashes == source_png_hashes
    footer_xml = "".join(
        zf.read(name).decode("utf-8") for name in zf.namelist()
        if name.startswith("word/footer") and name.endswith(".xml")
    )
    assert "PAGE" in footer_xml
line_numbers = doc.sections[0]._sectPr.find(qn("w:lnNumType"))
assert line_numbers is not None and line_numbers.get(qn("w:restart")) == "continuous"

for index, stem in enumerate(figure_stems, 1):
    for extension in ("png", "pdf"):
        separate = SUBMISSION / "figures" / f"Figure_{index}.{extension}"
        source = BASE / "journal_revision_figures" / f"{stem}.{extension}"
        assert separate.is_file(), separate
        assert hashlib.sha256(separate.read_bytes()).digest() == hashlib.sha256(source.read_bytes()).digest(), separate

report = {
    "status": "PASSED",
    "docx": str(DOCX),
    "protocol_run_records_recomputed": len(protocol_runs),
    "serial_run_records_recomputed": len(serial_runs),
    "protocol_configurations": len(protocol_groups),
    "serial_configurations": len(serial_groups),
    "tables_checked": 8,
    "numerical_tables_independently_rebuilt": [4, 5, 6, 7, 8],
    "figures": len(doc.inline_shapes),
    "equations": list(range(1, 9)),
    "references": list(range(1, 33)),
    "all_references_cited": True,
    "all_figures_and_tables_cross_referenced": True,
    "abstract_words": abstract_words,
    "separate_highlights": len(highlights),
    "highlight_max_characters": max(map(len, highlights)),
    "horizontal_table_rules_only": True,
    "cell_shading_absent": True,
    "continuous_line_numbers": True,
    "page_number_field": True,
    "embedded_and_separate_figures_match_sources": True,
    "required_declarations_present": True,
    "headline_values": headline,
    "legacy_remnants_found": False,
    "docx_zip_integrity": "PASSED",
    "visual_qa": "UNAVAILABLE: doc-k E_EMBED_UNREACHABLE (exit 5)",
}
REPORT.parent.mkdir(parents=True, exist_ok=True)
with REPORT.open("w", encoding="utf-8") as f:
    json.dump(report, f, ensure_ascii=False, indent=2)
print(json.dumps(report, ensure_ascii=False, indent=2))
