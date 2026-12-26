# -*- coding: utf-8 -*-
"""Reproducible simulations for the revised MAS-RRF-ARR manuscript.

Protocol implemented exactly as described in the revised manuscript:
* Gossip (G) and acknowledgment (A) rounds alternate. Each terminal sends at
  most once in a round. Only G rounds change the informed set.
* Every informed non-originator makes K_ACK blind ACK transmissions in A
  rounds. There is no ACK-of-ACK and no persistent-until-confirmed state.
* After the final G/A pair, K_ACK-1 additional A rounds ensure that even a
  terminal informed by the last gossip round completes its K_ACK attempts.
* ARR uses one direct single-recipient message per originator slot. A target
  acknowledges a successfully received direct message using its own token.
* At most L_ARR recovery passes are made. Permanent failures and finite caps
  can leave a nonempty residual; no unconditional coverage guarantee is made.

Time unit: one 60-second originator/terminal token interval = one minute.
The simulation assumes single-frame messages, synchronized rounds, complete
membership, independent losses, and no satellite/ground-center queueing.
"""
from __future__ import annotations

import argparse
import csv
import json
import math
import random
import statistics
from collections import Counter
from pathlib import Path

BASE = Path(__file__).resolve().parent
OUT = BASE / "journal_revision_results"
DELTA_MIN = 1.0
K_ACK = 3
L_ARR = 10
REPS = 200
SEED = 20261226


def gossip_round_count(n: int) -> int:
    """Fixed schedule R_g = ceil(3 log2 n); not a coverage proof."""
    return max(1, math.ceil(3 * math.log2(n)))


def mean(xs):
    return statistics.mean(xs) if xs else 0.0


def std(xs):
    return statistics.stdev(xs) if len(xs) > 1 else 0.0


def ci95(xs):
    return 1.96 * std(xs) / math.sqrt(len(xs)) if len(xs) > 1 else 0.0


def sim_protocol(n, eps, p, failure_rate=0.0, reps=REPS, seed=SEED,
                 k_ack=K_ACK, l_arr=L_ARR, use_arr=True, audit=False):
    """Return raw run records and aggregate metrics for one configuration."""
    if n < 2 or not 0 <= eps < 1 or not 0 <= p <= 1:
        raise ValueError("Require n>=2, 0<=eps<1, and 0<=p<=1")
    if not 0 <= failure_rate < 1 or k_ack < 1 or l_arr < 0:
        raise ValueError("Invalid failure rate or protocol cap")
    r_g = gossip_round_count(n)
    base_rounds = 2 * r_g + k_ack - 1
    runs = []
    for rep in range(reps):
        rng = random.Random(seed + 10007 * rep + 1000003 * n
                            + 1009 * int(round(eps * 100))
                            + 9176 * int(round(p * 100))
                            + 37 * int(round(failure_rate * 1000))
                            + 11 * k_ack + 101 * l_arr + (0 if use_arr else 7))
        failed = [False] * n
        if failure_rate:
            # Exact realized failure count, sampled without replacement.
            f_count = int(round((n - 1) * failure_rate))
            for v in rng.sample(range(1, n), f_count):
                failed[v] = True
        informed = [False] * n
        informed[0] = True
        acked = [False] * n
        acked[0] = True
        ack_attempts = [0] * n
        tx = [0] * n
        counts = Counter()

        for g in range(r_g):
            # G round: failures can neither forward nor receive. Deliveries
            # become effective at the end of the round (synchronous model).
            new_informed = []
            senders = [u for u in range(n) if informed[u] and not failed[u]]
            for u in senders:
                if rng.random() < p:
                    v = rng.randrange(n - 1)
                    if v >= u:
                        v += 1
                    tx[u] += 1
                    counts["gossip_data"] += 1
                    if audit:
                        assert tx[u] <= 2 * (g + 1)  # coarse per-pair bound
                    if not failed[v] and rng.random() >= eps and not informed[v]:
                        new_informed.append(v)
            for v in set(new_informed):
                informed[v] = True
                counts["deliveries"] += 1

            # A round: exactly K blind attempts over time; the terminal does
            # not stop early because it receives no ACK-of-ACK.
            for u in range(1, n):
                if informed[u] and not failed[u] and ack_attempts[u] < k_ack:
                    ack_attempts[u] += 1
                    tx[u] += 1
                    counts["gossip_ack"] += 1
                    if rng.random() >= eps:
                        acked[u] = True
                        counts["ack_successes"] += 1
            if audit:
                assert all(a <= k_ack for a in ack_attempts)
                # In a G/A pair each node has at most one G and one A send.
                assert all(tx[u] <= 2 * (g + 1) for u in range(n))

        # Drain ACK opportunities for terminals informed in the last G round.
        for _ in range(k_ack - 1):
            for u in range(1, n):
                if informed[u] and not failed[u] and ack_attempts[u] < k_ack:
                    ack_attempts[u] += 1
                    tx[u] += 1
                    counts["gossip_ack"] += 1
                    if rng.random() >= eps:
                        acked[u] = True
                        counts["ack_successes"] += 1

        if audit:
            assert all((failed[u] or not informed[u]
                        or ack_attempts[u] == k_ack) for u in range(1, n))

        # ARR: one originator message per slot, exactly one target per message.
        arr_slots = 0
        if use_arr:
            for _pass in range(l_arr):
                missing = [v for v in range(1, n) if not acked[v]]
                if not missing:
                    break
                rng.shuffle(missing)  # order only; no multi-target list
                for v in missing:
                    arr_slots += 1
                    tx[0] += 1
                    counts["arr_data"] += 1
                    if not failed[v] and rng.random() >= eps:
                        informed[v] = True
                        tx[v] += 1
                        counts["arr_ack"] += 1
                        if rng.random() >= eps:
                            acked[v] = True
                            counts["ack_successes"] += 1
                    if audit:
                        assert tx[0] <= r_g + arr_slots

        operational = [v for v in range(1, n) if not failed[v]]
        op_count = len(operational)
        residual_op = sum(not acked[v] for v in operational)
        delivered_op = sum(informed[v] for v in operational)
        total_tx = sum(tx)
        runs.append({
            "rep": rep,
            "seed": seed + 10007 * rep + 1000003 * n,
            "gossip_rounds": r_g,
            "ack_rounds": r_g + k_ack - 1,
            "arr_slots": arr_slots,
            "makespan_min": base_rounds + arr_slots,
            "operational_targets": op_count,
            "permanent_failures": n - 1 - op_count,
            "residual_operational": residual_op,
            "residual_all": sum(not acked[v] for v in range(1, n)),
            "delivery_coverage_operational": delivered_op / op_count if op_count else 1.0,
            "confirmation_coverage_operational": 1 - residual_op / op_count if op_count else 1.0,
            "confirmation_coverage_all": sum(acked[1:]) / (n - 1),
            "mean_tx_per_node": total_tx / n,
            "max_tx_any_node": max(tx),
            "originator_tx": tx[0],
            **counts,
        })

    keys = ["arr_slots", "makespan_min", "residual_operational", "residual_all",
            "delivery_coverage_operational", "confirmation_coverage_operational",
            "confirmation_coverage_all", "mean_tx_per_node", "max_tx_any_node",
            "originator_tx", "gossip_data", "gossip_ack", "arr_data", "arr_ack"]
    aggregate = {
        "n": n, "eps": eps, "p": p, "failure_rate": failure_rate,
        "reps": reps, "r_g": r_g, "base_rounds": base_rounds,
        "k_ack": k_ack, "l_arr": l_arr if use_arr else 0,
        "use_arr": use_arr,
    }
    for key in keys:
        values = [r.get(key, 0) for r in runs]
        aggregate[key + "_mean"] = mean(values)
        aggregate[key + "_std"] = std(values)
        aggregate[key + "_ci95"] = ci95(values)
    aggregate["termination_with_nonempty_U_rate"] = mean(
        [float(r["residual_all"] > 0) for r in runs])
    return runs, aggregate


def sim_serial(n, eps, reps=REPS, seed=SEED):
    """Serial direct unicast until every target confirms; no failure case."""
    runs = []
    for rep in range(reps):
        rng = random.Random(seed + 200000 + 10007 * rep + 1000003 * n
                            + 1009 * int(round(eps * 100)))
        acked = [False] * n
        acked[0] = True
        source_tx = 0
        ack_tx = 0
        while not all(acked[1:]):
            for v in range(1, n):
                if not acked[v]:
                    source_tx += 1
                    if rng.random() >= eps:
                        ack_tx += 1
                        if rng.random() >= eps:
                            acked[v] = True
            if source_tx > 10000000:
                raise RuntimeError("Serial baseline safety cap exceeded")
        runs.append({
            "rep": rep, "makespan_min": source_tx,
            "mean_tx_per_node": (source_tx + ack_tx) / n,
            "max_tx_any_node": source_tx,
            "originator_tx": source_tx,
            "confirmation_coverage_operational": 1.0,
        })
    aggregate = {"n": n, "eps": eps, "reps": reps,
                 "q": (1 - eps) ** 2,
                 "analytic_mean_makespan_min": (n - 1) / (1 - eps) ** 2}
    for key in ["makespan_min", "mean_tx_per_node", "max_tx_any_node",
                "originator_tx", "confirmation_coverage_operational"]:
        vals = [r[key] for r in runs]
        aggregate[key + "_mean"] = mean(vals)
        aggregate[key + "_std"] = std(vals)
        aggregate[key + "_ci95"] = ci95(vals)
    return runs, aggregate


def _write_csv(path, rows):
    if not rows:
        return
    keys = sorted({k for row in rows for k in row})
    with path.open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=keys)
        writer.writeheader()
        writer.writerows(rows)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--reps", type=int, default=REPS)
    parser.add_argument("--quick", action="store_true",
                        help="Reduced smoke-test grid; not for manuscript data")
    parser.add_argument("--audit", action="store_true")
    args = parser.parse_args()
    OUT.mkdir(exist_ok=True)
    reps = args.reps
    ns = [50, 100] if args.quick else [50, 100, 200, 500, 1000]
    configurations = []
    serial_runs, protocol_runs = [], []
    serial_summary, protocol_summary = [], []

    for n in ns:
        for eps in [0.05, 0.20]:
            for p in [0.6, 1.0]:
                configurations.append(("full", n, eps, p, 0.0, K_ACK, True))
            # Ablations use p=1: one-shot ACK and no ARR.
            configurations.append(("one_shot_ack", n, eps, 1.0, 0.0, 1, True))
            configurations.append(("no_arr", n, eps, 1.0, 0.0, K_ACK, False))
    # Permanent failures: denominator is explicitly the operating targets.
    fail_ns = [100] if args.quick else [500]
    for n in fail_ns:
        for eps in [0.05, 0.20]:
            for failure_rate in [0.01, 0.05]:
                configurations.append(("permanent_failure", n, eps, 1.0,
                                       failure_rate, K_ACK, True))

    for idx, (scenario, n, eps, p, fail, k, use_arr) in enumerate(configurations):
        runs, agg = sim_protocol(n, eps, p, fail, reps, SEED, k, L_ARR,
                                 use_arr, args.audit)
        for run in runs:
            run.update({"scenario": scenario, "n": n, "eps": eps, "p": p,
                        "failure_rate": fail})
        agg["scenario"] = scenario
        protocol_runs.extend(runs)
        protocol_summary.append(agg)
        print(f"[{idx+1}/{len(configurations)}] {scenario} n={n} eps={eps} "
              f"p={p} f={fail}: T={agg['makespan_min_mean']:.2f} min, "
              f"C_op={agg['confirmation_coverage_operational_mean']:.6f}, "
              f"ARR={agg['arr_slots_mean']:.2f}", flush=True)

    for n in ns:
        for eps in [0.05, 0.20]:
            runs, agg = sim_serial(n, eps, reps)
            for run in runs:
                run.update({"n": n, "eps": eps})
            serial_runs.extend(runs)
            serial_summary.append(agg)
            print(f"serial n={n} eps={eps}: T={agg['makespan_min_mean']:.2f} "
                  f"min (analytic {agg['analytic_mean_makespan_min']:.2f})",
                  flush=True)

    metadata = {
        "protocol": "Alternating G/A rounds; K blind ACKs; direct single-target ARR",
        "delta_seconds": 60, "seed": SEED, "reps": reps,
        "r_g": "ceil(3*log2(n))", "k_ack": K_ACK, "l_arr": L_ARR,
        "quick": args.quick,
        "assumptions": [
            "single-frame message", "complete membership and synchronized rounds",
            "independent message/ACK losses", "one uplink per terminal per round",
            "unlimited aggregate satellite/ground-center scheduling capacity",
            "no propagation or queueing delay beyond the token interval",
        ],
    }
    _write_csv(OUT / "protocol_runs.csv", protocol_runs)
    _write_csv(OUT / "protocol_summary.csv", protocol_summary)
    _write_csv(OUT / "serial_runs.csv", serial_runs)
    _write_csv(OUT / "serial_summary.csv", serial_summary)
    with (OUT / "results.json").open("w", encoding="utf-8") as f:
        json.dump({"metadata": metadata, "protocol": protocol_summary,
                   "serial": serial_summary}, f, ensure_ascii=False, indent=2)
    with (OUT / "metadata.json").open("w", encoding="utf-8") as f:
        json.dump(metadata, f, ensure_ascii=False, indent=2)
    print(f"SAVED {OUT}")


if __name__ == "__main__":
    main()
