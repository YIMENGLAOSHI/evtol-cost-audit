# evtol-cost-audit — eVTOL 统一 payload-range 与运营成本审计（garden-feasibility 14 号执行线）

> [!NOTE]
> **📌 仓库状态** · 🟢 活跃 · `Python` · 最近推送 2026-12-24 · 提交历史见 [commits](https://github.com/YIMENGLAOSHI/evtol-cost-audit/commits/main) · **research-os 方法与执行线**
> 🏠 [账户主页](https://github.com/YIMENGLAOSHI) ｜ 🗂 [全目录 garden-index](https://github.com/YIMENGLAOSHI/garden-index) ｜ 📜 [运营登记 garden-registry](https://github.com/YIMENGLAOSHI/garden-registry)

开源 Breguet 电推进航程模型 + 运营成本模型，「2030 成本 < 直升机 1/10」复算。
零第三方依赖（Python 3.8+），判据冻结于代码。

## 一键复现

```
python tools/evtol_cost.py            # J1-J4
python -m unittest discover tests     # 8 tests
```

## 核心结论（docs/RESULTS.md）

- **J3 REFUTED**：EH216 级 $192/h vs 直升机 $600/h = **0.32**，距 1/10 差 3.2 倍。
- **反解**：电耗+电池折旧仅 $22/h；瓶颈是固定项 $170/h（机组/起降/维护）
  ——达到 1/10 需无人驾驶 + 低成本起降场（运营范式变革）。
- payload-range 标定：满载 140 kg → 32.0 km ≈ 公开规格 30 km。

## 目录

- `tools/evtol_cost.py` — 航程 + 成本模型（含 J3 反解）
- `ledger/claims.csv` — 8 条主张（含负对照 V-08，E0 排除 V-05/V-06）
- `docs/` — 审计方法与结论
- `external/` — C-EV2 外协五件套（三机型实证，EXTERNAL_NOT_RUN）
- `tests/` — 8 项 unittest
