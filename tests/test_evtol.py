#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""evtol-cost-audit 测试（零第三方依赖）。"""
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "tools"))

import evtol_cost as ec


class TestPayloadRange(unittest.TestCase):
    def test_monotone_j1(self):
        """J1：载荷增重 -> 航程严格递减；超载荷判不可配平。"""
        rs = [ec.payload_range_kg_km(ec.EH216, p) for p in (0, 50, 100, 140)]
        for i in range(len(rs) - 1):
            self.assertGreater(rs[i], rs[i + 1])
        self.assertEqual(ec.payload_range_kg_km(ec.EH216, 200), 0.0)

    def test_analytic_zero_payload_j1(self):
        r = ec.payload_range_kg_km(ec.EH216, 0)
        e = ec.EH216["batt_kg"] * ec.EH216["e_dens_wh_per_kg"] * 3600.0
        ana = (e / ((ec.EH216["empty_kg"] + ec.EH216["batt_kg"]) * ec.G)
               * ec.EH216["ld"] * ec.EH216["eta"] * ec.EH216["f_mission"] / 1000.0)
        self.assertAlmostEqual(r, ana, places=9)

    def test_calibration_to_public_spec(self):
        """标定声明：满载航程落 30 km 量级（公开规格）。"""
        r = ec.payload_range_kg_km(ec.EH216, 140)
        self.assertGreater(r, 25.0)
        self.assertLess(r, 35.0)

    def test_negative_control_j2(self):
        """J2：同参数 -> 输出恒同。"""
        self.assertEqual(ec.payload_range_kg_km(ec.EH216, 100),
                         ec.payload_range_kg_km(dict(ec.EH216), 100))
        self.assertEqual(ec.opex_usd_per_hr(ec.EH216),
                         ec.opex_usd_per_hr(dict(ec.EH216)))


class TestCost(unittest.TestCase):
    def test_opex_sane(self):
        c = ec.opex_usd_per_hr(ec.EH216)
        self.assertGreater(c, 50)
        self.assertLess(c, 500)

    def test_battery_cost_monotone(self):
        """结构质：电池越贵运营成本越高。"""
        c1 = ec.opex_usd_per_hr(ec.EH216, battery_usd_per_kwh=50)
        c2 = ec.opex_usd_per_hr(ec.EH216, battery_usd_per_kwh=200)
        self.assertGreater(c2, c1)

    def test_j3_reverse_solve_present(self):
        rep = ec.run_all(os.path.join(HERE, "..", "out"))
        self.assertEqual(rep["verdict"]["J3"], "REFUTED")
        self.assertIn("j3_reverse", rep)
        self.assertLess(rep["j3_ratio_vs_heli"], 1.0)


class TestLedger(unittest.TestCase):
    def test_j4_e0_excluded(self):
        rep = ec.run_all(os.path.join(HERE, "..", "out"))
        self.assertIn("V-05", rep["j4_excluded_e0"])
        self.assertIn("V-06", rep["j4_excluded_e0"])
        self.assertEqual(rep["verdict"]["J4"], "PASS")


if __name__ == "__main__":
    unittest.main()
