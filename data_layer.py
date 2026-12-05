#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
data_layer.py — P5.1 数据层：CSV 加载与索引

只做三件事：读盘、对齐编号、建索引。
不含任何判定规则，不依赖 Streamlit，从任意工作目录启动都不会崩。

用法：
    python data_layer.py     # 自检：各表行数与 §2.3 基线逐项比对
"""
from __future__ import annotations

import csv
import re
import unicodedata
from collections import defaultdict
from pathlib import Path

_HERE = Path(__file__).resolve().parent
# 程序与 02_data 同级（P5.1 约定 Path(__file__).parent / "02_data"）
DATA_DIR = _HERE / "02_data"
if not DATA_DIR.is_dir():
    # 兼容把程序放进子目录的布局（P5.1 正文写的是 parent.parent）
    DATA_DIR = _HERE.parent / "02_data"

GUIDE_FILE = "老年多重用药安全审查指南_v1.md"


def _read(name: str, data_dir: Path = DATA_DIR) -> list[dict[str, str]]:
    """读取一个 CSV，返回 list[dict[str, str]]。

    统一用 utf-8-sig：这些文件带 BOM，用 utf-8 会把首列名读成 "\\ufeffid"。
    """
    path = Path(data_dir) / name
    with path.open("r", encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def stage_of(egfr: float) -> str:
    """eGFR → CKD 分期；分界 90 / 60 / 45 / 30 / 15。"""
    e = float(egfr)
    if e >= 90:
        return "G1"
    if e >= 60:
        return "G2"
    if e >= 45:
        return "G3a"
    if e >= 30:
        return "G3b"
    if e >= 15:
        return "G4"
    return "G5"


class Graph:
    """一次性载入全部 CSV，并建立四个查询索引。"""

    def __init__(self, data_dir: str | Path | None = None) -> None:
        self.data_dir = Path(data_dir) if data_dir is not None else DATA_DIR
        if not self.data_dir.is_dir():
            raise FileNotFoundError(f"数据目录不存在：{self.data_dir}")

        # ---- 实体表：dict[id, row] ----
        self.drugs = {r["id"]: r for r in _read("drugs.csv", self.data_dir)}
        self.diseases = {r["id"]: r for r in _read("diseases.csv", self.data_dir)}
        self.adrs = {r["id"]: r for r in _read("adr.csv", self.data_dir)}
        self.conditions = {r["id"]: r for r in _read("conditions.csv", self.data_dir)}
        self.foods = {r["id"]: r for r in _read("foods.csv", self.data_dir)}
        self.stages = {r["id"]: r for r in _read("renal_stages.csv", self.data_dir)}
        self.patients = {r["id"]: r for r in _read("patients.csv", self.data_dir)}

        # ---- 关系表：list[row] ----
        self.interactions = _read("drug_drug.csv", self.data_dir)
        self.drug_disease = _read("drug_disease.csv", self.data_dir)
        self.renal = _read("renal_adjust.csv", self.data_dir)
        self.alternatives = _read("alternatives.csv", self.data_dir)
        self.treats = _read("treats.csv", self.data_dir)
        self.drug_food = _read("drug_food.csv", self.data_dir)

        self._build_indexes()

    # ------------------------------------------------------------------
    # 索引
    # ------------------------------------------------------------------
    def _build_indexes(self) -> None:
        # 药对索引必须双向填充：drug_drug.csv 每对只存一行，
        # 而患者用药列表的顺序是随机的。只填 a→b 会让 H7
        # （美托洛尔 × 多奈哌齐）在患者先勾选多奈哌齐时漏掉。
        self.ix_pair: dict[str, dict[str, dict[str, str]]] = defaultdict(dict)
        for r in self.interactions:
            self.ix_pair[r["drug_a"]][r["drug_b"]] = r
            self.ix_pair[r["drug_b"]][r["drug_a"]] = r

        # 药 → 目标（疾病 / 状态 / ADR）
        self.ix_dd: dict[str, dict[str, dict[str, str]]] = defaultdict(dict)
        for r in self.drug_disease:
            self.ix_dd[r["drug_id"]][r["target_id"]] = r

        # 药 → ADR：drug_disease 中 target_id 命中 adr 表的行
        self.ix_adr: dict[str, dict[str, dict[str, str]]] = defaultdict(dict)
        for r in self.drug_disease:
            if r["target_id"] in self.adrs:
                self.ix_adr[r["drug_id"]][r["target_id"]] = r

        # 药 × 分期 → 剂量规则
        self.ix_renal: dict[str, dict[str, dict[str, str]]] = defaultdict(dict)
        for r in self.renal:
            self.ix_renal[r["drug_id"]][r["stage"]] = r

    # ------------------------------------------------------------------
    # 取名
    # ------------------------------------------------------------------
    def dname(self, mid: str) -> str:
        """药物 id → 中文名；未命中原样返回。"""
        row = self.drugs.get(mid)
        return row["name"] if row else mid

    def sname(self, sid: str) -> str:
        """疾病 / 状态 / ADR id → 中文名；疾病名去掉括号部分。

        「冠心病（含PCI术后）」→「冠心病」
        """
        for table in (self.diseases, self.conditions, self.adrs):
            row = table.get(sid)
            if row:
                return re.sub(r"[（(][^）)]*[）)]", "", row["name"]).strip()
        return sid

    @staticmethod
    def stage_of(egfr: float) -> str:
        """直接转调模块级函数。"""
        return stage_of(egfr)

    # ------------------------------------------------------------------
    # 全局计数（全部现算，不写死）
    # ------------------------------------------------------------------
    def global_counts(self) -> dict[str, int]:
        """P5 索引 §4 的 15 项全局计数。"""
        gf = [r for r in self.drug_food if r["food_id"] == "F1"]
        abs_pairs = [r for r in self.interactions if r["level"] == "absolute"]
        abs_dd = [
            r
            for r in self.drug_disease
            if r["relation"] == "CONTRAINDICATED_IN" and r["level"] == "absolute"
        ]
        g4_forbidden = {
            r["drug_id"]
            for r in self.renal
            if r["stage"] == "G4" and r["action"] == "forbidden"
        }
        g4_adjusted = {
            r["drug_id"]
            for r in self.renal
            if r["stage"] == "G4" and r["action"] in ("reduce", "increase")
        }

        clarithromycin = next(
            (r["id"] for r in self.drugs.values() if r["name"] == "克拉霉素"), None
        )
        clar_abs = {
            r["drug_b"] if r["drug_a"] == clarithromycin else r["drug_a"]
            for r in abs_pairs
            if clarithromycin in (r["drug_a"], r["drug_b"])
        }

        return {
            "西柚汁类数": len({r["grapefruit_group"] for r in gf if r["grapefruit_group"]}),
            "西柚汁种数": len(gf),
            "CKD_G4禁用数": len(g4_forbidden),
            "克拉霉素绝对禁忌数": len(clar_abs),
            "药药绝对禁忌对数": len(abs_pairs),
            "药病绝对禁忌条数": len({r["t_id"] for r in abs_dd}),
            "QT延长药物数": sum(1 for r in self.drugs.values() if r["qt_risk"] == "1"),
            "高钾风险药物数": sum(1 for r in self.drugs.values() if r["high_k_risk"] == "1"),
            "肾调整药物数": len({r["drug_id"] for r in self.renal}),
            "高龄避免药物数": sum(1 for r in self.drugs.values() if r["beers75"] == "1"),
            "疾病数": len(self.diseases),
            "药物数": len(self.drugs),
            "G4减量不禁用数": len(g4_adjusted),
            "替代方案数": len(self.alternatives),
            "TDM药物数": self._tdm_count(),
        }

    def _tdm_count(self) -> int:
        """TDM 药物数只写在指南表 8-4 的表头，CSV 无此字段，故运行时读指南。"""
        path = self.data_dir / GUIDE_FILE
        text = path.read_text(encoding="utf-8-sig")
        m = re.search(r"需\s*TDM\s*的药物（共\s*(\d+)\s*种）", text)
        if m is None:
            raise ValueError(f"指南中未找到 TDM 计数：{path}")
        return int(m.group(1))

    # ------------------------------------------------------------------
    # 推理层占位
    # ------------------------------------------------------------------
    def review(self, patient: dict[str, str]) -> dict:
        """P5.2 实现。此阶段先占位，避免假装功能已就绪。"""
        raise NotImplementedError("P5.2 实现")


# ----------------------------------------------------------------------
# 自检
# ----------------------------------------------------------------------
def _display_width(text: str) -> int:
    """按终端显示宽度计数，保证中英文混排的表格对齐。"""
    return sum(2 if unicodedata.east_asian_width(ch) in ("W", "F") else 1 for ch in text)


def _pad(text: str, width: int) -> str:
    return text + " " * max(0, width - _display_width(text))


def _self_check() -> None:
    g = Graph()
    abs_dd = [
        r
        for r in g.drug_disease
        if r["relation"] == "CONTRAINDICATED_IN" and r["level"] == "absolute"
    ]

    checks: list[tuple[str, int, int]] = [
        ("drugs.csv", len(g.drugs), 31),
        ("diseases.csv", len(g.diseases), 12),
        ("adr.csv", len(g.adrs), 16),
        ("conditions.csv", len(g.conditions), 3),
        ("foods.csv", len(g.foods), 6),
        ("renal_stages.csv", len(g.stages), 4),
        ("patients.csv", len(g.patients), 8),
        ("drug_drug.csv", len(g.interactions), 27),
        ("drug_disease.csv", len(g.drug_disease), 39),
        ("drug_food.csv", len(g.drug_food), 15),
        ("renal_adjust.csv", len(g.renal), 32),
        ("alternatives.csv", len(g.alternatives), 8),
        ("treats.csv", len(g.treats), 30),
        ("药病绝对禁忌条目数", len({r["t_id"] for r in abs_dd}), 9),
    ]

    print(f"数据目录：{g.data_dir}")
    print(f"{_pad('表名', 28)}{'实际':>6}{'期望':>6}  结果")
    print("-" * 50)

    failed = 0
    for name, actual, expected in checks:
        ok = actual == expected
        failed += 0 if ok else 1
        print(f"{_pad(name, 28)}{actual:>6}{expected:>6}  {'OK' if ok else 'FAIL'}")

    # 药对索引必须双向可查，且两个方向指向同一行
    pair_ok = all(
        g.ix_pair[r["drug_a"]][r["drug_b"]] is r
        and g.ix_pair[r["drug_b"]][r["drug_a"]] is r
        for r in g.interactions
    )
    n_adr = sum(len(v) for v in g.ix_adr.values())
    print(
        f"索引：ix_pair 双向 {len(g.interactions)}×2 {'OK' if pair_ok else 'FAIL'}"
        f" ｜ ix_dd {sum(len(v) for v in g.ix_dd.values())}"
        f" ｜ ix_adr {n_adr}"
        f" ｜ ix_renal {sum(len(v) for v in g.ix_renal.values())}"
    )
    if not pair_ok:
        failed += 1

    print("\nglobal_counts()：")
    for key, value in g.global_counts().items():
        print(f"  {_pad(key, 24)}{value:>4}")

    if failed:
        print(f"\n自检失败：{failed} 项不符")
        raise SystemExit(1)
    print("\n自检通过")


if __name__ == "__main__":
    _self_check()
