#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
answer.py — 生成 + 引用校验 + 拒答门

这是 GraphRAG 的「G」那一半：检索结果（retriever）在这里变成自然语言答案。
没有本文件，项目就只是「知识图谱 + 规则引擎」。

三条硬规则：
1. 拒答在生成之前（省 token，且防幻觉）。
2. 模型只能依据带编号的上下文作答，每条结论必须带 [E*]/[P*]。
3. 答案落盘前必须过引用校验，未证实的表述要标记，不能静默通过。
"""

from __future__ import annotations

import re
from typing import Any

import llm_client
import retriever

SYSTEM_PROMPT = """你是临床用药审查助手。只能依据下面带编号的上下文回答。

规则：
1. 每条结论后必须标注来源编号，如 [P2]，不得引用未出现的编号。
2. 上下文没有的信息，直接说「本指南未收录」，不要用你的医学知识补全。
3. 涉及绝对禁忌，必须出现「停用」字样；涉及高危，说「需减量/替换/监测」。
4. 不解释机制原理，直接给结论与依据。
5. 若上下文为空，回答「未在指南中检索到相关内容」，并说明覆盖范围。
6. 不要重复问题，不要寒暄，直接作答。"""

REFUSAL_TEXT = (
    "**无法回答**\n\n"
    "- 原因：{reason}\n"
    "- 覆盖范围：≥65 岁患者、31 种药物、12 种疾病、27 对相互作用\n"
    "- 建议：查阅药品说明书，或咨询相应专科"
)


def _refusal(reason: str, qtype: str = "U") -> dict[str, Any]:
    return {
        "text": REFUSAL_TEXT.format(reason=reason),
        "route": qtype,
        "refs": 0,
        "citation_precision": 1.0,
        "degraded": False,
        "refused": True,
    }


def _degraded_answer(question: str, route: str, context: dict) -> str:
    """无 API key 时的确定性回答：直接把检索结果排版出来，不假装是 AI。"""
    head = "**（AI 未启用，以下为图谱检索结果，非模型生成）**\n"
    lines: list[str] = [head]

    if route == "G":
        lines.append("### 聚合结果\n")
        for f in context["facts"]:
            lines.append(f"- {f['text']}（第 {f['page']} 页）")
    elif route in ("L", "M"):
        if context["facts"]:
            lines.append("### 事实\n")
            for f in context["facts"]:
                lines.append(f"- {f['text']}（第 {f['page']} 页）")
        if context["paths"]:
            lines.append("\n### 冲突路径\n")
            for p in context["paths"]:
                tag = "⚠ " if p["severity"] == "absolute" else ""
                lines.append(
                    f"- {tag}**{' → '.join(p['nodes'])}**"
                    f"（{p['rel']}）：{p['detail']}（第 {p['page']} 页）"
                )
    return "\n".join(lines)


def _valid_ids(context: dict) -> tuple[set[str], set[str]]:
    return (
        {f"E{i}" for i in range(1, len(context["facts"]) + 1)},
        {f"P{i}" for i in range(1, len(context["paths"]) + 1)},
    )


def verify(answer: str, context: dict) -> dict[str, Any]:
    """引用校验：答案里的编号必须能在上下文里找到。"""
    valid_e, valid_p = _valid_ids(context)
    refs = re.findall(r"\[([EP]\d+)\]", answer or "")
    bad = [r for r in refs if r not in valid_e | valid_p]
    precision = 1.0 if not refs else round((len(refs) - len(bad)) / len(refs), 3)

    text = answer or ""
    if bad:
        for r in set(bad):
            text = text.replace(f"[{r}]", "")
        text += (
            f"\n\n> ⚠ 本回答存在 {len(set(bad))} 处未证实引用，已移除（{', '.join(sorted(set(bad)))}）。"
            "请核对原文。"
        )
    return {"text": text, "bad_refs": sorted(set(bad)),
            "citation_precision": precision, "refs": len(refs)}


def ask(g, question: str, patient: dict | None = None) -> dict[str, Any]:
    question = (question or "").strip()
    if not question:
        return _refusal("问题为空")

    entities = retriever.link(g, question, retriever.build_index(g))
    route = retriever.classify(g, question, entities, patient)

    # ---------------- 拒答门（生成之前） ----------------
    if route == "U":
        return _refusal("问题中的主实体未收录于本指南，无法评估", "U")

    context = retriever.retrieve(g, question, route, entities, patient)
    ctx_text = retriever.assemble(context)

    if not context["facts"] and not context["paths"]:
        return _refusal("检索到该实体，但未命中任何可用证据", route)

    # ---------------- 生成 ----------------
    if not llm_client.enabled():
        return {
            "text": _degraded_answer(question, route, context),
            "route": route,
            "refs": 0,
            "citation_precision": 1.0,
            "degraded": True,
            "refused": False,
        }

    messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": f"问题：{question}\n\n上下文：\n{ctx_text}"},
    ]
    raw = llm_client.chat(messages, temperature=0.1, max_tokens=1200)

    if raw is None:
        out = _degraded_answer(question, route, context)
        return {"text": out, "route": route, "refs": 0, "citation_precision": 1.0,
                "degraded": True, "refused": False,
                "note": "模型调用失败，已降级为图谱检索结果"}

    checked = verify(raw, context)
    return {
        "text": checked["text"],
        "route": route,
        "refs": checked["refs"],
        "citation_precision": checked["citation_precision"],
        "degraded": False,
        "refused": False,
        "bad_refs": checked["bad_refs"],
    }


if __name__ == "__main__":
    from data_layer import Graph
    import reasoning  # noqa: F401

    g = Graph()
    print("LLM enabled:", llm_client.enabled())
    for q in [
        "与西柚汁有相互作用的药共有几类几种？",
        "氨茶碱和克拉霉素能一起用吗？",
        "阿司匹林的常规日剂量是多少？",
        "替尔泊肽的起始剂量是多少？",
    ]:
        r = ask(g, q)
        print(f"\nQ: {q}\nroute={r['route']} degraded={r['degraded']} "
              f"refs={r['refs']} precision={r['citation_precision']}")
        print(r["text"][:220])
    print("\nusage:", llm_client.usage())
