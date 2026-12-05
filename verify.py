#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
verify.py — P5.4 交付前验收

不依赖 Streamlit，直接调用 data_layer + reasoning。
A 数据完整性 14 项 + B 病例结论 16 项 + C 聚合值 6 项 = 36 项断言。
任一失败：退出码 1；全部通过：退出码 0。

用法：
    python verify.py
"""
import re
import sys
import unicodedata

from data_layer import Graph
import reasoning  # noqa: F401  导入即给 Graph 挂上 review()

RESULTS: list[tuple[str, str, bool, str]] = []
_SECTION = "A 数据完整性"


def section(name: str) -> None:
    global _SECTION
    _SECTION = name


def check(name: str, condition: bool, expect_desc: str) -> None:
    """记录一项断言，不抛异常；全部跑完再汇总。"""
    RESULTS.append((_SECTION, name, bool(condition), expect_desc))


# ----------------------------------------------------------------------
# 匹配与构造
# ----------------------------------------------------------------------
def _norm(text: str) -> str:
    """去掉空格、统一全半角括号，避免排版差异造成误判。"""
    text = re.sub(r"\s+", "", text)
    return text.replace("（", "(").replace("）", ")")


def _contains(review: dict, level: str, needle: str) -> bool:
    """在 Finding 的 title 与 detail 中查找 needle；含「×」时交换药对再查一次。"""
    needles = [_norm(needle)]
    if "×" in needle:
        left, right = needle.split("×", 1)
        needles.append(_norm(f"{right}×{left}"))

    for finding in review[level]:
        haystack = _norm(f"{finding.title} {finding.detail}")
        if any(candidate in haystack for candidate in needles):
            return True
    return False


def _opt_float(value: str) -> float | None:
    return None if value == "" else float(value)


def _patient(row: dict) -> dict:
    """空串必须转 None，不能把 "" 交给 float()。"""
    drugs = row["drugs"].split("|") + row["trigger_drug"].split("|")
    return {
        "age": int(row["age"]),
        "egfr": float(row["egfr"]),
        "sbp": _opt_float(row["sbp"]),
        "dbp": _opt_float(row["dbp"]),
        "potassium": _opt_float(row["potassium"]),
        "diseases": [x for x in row["diseases"].split("|") if x],
        "drugs": [x for x in drugs if x],
    }


# ----------------------------------------------------------------------
# 输出对齐
# ----------------------------------------------------------------------
def _display_width(text: str) -> int:
    return sum(
        2 if unicodedata.east_asian_width(ch) in ("W", "F") else 1 for ch in text
    )


def _clip(text: str, width: int) -> str:
    if _display_width(text) <= width:
        return text
    out = ""
    used = 0
    for ch in text:
        char_width = 2 if unicodedata.east_asian_width(ch) in ("W", "F") else 1
        if used + char_width > width - 1:
            break
        out += ch
        used += char_width
    return out + "…"


def _pad(text: str, width: int) -> str:
    return text + " " * max(0, width - _display_width(text))


# ----------------------------------------------------------------------
# 主流程
# ----------------------------------------------------------------------
def main() -> int:
    g = Graph()

    # ---------------- A 数据完整性（14 项） ----------------
    section("A 数据完整性")
    check("drugs == 31", len(g.drugs) == 31, "drugs.csv 应有 31 行")
    check("diseases == 12", len(g.diseases) == 12, "diseases.csv 应有 12 行")
    check("adrs == 16", len(g.adrs) == 16, "adr.csv 应有 16 行")
    check("conditions == 3", len(g.conditions) == 3, "conditions.csv 应有 3 行")
    check("foods == 6", len(g.foods) == 6, "foods.csv 应有 6 行")
    check("stages == 4", len(g.stages) == 4, "renal_stages.csv 应有 4 行")
    check("patients == 8", len(g.patients) == 8, "patients.csv 应有 8 行")
    check("interactions == 27", len(g.interactions) == 27, "drug_drug.csv 应有 27 行")
    check(
        "drug_disease == 39",
        len(g.drug_disease) == 39,
        "drug_disease.csv 应有 39 行",
    )
    check("drug_food == 15", len(g.drug_food) == 15, "drug_food.csv 应有 15 行")
    check("renal == 32", len(g.renal) == 32, "renal_adjust.csv 应有 32 行")
    check(
        "alternatives == 8",
        len(g.alternatives) == 8,
        "alternatives.csv 应有 8 行",
    )
    check("treats == 30", len(g.treats) == 30, "treats.csv 应有 30 行")
    absolute_dd = [
        row
        for row in g.drug_disease
        if row["relation"] == "CONTRAINDICATED_IN" and row["level"] == "absolute"
    ]
    check(
        "药病绝对禁忌条目数 == 9",
        len({row["t_id"] for row in absolute_dd}) == 9,
        "CONTRAINDICATED_IN/absolute 的 t_id 去重应为 9",
    )

    # ---------------- B 病例结论（15 正向 + 1 反向） ----------------
    section("B 病例结论")
    reviews = {pid: g.review(_patient(row)) for pid, row in g.patients.items()}

    check(
        "C1 绝对禁忌：氨茶碱 × 克拉霉素",
        _contains(reviews["C1"], "absolute", "氨茶碱 × 克拉霉素"),
        "C1 absolute 应含「氨茶碱 × 克拉霉素」",
    )
    check(
        "C1 绝对禁忌：复方氨酚烷胺禁用于高血压",
        _contains(reviews["C1"], "absolute", "复方氨酚烷胺 禁用于 高血压"),
        "C1 absolute 应含「复方氨酚烷胺 禁用于 高血压」",
    )
    check(
        "C1 高危：心律失常交汇",
        _contains(reviews["C1"], "high", "心律失常"),
        "C1 high 应含「心律失常」",
    )
    check(
        "C2 绝对禁忌：布洛芬禁用于慢性肾脏病",
        _contains(reviews["C2"], "absolute", "布洛芬 禁用于 慢性肾脏病"),
        "C2 absolute 应含「布洛芬 禁用于 慢性肾脏病」",
    )
    check(
        "C2 绝对禁忌：螺内酯",
        _contains(reviews["C2"], "absolute", "螺内酯"),
        "C2 absolute 应含「螺内酯」",
    )
    check(
        "C2 高危：三重打击",
        _contains(reviews["C2"], "high", "三重打击"),
        "C2 high 应含「三重打击」",
    )
    check(
        "C3 高危：氯吡格雷 × 奥美拉唑",
        _contains(reviews["C3"], "high", "氯吡格雷 × 奥美拉唑"),
        "C3 high 应含「氯吡格雷 × 奥美拉唑」",
    )
    check(
        "C3 反向断言：不应出现伪麻黄碱",
        not _contains(reviews["C3"], "absolute", "复方氨酚烷胺"),
        "C3 absolute 不应含「复方氨酚烷胺」",
    )
    check(
        "C4 绝对禁忌：地高辛 × 克拉霉素",
        _contains(reviews["C4"], "absolute", "地高辛 × 克拉霉素"),
        "C4 absolute 应含「地高辛 × 克拉霉素」",
    )
    check(
        "C4 高危：华法林 × 克拉霉素",
        _contains(reviews["C4"], "high", "华法林 × 克拉霉素"),
        "C4 high 应含「华法林 × 克拉霉素」",
    )
    check(
        "C5 绝对禁忌：螺内酯",
        _contains(reviews["C5"], "absolute", "螺内酯"),
        "C5 absolute 应含「螺内酯」",
    )
    check(
        "C5 高危：高钾血症",
        _contains(reviews["C5"], "high", "高钾血症"),
        "C5 high 应含「高钾血症」",
    )
    check(
        "C6 高危：美托洛尔 × 多奈哌齐",
        _contains(reviews["C6"], "high", "美托洛尔 × 多奈哌齐"),
        "C6 high 应含「美托洛尔 × 多奈哌齐」",
    )
    check(
        "C6 慎用：艾司唑仑",
        _contains(reviews["C6"], "caution", "艾司唑仑"),
        "C6 caution 应含「艾司唑仑」",
    )
    check(
        "C7 绝对禁忌：复方氨酚烷胺禁用于高血压",
        _contains(reviews["C7"], "absolute", "复方氨酚烷胺 禁用于 高血压"),
        "C7 absolute 应含「复方氨酚烷胺 禁用于 高血压」",
    )
    check(
        "C8 高危：左氧氟沙星 × 碳酸钙",
        _contains(reviews["C8"], "high", "左氧氟沙星 × 碳酸钙"),
        "C8 high 应含「左氧氟沙星 × 碳酸钙」",
    )

    # ---------------- C 聚合值（4 项 + 2 项内部一致性） ----------------
    section("C 聚合值")
    counts = g.global_counts()
    check(
        "西柚汁类数 == 6",
        counts["西柚汁类数"] == 6,
        "西柚汁 grapefruit_group 去重应为 6",
    )
    check(
        "西柚汁种数 == 7",
        counts["西柚汁种数"] == 7,
        "西柚汁行数应为 7",
    )
    check(
        "CKD_G4禁用数 == 5",
        counts["CKD_G4禁用数"] == 5,
        "renal_adjust 中 G4/forbidden 应有 5 种",
    )
    check(
        "克拉霉素绝对禁忌数 == 4",
        counts["克拉霉素绝对禁忌数"] == 4,
        "克拉霉素涉及的 absolute 药对应为 4 种",
    )

    clarithromycin = next(
        (mid for mid, row in g.drugs.items() if row["name"] == "克拉霉素"),
        None,
    )
    absolute_pairs = [row for row in g.interactions if row["level"] == "absolute"]
    clarithromycin_absolute = {
        row["drug_b"] if row["drug_a"] == clarithromycin else row["drug_a"]
        for row in absolute_pairs
        if clarithromycin in (row["drug_a"], row["drug_b"])
    }
    grapefruit_drugs = {
        row["drug_id"] for row in g.drug_food if row["food_id"] == "F1"
    }
    check(
        "西柚汁 ∩ 克拉霉素绝对禁忌 == 3",
        len(grapefruit_drugs & clarithromycin_absolute) == 3,
        "西柚汁药物与克拉霉素绝对禁忌的交集应为 3 种",
    )

    g4_ids = {
        row["drug_id"]
        for row in g.renal
        if row["stage"] == "G4" and row["action"] == "forbidden"
    }
    g4_names = {g.dname(mid) for mid in g4_ids}
    expected_g4 = {"二甲双胍", "格列本脲", "螺内酯", "布洛芬", "双氯芬酸"}
    check(
        "G4 禁用集合与指南一致",
        g4_names == expected_g4,
        f"应为 {sorted(expected_g4)}，实际 {sorted(g4_names)}",
    )

    # ---------------- 汇总 ----------------
    print("=" * 68)
    print(f"{_pad('板块', 16)}{_pad('检查项', 46)}{'结果':>6}")
    print("-" * 68)

    last_section = None
    for sec, name, ok, expect in RESULTS:
        if sec != last_section:
            if last_section is not None:
                print("-" * 68)
            last_section = sec
        print(f"{_pad(sec, 16)}{_pad(_clip(name, 44), 46)}{'PASS' if ok else 'FAIL':>6}")
        if not ok:
            print(f"{' ' * 16}↳ 期望「{expect}」，实际未命中。")

    passed = sum(1 for _, _, ok, _ in RESULTS if ok)
    failed = len(RESULTS) - passed
    print("-" * 68)
    print(f"通过 {passed} / 失败 {failed}")
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
