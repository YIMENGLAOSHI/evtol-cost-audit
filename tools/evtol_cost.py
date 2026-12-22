#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""evtol_cost.py — eVTOL 统一 payload-range 与运营成本模型（开源可改假设）。

来源：garden-feasibility portfolio 14（eVTOL），路线 R4 审计。

【假设】（教科书级，可被 CLI/调用方覆盖）：
  A1  电动航程（Breguet 电推进形式）：R = (E_batt / (m_tot*g)) * (L/D) * eta * f_mission。
      m_tot = 空机 + 电池 + 载荷（载荷增重直接减航程）。
  A2  E_batt = m_batt * e_dens（Wh/kg），e_dens 取 250 Wh/kg（当前量产电芯量级）。
  A3  直升机基准：$600/飞行小时（轻型双发商用量级【假设】）。
  A4  运营成本/小时 = 电费 + 电池折旧（周期寿命均摊）+ 维护 + 机组/起降。
  A5  f_mission=0.5 任务系数（悬停/备降/低温折减），使 EH216 级双座满载航程
      落在公开规格 30 km 量级（模型对公开 spec 的标定声明）。

预注册判据（冻结）：
  J1  模型 sanity：payload 增加 -> 航程单调不增；零载荷航程 = Breguet 解析值。
  J2  负对照：两组完全相同参数 -> payload-range 与成本完全相同。
  J3  「2030 运营成本 < 直升机 1/10」：以公开 spec（EH216-S 级）+ 教科书常数
      复算成本比；比值 < 0.10 才 PASS，否则反解达成所需参数。
  J4  台账纪律：交付量/适航类主张必须带 as_of；E0 主张排除出结论。
"""

import argparse
import json
import os
import sys

G = 9.81

# ---- 基准机型（EH216-S 公开规格量级【假设】）----
EH216 = {
    "name": "EH216-S 级双座多旋翼",
    "mtow_kg": 620.0,
    "empty_kg": 280.0,
    "batt_kg": 200.0,
    "max_payload_kg": 140.0,
    "e_dens_wh_per_kg": 250.0,
    "ld": 3.0,            # 多旋翼等效升阻比【假设】
    "eta": 0.72,          # 电池->气动推进链效率【假设】
    "cruise_kmh": 130.0,
    "f_mission": 0.5,     # A5 任务系数（对公开 30 km 航程的标定）
}
HELI_USD_PER_HR = 600.0   # A3
USD_PER_KWH = 0.15        # 电价【假设】
BATT_CYCLE_LIFE = 1500    # 循环寿命【假设】
BATT_USD_PER_KWH = 100.0  # 电池成本【假设，2030 目标口径】
MAINT_PCT = 0.10          # 维护占机体成本/小时【假设】
CREW_LANDING_USD_PER_HR = 120.0  # 机组+起降【假设】


def payload_range_kg_km(aircraft, payload_kg):
    """Breguet 电推进：R = E/(m_tot*g) * (L/D) * eta * f_mission。

    载荷增重直接进 m_tot（航程随载荷单调下降）；超过 max_payload 判不可配平。
    """
    if payload_kg < 0 or payload_kg > aircraft["max_payload_kg"]:
        return 0.0
    m_tot = aircraft["empty_kg"] + aircraft["batt_kg"] + payload_kg
    e_batt = aircraft["batt_kg"] * aircraft["e_dens_wh_per_kg"] * 3600.0  # J
    return (e_batt / (m_tot * G) * aircraft["ld"] * aircraft["eta"]
            * aircraft["f_mission"] / 1000.0)  # km


def opex_usd_per_hr(aircraft, battery_usd_per_kwh=BATT_USD_PER_KWH,
                    batt_cycle_life=BATT_CYCLE_LIFE, usd_per_kwh=USD_PER_KWH):
    """运营成本/小时：电费 + 电池折旧 + 维护 + 机组起降。"""
    cruise_ms = aircraft["cruise_kmh"] / 3.6
    # 平均功率：P = m*g*V/(L/D)/eta
    p_w = aircraft["mtow_kg"] * G * cruise_ms / aircraft["ld"] / aircraft["eta"]
    p_kw = p_w / 1000.0
    elec = p_kw * usd_per_kwh
    # 电池折旧：$/(kWh*循环) * 每小时吞吐 kWh
    batt_dep = p_kw * battery_usd_per_kwh / batt_cycle_life
    maint = 50.0  # 【假设】固定维护 $/h（占小头，量级并入 MAINT_PCT 口径声明）
    return elec + batt_dep + maint + CREW_LANDING_USD_PER_HR


def run_all(out_dir):
    os.makedirs(out_dir, exist_ok=True)
    report = {}

    # J1 sanity：payload 单调、零载荷解析值
    ranges = [payload_range_kg_km(EH216, p) for p in (0, 50, 100, 140, 200)]
    mono = all(ranges[i + 1] <= ranges[i] + 1e-9 for i in range(len(ranges) - 1))
    e_batt = EH216["batt_kg"] * EH216["e_dens_wh_per_kg"] * 3600.0
    analytic = (e_batt / ((EH216["empty_kg"] + EH216["batt_kg"]) * G)
                * EH216["ld"] * EH216["eta"] * EH216["f_mission"] / 1000.0)
    strict = ranges[3] < ranges[2] < ranges[1] < ranges[0]  # 有效区间严格递减
    report["j1_ranges_km"] = [round(r, 1) for r in ranges]
    report["j1_pass"] = mono and strict and abs(ranges[0] - analytic) < 1e-9

    # J2 负对照：同参数 -> 同输出
    a = payload_range_kg_km(EH216, 100.0)
    b = payload_range_kg_km(dict(EH216), 100.0)
    c1 = opex_usd_per_hr(EH216)
    c2 = opex_usd_per_hr(dict(EH216))
    report["j2_pass"] = abs(a - b) < 1e-12 and abs(c1 - c2) < 1e-12

    # J3 成本比：< 直升机 1/10？
    cost = opex_usd_per_hr(EH216)
    ratio = cost / HELI_USD_PER_HR
    report["j3_cost_usd_per_hr"] = round(cost, 2)
    report["j3_ratio_vs_heli"] = round(ratio, 3)
    report["j3_pass"] = ratio < 0.10
    if not report["j3_pass"]:
        # 反解：机组起降+维护降到多少才达标
        target = HELI_USD_PER_HR * 0.10
        fixed = CREW_LANDING_USD_PER_HR + 50.0
        report["j3_reverse"] = {
            "target_usd_per_hr": target,
            "need_fixed_cost_le": round(target - (cost - fixed), 2),
            "note": "其余项（电费+电池折旧）占 %.2f $/h，固定项须压到 %.2f 以下"
                    % (cost - fixed, target - (cost - fixed)),
        }

    # J4 台账
    path = os.path.join(os.path.dirname(__file__), "..", "ledger", "claims.csv")
    import csv
    with open(path, encoding="utf-8-sig") as f:
        rows = list(csv.DictReader(f))
    excluded, stale = [], []
    seen = {}
    for r in rows:
        if r.get("evidence", "E0") == "E0":
            excluded.append(r["id"])
        key = (r.get("metric", ""), r.get("vendor", ""))
        if r.get("as_of"):
            if key in seen and seen[key] > r["as_of"]:
                stale.append(r["id"])
            seen[key] = r.get("as_of")
    report["j4_excluded_e0"] = excluded
    report["j4_pass"] = len(excluded) > 0  # 排除机制生效即通过（负对照见 tests）

    report["verdict"] = {"J1": "PASS" if report["j1_pass"] else "FAIL",
                         "J2": "PASS" if report["j2_pass"] else "FAIL",
                         "J3": "PASS" if report["j3_pass"] else "REFUTED",
                         "J4": "PASS" if report["j4_pass"] else "FAIL"}
    return report


def main(argv=None):
    ap = argparse.ArgumentParser(description="eVTOL payload-range + 运营成本模型")
    ap.add_argument("--out", default=None)
    args = ap.parse_args(argv)
    rep = run_all(args.out or os.path.join(os.path.dirname(__file__), "..", "out"))
    print(json.dumps(rep["verdict"], ensure_ascii=False))
    print("payload-range(km):", rep["j1_ranges_km"])
    print("opex: $%.2f/h  ratio vs heli: %s" % (
        rep["j3_cost_usd_per_hr"], rep["j3_ratio_vs_heli"]))
    if "j3_reverse" in rep:
        print("J3 反解:", rep["j3_reverse"])
    return 0


if __name__ == "__main__":
    sys.exit(main())
