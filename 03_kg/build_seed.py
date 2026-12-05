#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
build_seed.py — 由 CSV 底稿生成 Neo4j 种子脚本 seed.cypher

设计原则：
1. CSV 是唯一真相源；文档、图谱、评测集三者共用同一套编号（M1-D12-A1-X1-H1-T1）。
2. 生成结果可重复：同一份 CSV 永远产出同一份 seed.cypher。
3. 所有关系边都带 page 属性，供 GraphRAG 生成"对应文档第 N 页"的证据引用。

用法：
    python build_seed.py
输出：
    seed.cypher
"""
import csv
import os

BASE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "02_data")
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "seed.cypher")


def read(name):
    path = os.path.join(BASE, name)
    with open(path, "r", encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def q(v):
    """转义为 Cypher 字符串字面量"""
    if v is None:
        return "null"
    v = str(v).replace("\\", "\\\\").replace("'", "\\'")
    return "'" + v + "'"


def num(v):
    try:
        return str(int(v))
    except (TypeError, ValueError):
        return "null"


def props(row, mapping):
    """mapping: {cypher_key: (csv_col, kind)}"""
    parts = []
    for key, (col, kind) in mapping.items():
        val = row.get(col, "")
        if kind == "int":
            parts.append(f"{key}: {num(val)}")
        elif kind == "float":
            parts.append(f"{key}: {val if val else 'null'}")
        else:
            parts.append(f"{key}: {q(val)}")
    return "{" + ", ".join(parts) + "}"


lines = []
A = lines.append

A("// ============================================================")
A("// seed.cypher — 由 build_seed.py 自动生成，请勿手工编辑")
A("// 数据源：02_data/*.csv")
A("// 执行顺序：schema.cypher -> seed.cypher")
A("// ============================================================")
A("")

# ---------- Guideline ----------
A("// ---------- 指南元节点 ----------")
A(
    "MERGE (g:Guideline {id: 'GR-2026-CDS-001'}) "
    "SET g.title = '老年多重用药安全审查指南与病例记录', "
    "g.version = 'v1.0', g.total_pages = 49, g.fictional = true;"
)
A("")

# ---------- Disease ----------
diseases = read("diseases.csv")
A(f"// ---------- Disease（{len(diseases)} 个） ----------")
for r in diseases:
    p = props(
        r,
        {
            "id": ("id", "str"),
            "name": ("name", "str"),
            "abbr": ("abbr", "str"),
            "category": ("category", "str"),
            "page": ("page", "int"),
        },
    )
    A(f"MERGE (n:Disease {{id: {q(r['id'])}}}) SET n += {p};")
A("")

# ---------- Drug ----------
drugs = read("drugs.csv")
A(f"// ---------- Drug（{len(drugs)} 个） ----------")
for r in drugs:
    p = props(
        r,
        {
            "id": ("id", "str"),
            "name": ("name", "str"),
            "alias": ("alias", "str"),
            "drug_class": ("drug_class", "str"),
            "dose": ("dose", "str"),
            "metabolism": ("metabolism", "str"),
            "qt_risk": ("qt_risk", "int"),
            "high_k_risk": ("high_k_risk", "int"),
            "beers75": ("beers75", "int"),
            "page": ("page", "int"),
            "section": ("section", "str"),
        },
    )
    A(f"MERGE (n:Drug {{id: {q(r['id'])}}}) SET n += {p};")
A("")

# ---------- ADR ----------
adrs = read("adr.csv")
A(f"// ---------- ADR（{len(adrs)} 个） ----------")
for r in adrs:
    p = props(
        r,
        {
            "id": ("id", "str"),
            "name": ("name", "str"),
            "category": ("category", "str"),
            "severity": ("severity", "str"),
        },
    )
    A(f"MERGE (n:ADR {{id: {q(r['id'])}}}) SET n += {p};")
A("")

# ---------- Condition ----------
conds = read("conditions.csv")
A(f"// ---------- Condition（{len(conds)} 个） ----------")
for r in conds:
    p = props(
        r,
        {
            "id": ("id", "str"),
            "name": ("name", "str"),
            "criterion": ("criterion", "str"),
            "page": ("page", "int"),
        },
    )
    A(f"MERGE (n:Condition {{id: {q(r['id'])}}}) SET n += {p};")
A("")

# ---------- Food ----------
foods = read("foods.csv")
A(f"// ---------- Food（{len(foods)} 个） ----------")
for r in foods:
    p = props(
        r,
        {
            "id": ("id", "str"),
            "name": ("name", "str"),
            "example": ("example", "str"),
            "page": ("page", "int"),
        },
    )
    A(f"MERGE (n:Food {{id: {q(r['id'])}}}) SET n += {p};")
A("")

# ---------- Patient ----------
pts = read("patients.csv")
A(f"// ---------- Patient（{len(pts)} 个） ----------")
for r in pts:
    p = props(
        r,
        {
            "id": ("id", "str"),
            "name": ("name", "str"),
            "age": ("age", "int"),
            "sex": ("sex", "str"),
            "egfr": ("egfr", "int"),
            "event": ("event", "str"),
            "trigger_dept": ("trigger_dept", "str"),
            "page": ("page", "int"),
        },
    )
    A(f"MERGE (n:Patient {{id: {q(r['id'])}}}) SET n += {p};")
A("")

# ---------- RenalStage ----------
stages = read("renal_stages.csv")
A(f"// ---------- RenalStage（{len(stages)} 个） ----------")
for r in stages:
    p = props(
        r,
        {
            "id": ("id", "str"),
            "label": ("label", "str"),
            "egfr_range": ("egfr_range", "str"),
            "page": ("page", "int"),
        },
    )
    A(f"MERGE (n:RenalStage {{id: {q(r['id'])}}}) SET n += {p};")
A("")

# ---------- TREATS ----------
treats = read("treats.csv")
A(f"// ---------- TREATS（{len(treats)} 条） ----------")
for r in treats:
    A(
        f"MATCH (d:Drug {{id: {q(r['drug_id'])}}}), (s:Disease {{id: {q(r['disease_id'])}}}) "
        f"MERGE (d)-[e:TREATS]->(s) SET e.line = {q(r['line'])}, e.page = {num(r['page'])};"
    )
A("")

# ---------- CONTRAINDICATED_IN / WORSENS ----------
dd = read("drug_disease.csv")
A(f"// ---------- Drug -> Disease/Condition/ADR（{len(dd)} 条） ----------")
for r in dd:
    target = {
        "Disease": "Disease",
        "Condition": "Condition",
        "ADR": "ADR",
    }.get(r["target_label"])
    if target is None:
        raise ValueError(f"未知 target_label: {r['target_label']}（{r}")
    rel = r["relation"]
    if rel == "CONTRAINDICATED_IN":
        eprops = (
            f"{{t_id: {q(r['t_id'])}, level: {q(r['level'])}, threshold: {q(r['threshold'])}, "
            f"mechanism: {q(r['mechanism'])}, evidence: {q(r['evidence'])}, page: {num(r['page'])}}}"
        )
        A(
            f"MATCH (d:Drug {{id: {q(r['drug_id'])}}}), (t:{target} {{id: {q(r['target_id'])}}}) "
            f"MERGE (d)-[e:CONTRAINDICATED_IN]->(t) SET e += {eprops};"
        )
    else:  # CAUTION_IN / WORSENS
        eprops = f"{{mechanism: {q(r['mechanism'])}, page: {num(r['page'])}}}"
        A(
            f"MATCH (d:Drug {{id: {q(r['drug_id'])}}}), (t:{target} {{id: {q(r['target_id'])}}}) "
            f"MERGE (d)-[e:{rel}]->(t) SET e += {eprops};"
        )
A("")

# ---------- INTERACTS_WITH（双向各建一条，便于方向无关查询） ----------
xd = read("drug_drug.csv")
A(f"// ---------- INTERACTS_WITH（{len(xd)} 对 × 2 方向） ----------")
for r in xd:
    eprops = (
        f"{{id: {q(r['id'])}, level: {q(r['level'])}, mechanism: {q(r['mechanism'])}, "
        f"consequence: {q(r['consequence'])}, evidence: {q(r['evidence'])}, "
        f"page: {num(r['page'])}, mechanism_class: {q(r['mechanism_class'])}}}"
    )
    A(
        f"MATCH (a:Drug {{id: {q(r['drug_a'])}}}), (b:Drug {{id: {q(r['drug_b'])}}}) "
        f"MERGE (a)-[e:INTERACTS_WITH]->(b) SET e += {eprops};"
    )
    A(
        f"MATCH (a:Drug {{id: {q(r['drug_a'])}}}), (b:Drug {{id: {q(r['drug_b'])}}}) "
        f"MERGE (b)-[e:INTERACTS_WITH {{reverse_of: {q(r['id'])}}}]->(a) "
        f"SET e.level = {q(r['level'])}, e.mechanism = {q(r['mechanism'])}, "
        f"e.consequence = {q(r['consequence'])}, e.page = {num(r['page'])}, "
        f"e.mechanism_class = {q(r['mechanism_class'])};"
    )
A("")

# ---------- INTERACTS_WITH_FOOD ----------
fd = read("drug_food.csv")
A(f"// ---------- INTERACTS_WITH_FOOD（{len(fd)} 条） ----------")
for r in fd:
    eprops = (
        f"{{level: {q(r['level'])}, mechanism: {q(r['mechanism'])}, "
        f"consequence: {q(r['consequence'])}, grapefruit_group: {q(r['grapefruit_group'])}, "
        f"page: {num(r['page'])}}}"
    )
    A(
        f"MATCH (d:Drug {{id: {q(r['drug_id'])}}}), (f:Food {{id: {q(r['food_id'])}}}) "
        f"MERGE (d)-[e:INTERACTS_WITH_FOOD]->(f) SET e += {eprops};"
    )
A("")

# ---------- RENAL_ADJUST ----------
ra = read("renal_adjust.csv")
A(f"// ---------- RENAL_ADJUST（{len(ra)} 条，表7-1 全量） ----------")
for r in ra:
    eprops = (
        f"{{action: {q(r['action'])}, instruction: {q(r['instruction'])}, "
        f"page: {num(r['page'])}}}"
    )
    A(
        f"MATCH (d:Drug {{id: {q(r['drug_id'])}}}), (s:RenalStage {{id: {q(r['stage'])}}}) "
        f"MERGE (d)-[e:RENAL_ADJUST]->(s) SET e += {eprops};"
    )
A("")

# ---------- ALTERNATIVE_TO ----------
alt = read("alternatives.csv")
A(f"// ---------- ALTERNATIVE_TO（{len(alt)} 条） ----------")
for r in alt:
    if r["to_drug"] in ("", "NA"):
        continue
    eprops = (
        f"{{id: {q(r['id'])}, condition: {q(r['condition'])}, "
        f"reason: {q(r['reason'])}, page: {num(r['page'])}}}"
    )
    A(
        f"MATCH (a:Drug {{id: {q(r['from_drug'])}}}), (b:Drug {{id: {q(r['to_drug'])}}}) "
        f"MERGE (a)-[e:ALTERNATIVE_TO]->(b) SET e += {eprops};"
    )
A("")

# ---------- Patient -> Disease / Drug ----------
A(f"// ---------- Patient 关联（{len(pts)} 例） ----------")
for r in pts:
    for did in filter(None, r["diseases"].split("|")):
        A(
            f"MATCH (p:Patient {{id: {q(r['id'])}}}), (s:Disease {{id: {q(did)}}}) "
            f"MERGE (p)-[:HAS_DISEASE]->(s);"
        )
    for mid in filter(None, r["drugs"].split("|")):
        A(
            f"MATCH (p:Patient {{id: {q(r['id'])}}}), (d:Drug {{id: {q(mid)}}}) "
            f"MERGE (p)-[:TAKES]->(d);"
        )
    for mid in filter(None, r["trigger_drug"].split("|")):
        A(
            f"MATCH (p:Patient {{id: {q(r['id'])}}}), (d:Drug {{id: {q(mid)}}}) "
            f"MERGE (p)-[:TAKES {{source: '外部处方/自购'}}]->(d);"
        )
A("")

# ---------- 校验查询 ----------
A("// ---------- 载入后自检（预期值见注释） ----------")
A("// MATCH (d:Drug) RETURN count(d);                    // 31")
A("// MATCH (s:Disease) RETURN count(s);                 // 12")
A("// MATCH ()-[r:INTERACTS_WITH {level:'absolute'}]->() RETURN count(r)/2;  // 6")
A("// MATCH ()-[r:CONTRAINDICATED_IN {level:'absolute'}]->() RETURN count(DISTINCT r.t_id); // 9")
A("// MATCH (d:Drug)-[:INTERACTS_WITH_FOOD]->(:Food {id:'F1'}) RETURN count(d); // 7")
A("// MATCH (d:Drug)-[:INTERACTS_WITH_FOOD]->(:Food {id:'F1'}) RETURN count(DISTINCT d.grapefruit_group);")
A("//   ↑ grapefruit_group 存在边上而非节点上，正确写法：")
A("// MATCH ()-[r:INTERACTS_WITH_FOOD]->(:Food {id:'F1'}) RETURN count(DISTINCT r.grapefruit_group); // 6")

with open(OUT, "w", encoding="utf-8", newline="\n") as f:
    f.write("\n".join(lines) + "\n")

print(f"OK -> {OUT}")
print(f"  语句数：{sum(1 for l in lines if l.rstrip().endswith(';'))}")
print(f"  节点：Drug {len(drugs)} / Disease {len(diseases)} / ADR {len(adrs)} / Condition {len(conds)} / Food {len(foods)} / Patient {len(pts)} / RenalStage {len(stages)}")
print(f"  关系：TREATS {len(treats)} / DrugDisease {len(dd)} / DrugDrug {len(xd)}×2 / Food {len(fd)} / RenalAdjust {len(ra)} / Alt {len(alt)}")
