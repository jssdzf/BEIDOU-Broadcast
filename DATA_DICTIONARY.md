# Data dictionary

All CSV files use UTF-8 and comma-separated columns. Empty `arr_data` and `arr_ack` cells denote zero. Each configuration contains 200 repetitions with master seed 20261226.

## `journal_revision_results/protocol_runs.csv`

One row per protocol simulation run (8,800 rows; 44 configurations).

| Column | Meaning |
|---|---|
| `scenario` | `full`, `one_shot_ack`, `no_arr`, or `permanent_failure` |
| `n` | Total terminals, including the originator |
| `eps` | Independent loss probability for each data or ACK transmission |
| `p` | Forwarding probability in each gossip round |
| `failure_rate` | Fraction of non-originator terminals permanently unavailable |
| `rep` | Zero-based repetition index |
| `seed` | Per-run random seed recorded by the simulator |
| `gossip_rounds` | Fixed `R_g = ceil(3 log2 n)` |
| `ack_rounds` | Paired and drain acknowledgment rounds |
| `arr_slots` | Direct single-target ARR originator slots |
| `makespan_min` | End-to-end protocol duration in minutes |
| `operational_targets` | Targets not permanently failed |
| `permanent_failures` | Number of permanently failed targets |
| `residual_operational` | Unconfirmed operating targets at termination |
| `residual_all` | Unconfirmed targets, including permanent failures |
| `delivery_coverage_operational` | Delivered operating targets / operating targets |
| `confirmation_coverage_operational` | Confirmed operating targets / operating targets |
| `confirmation_coverage_all` | Confirmed targets / all non-originator terminals |
| `mean_tx_per_node` | Total data and ACK transmissions divided by `n` |
| `max_tx_any_node` | Maximum transmissions by any terminal in this run |
| `originator_tx` | Originator data transmissions |
| `gossip_data` | Gossip-phase data transmissions |
| `gossip_ack` | Gossip/drain-phase ACK transmissions |
| `arr_data` | Direct ARR data transmissions |
| `arr_ack` | Successful ARR-target ACK transmissions |
| `deliveries` | Terminals informed during gossip |
| `ack_successes` | Successful ACK receptions counted by the simulator |

## `journal_revision_results/serial_runs.csv`

One row per originator-only serial-unicast run (2,000 rows; 10 configurations). Fields shared with the protocol CSV have the same meaning. Serial unicast is evaluated only without permanent failures.

## Aggregate files

- `protocol_summary.csv` and `serial_summary.csv`: sample mean, sample standard deviation (`_std`), and normal 95% confidence interval half-width (`_ci95`) for each metric.
- `results.json`: the same aggregates in nested JSON form, plus experiment metadata.
- `metadata.json`: protocol schedule, master seed, repetition count, and model assumptions.
- `verification_report.json`: output of the independent artifact verifier.

The confidence interval is `1.96 * sample_std / sqrt(200)`. `termination_with_nonempty_U_rate` is the fraction of runs ending with at least one unconfirmed target.

## Figure files

`journal_revision_figures/` contains six PNG review images and six matching vector PDF files. Figures 1–3 are black-and-white framework diagrams; all figure text is pure black. Figures 4–6 are generated directly from `results.json`.
