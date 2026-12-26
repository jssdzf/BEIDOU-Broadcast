# MAS-RRF-ARR reproducibility artifact

Source code, raw per-run data, aggregate results, and publication figures for:

**Parallel Gossip Broadcast with Bounded Acknowledgment and Residual Recovery for BeiDou RDSS Short Messages**

The artifact implements alternating gossip/acknowledgment rounds, three blind ACK attempts, ACK drain rounds, and at most ten direct single-target residual-recovery passes. It does **not** claim unconditional logarithmic total makespan or guaranteed delivery to permanently failed terminals.

## Contents

```text
journal_revision_simulation.py   Protocol and serial-baseline simulator
test_journal_revision.py         Protocol invariant and formula tests
journal_revision_figures.py      Six figures; PNG and vector PDF output
build_journal_revision.py        Earlier manuscript/table generator
build_adhoc_submission.py        Final journal DOCX and separate-figure generator
build_cover_letter.py            Editable English cover-letter generator
audit_adhoc.py                   Full-text, table, citation, and format audit
verify_reproducibility.py        Independent raw-data and artifact verifier
journal_revision_results/        Raw CSV, aggregate CSV/JSON, and metadata
journal_revision_figures/        Six PNG and six vector PDF figures
DATA_DICTIONARY.md               Column definitions and units
```

## Verified environment

- Python 3.12.16
- numpy 2.4.4
- matplotlib 3.10.9
- python-docx 1.2.0
- Pillow 12.2.0

The simulator and unit tests use only the Python standard library. Figure generation, document generation, and image verification use the packages in `requirements.txt`.

## Quick verification

Create and activate a virtual environment, then install dependencies:

```bash
python -m pip install -r requirements.txt
python -m unittest -v test_journal_revision.py
python verify_reproducibility.py
```

The verifier independently recomputes every aggregate mean, sample standard deviation, and 95% confidence interval from the raw CSV records. It also checks configuration counts, schedule formulas, headline results, vector-PDF presence, and black-and-white framework artwork.

Expected totals:

- 8,800 protocol runs in 44 configurations
- 2,000 serial-baseline runs in 10 configurations
- 200 independent repetitions per configuration
- Master seed: `20261226`
- Six PNG figures and six vector PDF figures

## Regenerate figures and the final submission

```bash
python journal_revision_figures.py
python build_adhoc_submission.py
python build_cover_letter.py
python audit_adhoc.py
python verify_reproducibility.py
```

Figures are written to `journal_revision_figures/`. The final document builder writes the manuscript, auxiliary DOCX files, and twelve separate figure files to `AdHoc_Networks_submmision/`. The audit independently rebuilds numerical tables from the raw CSV data and checks citations, declarations, abstract length, highlights, table rules, and image consistency. Audit output is written to `work_journal_revision/adhoc_audit.json`; generated documents and working reports are intentionally excluded from Git.

## Repeat the full simulation

Run this in a separate working copy if you need to preserve the shipped results:

```bash
python journal_revision_simulation.py --reps 200 --audit
```

For a small smoke test only:

```bash
python journal_revision_simulation.py --quick --reps 20 --audit
```

**Warning:** both commands overwrite files in `journal_revision_results/`. The quick configuration is not the experiment reported in the manuscript.

## Principal verified results

At `n = 1000`, `ε = 0.05`, and `p = 1.0`:

| Method | Mean makespan |
|---|---:|
| MAS-RRF-ARR | 62.12 min |
| Serial unicast | 1107.58 min |

The observed ratio of independently simulated means is 17.8×. The maximum reported observed ratio is 21.0× at `n = 1000` and `ε = 0.20`.

With 1% and 5% permanent failures, the reported operating-target confirmation remains 100%, but all-target confirmation is approximately 99% and 95%, respectively. The residual set and ARR cost are reported explicitly.

## Model limitations

The experiments assume a single-frame message, complete membership, synchronized rounds, independent homogeneous losses, and an ideal aggregate scheduler. They do not model finite satellite/ground-center capacity, collisions, queueing, correlated outages, coordinator succession, or hardware energy consumption. Results are simulation evidence, not a hardware deployment guarantee.
