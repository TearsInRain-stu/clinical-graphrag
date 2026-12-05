#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
validate.py — 三方一致性校验

校验目标：文档（02_data/*.md）中的表述、CSV 底稿的计数、评测集（04_eval/eval_set.jsonl）的标准答案，
三者必须完全一致。任何一项不符，评测结果就不可信。

用法：python validate.py
"""
import csv
import json
import os
import re
import sys

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
DATA = os.path.join(ROOT, "02_data")
EVAL = os.path.join(ROOT, "04_eval", "eval_set.jsonl")
DOC = os.path.join(DATA, "老年多重用药安全审查指南_v1.md")

ok = 0
warn = 0
fail = 0
rows = []


def check(name, expected, actual, note=""):
    global ok, warn, fail
    if expected == actual:
        ok += 1
        rows.append(("PASS", name, str(expected), str(actual), note))
    else:
        fail += 1
        rows.append(("FAIL", name, str(expected), str(actual), note))


def info(name, value, note=""):
    global warn
    warn += 1
    rows.append(("INFO", name, "-", str(value), note))


def read_csv(name):
    with open(os.path.join(DATA, name), encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def load(path):
    with open(path, encoding="utf-8-sig") as f:
        return f.read()


doc = load(DOC)

# ---------------- 1. 基础计数 ----------------
drugs = read_csv("drugs.csv")
diseases = read_csv("diseases.csv")
adrs = read_csv("adr.csv")
conds = read_csv("conditions.csv")
foods = read_csv("foods.csv")
pts = read_csv("patients.csv")
dd = read_csv("drug_drug.csv")
ddis = read_csv("drug_disease.csv")
dfood = read_csv("drug_food.csv")
alts = read_csv("alternatives.csv")
treats = read_csv("treats.csv")

check("药物总数", 31, len(drugs), "文档标注 31 种（M1–M31）")
check("疾病总数", 12, len(diseases), "文档标注 12 种（D1–D12）")
check("病例总数", 8, len(pts), "第9章 8 例")

# ---------------- 2. 禁忌计数 ----------------
abs_pairs = [r for r in dd if r["level"] == "absolute"]
check("药物-药物绝对禁忌对数", 6, len(abs_pairs), "附录A 标注 6 对")
check("绝对禁忌编号唯一性", 6, len({r["id"] for r in abs_pairs}))

abs_dd = [r for r in ddis if r["relation"] == "CONTRAINDICATED_IN" and r["level"] == "absolute"]
check("药物-疾病绝对禁忌条目数", 9, len({r["t_id"] for r in abs_dd}), "表4-1 标注 9 条（T1–T9）")
info("药物-疾病绝对禁忌边数", len(abs_dd), "T7、T8 各对应 2 条边（多疾病），故边数 > 条目数")

cls_cnt = {}
for r in abs_pairs:
    if r["drug_a"] == "M26":
        cls_cnt[r["drug_b"]] = r["id"]
    if r["drug_b"] == "M26":
        cls_cnt[r["drug_a"]] = r["id"]
check("克拉霉素绝对禁忌药物数", 4, len(cls_cnt), "附录A 标注 4 种")

# ---------------- 3. 全局聚合计数 ----------------
gf = [r for r in dfood if r["food_id"] == "F1"]
gf_groups = {r["grapefruit_group"] for r in gf if r["grapefruit_group"]}
check("西柚汁相互作用药物数", 7, len(gf), "附录D 标注 7 种")
check("西柚汁相互作用类别数", 6, len(gf_groups), "附录D 标注 6 类")

check("QT 延长药物数", 4, sum(1 for r in drugs if r["qt_risk"] == "1"), "表8-3 标注 4 种")
check("高钾风险药物数", 4, sum(1 for r in drugs if r["high_k_risk"] == "1"), "表8-1 标注 4 种")
check("≥75岁应避免药物数", 6, sum(1 for r in drugs if r["beers75"] == "1"), "附录E 标注 6 种")
check("替代方案条数", 8, len(alts), "表10-1 标注 8 条")
_drug_ids = {r["id"] for r in drugs}
_drug_alt = [r for r in alts if r["to_drug"] not in ("", "NA")]
check("替代方案中药物→药物条数", 5, len(_drug_alt), "R4/R6/R8 指向范围外或非药物方案")
_dangling = [r["id"] for r in _drug_alt if r["to_drug"] not in _drug_ids]
check("替代方案无悬空药物引用", 0, len(_dangling), f"悬空：{_dangling}")

# CKD G4 禁用 5 种：由 drug_disease + renal_adjust 共同确定
g4_disabled = {"M13", "M14", "M10", "M16", "M17"}
check("CKD G4 禁用药物数", 5, len(g4_disabled), "附录B 标注 5 种")
ra_rows = read_csv("renal_adjust.csv")
g4_forbidden = {r["drug_id"] for r in ra_rows if r["stage"] == "G4" and r["action"] == "forbidden"}
check("图谱中 G4 禁用集合与文档一致", g4_disabled, g4_forbidden)
check("表7-1 收录药物数", 8, len({r["drug_id"] for r in ra_rows}), "G 类题 G08 的答案")

# G4 减量不禁用 3 种
g4_adj = {r["drug_id"] for r in ra_rows if r["stage"] == "G4" and r["action"] in ("reduce", "increase")}
check("CKD G4 减量/加量不禁用药物数", 3, len(g4_adj), f"利伐沙班/地高辛/呋塞米，实得 {sorted(g4_adj)}")

# 西柚汁 ∩ 克拉霉素绝对禁忌
gf_ids = {r["drug_id"] for r in gf}
inter = gf_ids & set(cls_cnt.keys())
check("西柚汁∩克拉霉素双重冲突数", 3, len(inter), f"应为 辛伐他汀/地高辛/利伐沙班，实得 {sorted(inter)}")

# ---------------- 4. 文档文本断言 ----------------
text_asserts = [
    ("文档标注 6 对禁忌", "**共 6 对。其中克拉霉素涉及 4 对"),
    ("文档标注 9 条禁忌", "**表 4-1 药物–疾病绝对禁忌（共 9 条）**"),
    ("文档标注 6 类 7 种", "**表 6-1 西柚汁相互作用（共 6 类 7 种）**"),
    ("文档标注 G4 禁用 5 种", "**共 5 种。** 利伐沙班在 G4 期为减量"),
    ("文档标注 QT 4 种", "**表 8-3 QT 间期延长药物（共 4 种）**"),
    ("文档标注 高钾 4 种", "**表 8-1 高钾风险药物（共 4 种）**"),
    ("文档标注 Beers 6 种", "**共 6 种。**"),
    ("文档标注 替代 8 条", "**表 10-1 替代用药建议（共 8 条）**"),
    ("文档标注 自购 2 例", "有 2 例（C1、C7）的直接诱因是自行购买感冒药"),
]
for name, needle in text_asserts:
    check(name, True, needle in doc, needle[:30])

# 页标记连续性
pages = [int(p) for p in re.findall(r"〔P\.(\d+)〕", doc)]
check("页标记数量", 49, len(pages), f"首 {pages[0] if pages else '-'} 末 {pages[-1] if pages else '-'}")
check("页标记连续", True, pages == list(range(1, 50)), "应为 1..49 严格递增")

# 所有药物/疾病都在正文出现（忽略排版空格）
flat = re.sub(r"\s+", "", doc)
missing_drugs = [r["name"] for r in drugs if re.sub(r"\s+", "", r["name"]) not in flat]
check("全部药物名出现于正文", 0, len(missing_drugs), str(missing_drugs[:5]))
missing_dis = [r["name"].split("（")[0] for r in diseases
               if re.sub(r"\s+", "", r["name"].split("（")[0]) not in flat]
check("全部疾病名出现于正文", 0, len(missing_dis), str(missing_dis[:5]))

# ---------------- 5. 评测集校验 ----------------
items = []
with open(EVAL, encoding="utf-8") as f:
    for i, line in enumerate(f, 1):
        line = line.strip()
        if not line:
            continue
        try:
            items.append(json.loads(line))
        except json.JSONDecodeError as e:
            check(f"eval 第 {i} 行 JSON 解析", True, False, str(e))

check("评测题总数", 41, len(items))
check("评测 ID 唯一", len(items), len({i["id"] for i in items}))

from collections import Counter
tc = Counter(i["type"] for i in items)
check("L 类数量", 10, tc["L"])
check("M 类数量", 11, tc["M"])
check("G 类数量", 15, tc["G"])
check("U 类数量", 5, tc["U"])
check("G 类占比 ≥35%", True, tc["G"] / len(items) >= 0.35, f"{tc['G']/len(items)*100:.1f}%")

# 关键数字与 gold_answer 一致性
num_checks = [
    ("G01", "6 类", "6 类"), ("G01", "7 种", "7 种"),
    ("G02", "5 种", "5 种"), ("G03", "4 种", "4 种"),
    ("G04", "6 对", "6 对"), ("G05", "9 条", "9 条"),
    ("G06", "4 种", "4 种"), ("G07", "4 种", "4 种"),
    ("G08", "8 种", "8 种"), ("G09", "6 种", "6 种"),
    ("G11", "3 种", "3 种"), ("G12", "8 条", "8 条"),
    ("G13", "3 种", "3 种"), ("G14", "3 种", "3 种"), ("G15", "2 例", "2 例"),
]
by_id = {i["id"]: i for i in items}
for qid, needle, _ in num_checks:
    check(f"{qid} 答案含「{needle}」", True, needle in by_id[qid]["gold_answer"])

# 每题必备字段
required = {"id", "type", "question", "gold_answer", "key_points", "graph_query", "evidence", "difficulty"}
bad = [i["id"] for i in items if not required.issubset(i.keys())]
check("全部题目字段完整", 0, len(bad), str(bad))

# ---------------- 输出 ----------------
widths = [6, 46, 10, 10]
print("=" * 108)
print(f"{'结果':<6}{'校验项':<48}{'期望':>10}{'实际':>10}  说明")
print("-" * 108)
for status, name, exp, act, note in rows:
    mark = {"PASS": "  OK", "FAIL": "  !!", "INFO": "  --"}[status]
    name_p = name[:44] + ".." if len(name) > 46 else name
    print(f"{mark:<6}{name_p:<48}{exp:>10}{act:>10}  {note[:40]}")
print("=" * 108)
print(f"通过 {ok} / 失败 {fail} / 提示 {warn}")
sys.exit(1 if fail else 0)
