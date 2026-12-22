#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""analyze_evtol_external.py — 外协 spec/成本数据一键重跑（E-J2/E-J3）。

用法: python analyze_evtol_external.py external/data.csv
EXTERNAL_NOT_RUN：数据未到时打印状态并退出码 2。
"""
import csv
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "tools"))
import evtol_cost as ec  # noqa: E402


def main(argv=None):
    argv = argv or sys.argv[1:]
    if not argv:
        print("（EXTERNAL_NOT_RUN：三机型 spec/成本数据未到）")
        return 2
    with open(argv[0], encoding="utf-8-sig") as f:
        rows = list(csv.DictReader(f))
    ac = dict(ec.EH216)
    for r in rows:
        if not r.get("source_url"):
            print("拒收（缺来源）:", r.get("item"))
            continue
        item, val = r.get("item"), r.get("value")
        try:
            val = float(val)
        except (TypeError, ValueError):
            continue
        if item == "mtow":
            ac["mtow_kg"] = val
        elif item == "batt_kg":
            ac["batt_kg"] = val
        elif item == "e_dens":
            ac["e_dens_wh_per_kg"] = val
    cost = ec.opex_usd_per_hr(ac)
    ratio = cost / ec.HELI_USD_PER_HR
    print("E-J3 重跑: opex $%.2f/h  ratio %.3f（阈值 0.10 不挪动）" % (cost, ratio))
    return 0


if __name__ == "__main__":
    sys.exit(main())
