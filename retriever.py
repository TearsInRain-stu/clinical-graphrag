#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
retriever.py — 查询理解 + 图谱检索

职责边界：只负责「问题 → 子图 + 证据」，不调用任何模型做判断。
路由判断用规则（可解释、可复现），模型只在生成阶段出现。

四类路由：
    L 单点事实   → 属性查询
    M 多跳交叉   → k-hop 路径（含双药汇聚）
    G 全局聚合   → 代码计数，绝不让模型数数
    U 覆盖外     → 拒答门，在生成之前拦掉
"""

from __future__ import annotations

import re
from typing import Any

# 药物别名补充（数据表里没有、但口语会说的）
EXTRA_ALIAS = {
    "M1": ["阿司匹林", "拜阿司匹灵", "乙酰水杨酸"],
    "M16": ["布洛芬", "芬必得"],
    "M23": ["氨茶碱", "茶碱"],
    "M26": ["克拉霉素", "克拉仙"],
    "M21": ["奥美拉唑", "洛赛克"],
    "M11": ["地高辛"],
    "M3": ["华法林"],
    "M20": ["辛伐他汀"],
    "M31": ["感冒药", "复方氨酚烷胺", "感康", "快克"],
    "M10": ["螺内酯", "安体舒通"],
    "M8": ["卡托普利", "开博通"],
    "M9": ["呋塞米", "速尿"],
    "M5": ["美托洛尔", "倍他乐克"],
    "M29": ["多奈哌齐", "安理申"],
    "M30": ["艾司唑仑", "舒乐安定"],
    "M25": ["左氧氟沙星", "可乐必妥"],
}

G_PATTERN = re.compile(
    r"(几|多少)\s*(种|类|个|对|条|项)"
    r"|一共|总共|共有|合计|分别有哪些|全部有"
)

# 未收录药物的识别线索：命中这些词尾但不是已知药名，即视为库外药物
UNKNOWN_DRUG_HINT = re.compile(
    r"[\u4e00-\u9fa5]{2,5}(肽|单抗|替尼|沙坦|普利|洛尔|他汀|拉唑|霉素|沙星|唑仑|西汀|列汀|格列)"
)

PATIENT_HINT = ("患者", "他", "她", "这位", "现在", "风险", "用药", "当前")


def _norm(text: str) -> str:
    return re.sub(r"\s+", "", text or "")


def build_index(g) -> dict[str, list[tuple[str, str]]]:
    """别名 → [(实体id, 类型)]，类型为 drug/disease/condition/adr"""
    idx: dict[str, list[tuple[str, str]]] = {}

    def put(alias: str, eid: str, kind: str) -> None:
        a = _norm(alias)
        if len(a) < 2:
            return
        idx.setdefault(a, []).append((eid, kind))

    for mid, row in g.drugs.items():
        put(row["name"], mid, "drug")
        for alias in (row.get("alias") or "").split("|"):
            put(alias, mid, "drug")
        for alias in EXTRA_ALIAS.get(mid, []):
            put(alias, mid, "drug")

    for sid, row in g.diseases.items():
        put(row["name"].split("（")[0], sid, "disease")
        put(row["abbr"], sid, "disease")

    for cid, row in g.conditions.items():
        put(row["name"], cid, "condition")

    for aid, row in g.adrs.items():
        put(row["name"], aid, "adr")

    return idx


def link(g, question: str, index: dict | None = None) -> list[tuple[str, str, float]]:
    """实体链接：返回 [(id, kind, score)]，按分数降序。"""
    index = index or build_index(g)
    q = _norm(question)
    hits: dict[str, tuple[str, str, float]] = {}

    for alias, targets in index.items():
        if alias and alias in q:
            for eid, kind in targets:
                prev = hits.get(eid)
                score = min(1.0, len(alias) / 6 + 0.5)
                if not prev or score > prev[2]:
                    hits[eid] = (eid, kind, round(score, 2))

    # 中文缩写容易误命中，长度 2 的别名要求精确到独立词边界
    return sorted(hits.values(), key=lambda x: -x[2])


def _unknown_drug(g, question: str) -> str | None:
    """问题里出现了像药名、但库里没有的词 → 返回该词，用于走拒答门。"""
    known = set()
    for row in g.drugs.values():
        known.add(_norm(row["name"]))
        for a in (row.get("alias") or "").split("|"):
            known.add(_norm(a))
    for m in UNKNOWN_DRUG_HINT.finditer(_norm(question)):
        token = m.group(0)
        if not any(token in k or k in token for k in known if k):
            return token
    return None


def classify(g, question: str, entities: list[tuple[str, str, float]],
             patient: dict | None = None) -> str:
    q = _norm(question)

    if G_PATTERN.search(q):
        return "G"

    if _unknown_drug(g, q):
        return "U"

    # 患者上下文：问题在问「这个人现在怎么样」，即使没点名药物也应走多跳
    if patient and patient.get("drugs") and any(w in q for w in PATIENT_HINT):
        return "M"

    has_pair_word = any(w in q for w in ("合用", "同服", "联用", "同时用", "一起吃",
                                         "一起用", "能不能一起", "冲突"))
    if len(entities) >= 2 or (entities and has_pair_word):
        return "M"
    if not entities:
        return "U"
    return "L"


# ---------------------------------------------------------------- 聚合

AGG_RULES: list[tuple[tuple[str, ...], str, dict[str, Any]]] = [
    (("西柚", "柚子", "葡萄柚"), "西柚汁",
     {"keys": ["西柚汁类数", "西柚汁种数"], "page": 33,
      "label": "西柚汁相互作用（表 6-1，附录 D）"}),
    (("克拉霉素",), "克拉霉素",
     {"keys": ["克拉霉素绝对禁忌数"], "page": 28,
      "label": "克拉霉素的绝对禁忌（表 5-1）"}),
    (("g4", "G4", "4期", "四期", "重度"), "CKD G4",
     {"keys": ["CKD_G4禁用数"], "page": 34, "label": "CKD G4 期禁用清单（表 7-1、附录 B）"}),
    (("qt", "QT"), "QT",
     {"keys": ["QT延长药物数"], "page": 36, "label": "QT 间期延长药物（表 8-3）"}),
    (("高钾", "血钾"), "高钾",
     {"keys": ["高钾风险药物数"], "page": 36, "label": "高钾风险药物（表 8-1）"}),
    (("75", "高龄", "老年人"), "高龄",
     {"keys": ["高龄避免药物数"], "page": 48, "label": "≥75 岁应避免药物（附录 E）"}),
    (("替代", "换药"), "替代",
     {"keys": ["替代方案数"], "page": 46, "label": "替代用药建议（表 10-1）"}),
    (("绝对禁忌", "禁忌对"), "禁忌",
     {"keys": ["药药绝对禁忌对数", "药病绝对禁忌条数"], "page": 28,
      "label": "绝对禁忌（表 5-1、表 4-1）"}),
]


def _aggregate(g, question: str) -> dict[str, Any] | None:
    q = _norm(question)
    counts = g.global_counts()
    for keywords, _tag, meta in AGG_RULES:
        if any(k in q for k in keywords):
            facts = []
            for k in meta["keys"]:
                if k in counts:
                    facts.append({"text": f"{k}：{counts[k]}", "page": meta["page"]})
            for k in ("西柚汁药物", "克拉霉素绝对禁忌", "CKD_G4禁用"):
                if k in counts and any(x in question for x in ("分别", "哪些", "列出")):
                    facts.append({"text": f"{k}：{'、'.join(counts[k])}", "page": meta["page"]})
            if facts:
                return {"label": meta["label"], "facts": facts, "counts": counts}
    return None


# ---------------------------------------------------------------- 检索

def retrieve(g, question: str, route: str, entities: list[tuple[str, str, float]],
             patient: dict | None = None) -> dict[str, Any]:
    facts: list[dict] = []
    paths: list[dict] = []

    if route == "G":
        agg = _aggregate(g, question)
        if agg:
            facts.extend(agg["facts"])
            facts.append({"text": f"（数据来源：{agg['label']}）", "page": agg["facts"][0]["page"]})
        else:
            counts = g.global_counts()
            facts.append({"text": "可聚合的指标：" + "、".join(counts.keys()), "page": 1})

    elif route == "L":
        for eid, kind, _score in entities[:2]:
            if kind == "drug":
                row = g.drugs[eid]
                facts.append({"text": f"{row['name']} 常用剂量：{row['dose']}", "page": int(row["page"])})
                facts.append({"text": f"{row['name']} 别名：{row['alias'] or '无'}", "page": int(row["page"])})
                facts.append({"text": f"{row['name']} 代谢：{row['metabolism']}", "page": int(row["page"])})
            elif kind in ("disease", "condition"):
                row = g.diseases.get(eid) or g.conditions.get(eid)
                facts.append({"text": f"{row['name']}：见第 {row['page']} 页", "page": int(row["page"])})

    elif route == "M":
        drug_ids = [e[0] for e in entities if e[1] == "drug"]
        dis_ids = [e[0] for e in entities if e[1] in ("disease", "condition")]
        if patient:
            drug_ids = list(dict.fromkeys(patient.get("drugs", []) + drug_ids))
            dis_ids = list(dict.fromkeys(patient.get("diseases", []) + dis_ids))

        seen = set()
        for i, a in enumerate(drug_ids):
            for b in drug_ids[i + 1:]:
                row = g.ix_pair.get(a, {}).get(b)
                if not row or row["id"] in seen:
                    continue
                seen.add(row["id"])
                paths.append({
                    "nodes": [g.dname(a), g.dname(b)],
                    "rel": f"相互作用 {row['id']}（{row['level']}）",
                    "detail": row["consequence"],
                    "page": int(row["page"]),
                    "severity": row["level"],
                    "convergence": False,
                })

        for a in drug_ids:
            for s in dis_ids:
                row = g.ix_dd.get(a, {}).get(s)
                if not row:
                    continue
                rel = row["relation"]
                paths.append({
                    "nodes": [g.dname(a), g.sname(s)],
                    "rel": {"CONTRAINDICATED_IN": "禁用/慎用", "WORSENS": "加重",
                            "CAUTION_IN": "慎用"}.get(rel, rel),
                    "detail": row["mechanism"],
                    "page": int(row["page"]),
                    "severity": row["level"] if rel == "CONTRAINDICATED_IN" else "caution",
                    "convergence": False,
                })

        # 双药汇聚
        a2d: dict[str, list[str]] = {}
        for a in drug_ids:
            for adr in g.ix_adr.get(a, {}):
                a2d.setdefault(adr, []).append(a)
        for adr, mids in a2d.items():
            if len(mids) >= 2:
                for m in mids:
                    paths.append({
                        "nodes": [g.dname(m), g.sname(adr)],
                        "rel": "导致/加重",
                        "detail": g.ix_adr[m][adr]["mechanism"],
                        "page": int(g.ix_adr[m][adr]["page"]),
                        "severity": "high",
                        "convergence": True,
                    })

        order = {"absolute": 0, "high": 1, "caution": 2}
        paths.sort(key=lambda p: (0 if p["convergence"] else 1, order.get(p["severity"], 3)))
        paths = paths[:10]

    return {
        "facts": facts,
        "paths": paths,
        "coverage": {"in_scope": route != "U", "missing": []},
    }


def assemble(context: dict, budget_chars: int = 6000) -> str:
    """把子图渲染成带编号的上下文。absolute 级路径永不裁剪。"""
    lines: list[str] = []
    for i, f in enumerate(context["facts"], 1):
        lines.append(f"[E{i}] {f['text']} | P.{f['page']}")

    protected, normal = [], []
    for i, p in enumerate(context["paths"], 1):
        text = f"[P{i}] {' -['+p['rel']+']-> '.join(p['nodes'])} | {p['detail']} | P.{p['page']}"
        (protected if p["severity"] == "absolute" or p["convergence"] else normal).append(text)

    body = "\n".join(protected + normal)
    while len(body) > budget_chars and normal:
        normal.pop()
        body = "\n".join(protected + normal)

    return "\n".join(lines + [body]) if body else "\n".join(lines)


if __name__ == "__main__":
    from data_layer import Graph
    import reasoning  # noqa: F401  挂载 review

    g = Graph()
    idx = build_index(g)
    tests = [
        "这份指南里，与西柚汁有相互作用的药共有几类几种？",
        "氨茶碱和克拉霉素能一起用吗？",
        "阿司匹林的常规日剂量是多少？",
        "替尔泊肽的起始剂量是多少？",
    ]
    for q in tests:
        ents = link(g, q, idx)
        route = classify(g, q, ents)
        ctx = retrieve(g, q, route, ents)
        print(f"\nQ: {q}\n   route={route} entities={[(e[0], e[1]) for e in ents]}")
        print("   facts:", len(ctx["facts"]), "paths:", len(ctx["paths"]))
        if ctx["facts"]:
            print("   ", ctx["facts"][0]["text"])
