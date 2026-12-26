# -*- coding: utf-8 -*-
"""Invariant and formula checks for journal_revision_simulation.py."""
import math
import unittest

from journal_revision_simulation import (gossip_round_count, sim_protocol,
                                         sim_serial)


class ProtocolTests(unittest.TestCase):
    def test_schedule_and_bounded_termination(self):
        runs, agg = sim_protocol(30, 0.20, 0.6, reps=8, seed=7, audit=True)
        self.assertEqual(agg["r_g"], math.ceil(3 * math.log2(30)))
        self.assertEqual(agg["base_rounds"], 2 * agg["r_g"] + 2)
        for run in runs:
            self.assertLessEqual(run["arr_slots"], 10 * 29)
            self.assertLessEqual(run["makespan_min"], agg["base_rounds"] + 10 * 29)
            self.assertLessEqual(run["originator_tx"], agg["r_g"] + run["arr_slots"])

    def test_no_arr_ablation_has_zero_recovery_slots(self):
        runs, agg = sim_protocol(30, 0.20, 1.0, reps=8, seed=11,
                                 use_arr=False, audit=True)
        self.assertEqual(agg["arr_slots_mean"], 0)
        self.assertTrue(all(r["makespan_min"] == agg["base_rounds"] for r in runs))

    def test_permanent_failures_remain_unacknowledged(self):
        runs, agg = sim_protocol(40, 0.0, 1.0, failure_rate=0.10,
                                 reps=5, seed=13, l_arr=2, audit=True)
        for run in runs:
            self.assertEqual(run["permanent_failures"], 4)
            self.assertGreaterEqual(run["residual_all"], 4)
            self.assertEqual(run["residual_operational"], 0)
            self.assertEqual(run["confirmation_coverage_operational"], 1.0)
            self.assertAlmostEqual(run["confirmation_coverage_all"], 35 / 39)

    def test_zero_loss_full_coverage(self):
        runs, _ = sim_protocol(50, 0.0, 1.0, reps=3, seed=17, audit=True)
        self.assertTrue(all(r["residual_all"] == 0 for r in runs))
        self.assertTrue(all(r["confirmation_coverage_all"] == 1 for r in runs))

    def test_serial_matches_contact_ack_model(self):
        _, agg = sim_serial(50, 0.20, reps=50, seed=19)
        expected = 49 / 0.64
        self.assertAlmostEqual(agg["analytic_mean_makespan_min"], expected)
        self.assertLess(abs(agg["makespan_min_mean"] - expected), 8.0)


if __name__ == "__main__":
    unittest.main()
