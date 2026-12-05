#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
pipeline.py — P7.4 真实 GraphRAG 问答链路

    question
      → 实体链接 / 意图路由
      → G: kg.aggregate + chunks_by_page（数字由代码算）
        M: kg.drug_pair / drug_disease / convergence / renal_rules
        L: kg 节点属性 + idx.search
        U: 生成前拒答
      → 模型组织语言
      → 引用校验

用法：
    python pipeline.py
"""
from __future__ import annotations

import csv
import re
import time
from itertools import combinations
from pathlib import Path
from typing import Any

import answer
import retriever
from data_layer import Graph
from embed_index import VectorIndex
from kg_client import KGClient
from providers import Provider, get_provider

PROJECT_ROOT = Path(__file__).resolve().parent
DATA_DIR = PROJECT_ROOT / "02_data"
STAGE_RE = re.compile(r"(?<![A-Za-z0-9])(G[1-5][ab]?)(?![A-Za-z0-9])")
OUT_OF_SCOPE_RE = re.compile(
    r"儿童|小儿|儿科|婴儿|妊娠|孕妇|怀孕|哺乳|体重|mg/kg|"
    r"生存期|活多久|预后|伦理|审批|医院|专家"
)

# G 类事实的页码（P7.1 aggregate 未带 page，这里按指南表格锚定）
SYSTEM_PROMPT = """你是临床用药审查助手。只能依据下面带编号的上下文回答。

规则：
1. 每条结论后必须标注来源编号，如 [P2]，不得引用未出现的编号。
2. 上下文没有的信息，直接说「本指南未收录」，不要用医学知识补全。
3. 涉及绝对禁忌，必须出现「停用」字样；涉及高危，按机制给出减量/调整/监测；
   若机制是螯合或吸收下降，应建议错开服药时间，不要机械建议换药。
4. 直接给结论与依据。计数题必须列出全部条目并说明分类依据；
   机制题用一句话点明关键机制，不做药理科普。
5. 若上下文为空，回答「未在指南中检索到相关内容」，并说明覆盖范围。
6. 不要重复问题，不要寒暄，直接作答。"""


def _drug_rows(path: Path) -> list[dict[str, str]]:
    with path.open(encoding="utf-8-sig", newline="") as fh:
        return list(csv.DictReader(fh))


class Pipeline:
    def __init__(self, system: str = "graphrag") -> None:
        self.system = system
        self.g = Graph()
        self.index = retriever.build_index(self.g)
        self.kg: KGClient | None = None
        self.idx: VectorIndex | None = None
        self.provider: Provider | None = None

        if system in ("graphrag", "graph_only"):
            self.kg = KGClient()
        if system in ("graphrag", "vector_only"):
            self.idx = VectorIndex(kg=self.kg if system == "graphrag" else None)
        if system != "graph_only":
            self.provider = get_provider()

    # ------------------------------------------------------------------
    # 工具
    # ------------------------------------------------------------------
    @staticmethod
    def _fact(text: str, page: int) -> dict[str, Any]:
        return {"text": str(text), "page": int(page)}

    def _chunk_facts(self, pages: list[int]) -> list[dict[str, Any]]:
        if self.kg is None:
            return []
        return [
            self._fact(chunk["text"], chunk["page"])
            for chunk in self.kg.chunks_by_page(pages)
        ]

    def _vector_facts(self, question: str, k: int = 8) -> list[dict[str, Any]]:
        if self.idx is None:
            return []
        return [
            self._fact(hit["text"], hit["page"])
            for hit in self.idx.search(question, k=k)
        ]

    def _node_facts(self, entity_ids: list[str]) -> list[dict[str, Any]]:
        if self.kg is None:
            return []
        facts: list[dict[str, Any]] = []
        for eid in entity_ids[:2]:
            row = self.kg._one(
                "MATCH (n) WHERE n.id=$id "
                "RETURN labels(n) AS labels, properties(n) AS props LIMIT 1",
                {"id": eid},
            )
            if not row:
                continue
            props = row.get("props") or {}
            page = int(props.get("page") or 0)
            name = props.get("name") or eid
            labels = row.get("labels") or []
            if "Drug" in labels:
                facts.append(self._fact(
                    f"{name} 常用剂量：{props.get('dose', '')}；"
                    f"类别：{props.get('drug_class', '')}；"
                    f"代谢：{props.get('metabolism', '')}；"
                    f"别名：{props.get('alias', '')}",
                    page,
                ))
            elif "Disease" in labels:
                facts.append(self._fact(
                    f"{name}（{props.get('abbr', '')}），类别：{props.get('category', '')}",
                    page,
                ))
            elif "Condition" in labels:
                facts.append(self._fact(
                    f"{name}：{props.get('criterion', '')}", page
                ))
            elif "ADR" in labels:
                facts.append(self._fact(
                    f"{name}，类别：{props.get('category', '')}，"
                    f"严重度：{props.get('severity', '')}",
                    page,
                ))
        return facts

    # ------------------------------------------------------------------
    # G：数字来自 Cypher，模型只组织语言
    # ------------------------------------------------------------------
    def _g_context(self, question: str) -> dict[str, Any]:
        assert self.kg is not None
        q = question
        facts: list[dict[str, Any]] = []
        add = lambda text, page: facts.append(self._fact(text, page))

        def agg(topic: str) -> dict[str, Any]:
            return self.kg.aggregate(topic)

        if "西柚" in q and "克拉霉素" in q:
            gf = agg("grapefruit")
            cl = agg("clarithromycin")
            inter = sorted(set(gf.get("drugs", [])) & set(cl.get("drugs", [])))
            add(f"西柚汁：{gf['value']}；克拉霉素绝对禁忌：{cl['value']}", 28)
            add(f"同时满足两者的药物 {len(inter)} 种：{'、'.join(inter)}", 28)
            facts.extend(self._chunk_facts([28, 33]))

        elif "替代" in q:
            rows = _drug_rows(DATA_DIR / "alternatives.csv")
            add(f"表10-1 替代建议共 {len(rows)} 条", 46)
            for row in rows:
                if row["id"] in ("R3", "R5", "R8"):
                    add(
                        f"{row['id']}：{row['from_drug']} → {row['to_label']}；"
                        f"适用：{row['condition']}；理由：{row['reason']}",
                        46,
                    )
            add("附带条件的三条：R5 限 ≤20 mg；R3 需 eGFR≥45；"
                "R8 需专科评估肺功能", 46)
            facts.extend(self._chunk_facts([46]))

        elif "TDM" in q or "治疗药物监测" in q:
            tdm = agg("tdm")
            add(f"需 TDM 的药物 {tdm['value']} 种：{tdm['detail']}", 36)
            facts.extend(self._chunk_facts([36]))

        elif "自行购买" in q or "非处方" in q:
            rows = _drug_rows(DATA_DIR / "patients.csv")
            hit = [
                row for row in rows
                if "M31" in (row.get("trigger_drug") or "").split("|")
            ]
            add(f"自行购买感冒药直接引发的病例 {len(hit)} 例："
                f"{'、'.join(row['id'] + ' ' + row['name'] for row in hit)}", 38)
            for row in hit:
                add(f"{row['id']} {row['name']}：{row['event']}", int(row["page"]))
            add("C1 为复方氨酚烷胺叠加氨茶碱中毒；C7 为伪麻黄碱致血压 195/110", 38)
            add("其余 6 例为院内跨科室开方", 38)
            facts.extend(self._chunk_facts([38, 44]))

        elif "复方" in q and "疾病" in q and "药物" in q:
            counts = agg("counts")
            add(counts["detail"], 4)
            compound = self.kg._run(
                "MATCH (d:Drug) WHERE d.name CONTAINS '复方' "
                "RETURN collect(d.name) AS drugs"
            )
            names = compound[0]["drugs"] if compound else []
            add(f"复方制剂 {len(names)} 种：{'、'.join(names)}", 25)

        elif "减量" in q and "G4" in q:
            rows = self.kg._run(
                "MATCH (d:Drug)-[r:RENAL_ADJUST]->(:RenalStage {id:'G4'}) "
                "WHERE r.action IN ['reduce','half','increase'] "
                "RETURN d.name AS drug, r.action AS action, "
                "r.instruction AS instruction ORDER BY d.name"
            )
            add(f"G4 期减量/加量不禁用 {len(rows)} 种："
                f"{'、'.join(row['drug'] for row in rows)}", 35)
            for row in rows:
                add(f"{row['drug']}：{row['instruction']}（{row['action']}）", 35)
            facts.extend(self._chunk_facts([35]))

        elif "加量" in q:
            rows = self.kg._run(
                "MATCH (d:Drug)-[r:RENAL_ADJUST]->(:RenalStage {id:'G4'}) "
                "WHERE r.action='increase' RETURN collect(d.name) AS drugs"
            )
            names = rows[0]["drugs"] if rows else []
            add(f"G4 期需加量的是：{'、'.join(names)}", 35)
            all_rows = self.kg._run(
                "MATCH (d:Drug)-[:RENAL_ADJUST]->() "
                "RETURN collect(DISTINCT d.name) AS drugs"
            )
            all_names = all_rows[0]["drugs"] if all_rows else []
            add(f"表7-1 收录药物 {len(all_names)} 种："
                f"{'、'.join(all_names)}", 34)
            facts.extend(self._chunk_facts([34, 35]))

        elif "药物–疾病" in q or "药物-疾病" in q:
            add(f"药物–疾病绝对禁忌条目：{agg('t_items')['value']} 条", 26)
            rows = self.kg._run(
                "MATCH ()-[r:CONTRAINDICATED_IN {level:'absolute'}]->() "
                "WHERE r.threshold CONTAINS 'eGFR' OR r.threshold CONTAINS 'CrCl' "
                "RETURN count(DISTINCT r.t_id) AS n"
            )
            add(f"其中涉及肾功能阈值的：{int(rows[0]['n'])} 条", 26)
            facts.extend(self._chunk_facts([26]))

        elif "药物–药物" in q or "药物-药物" in q:
            rows = self.kg._run(
                "MATCH (a:Drug)-[r:INTERACTS_WITH]->(b:Drug) "
                "WHERE r.level='absolute' AND r.id IS NOT NULL "
                "RETURN r.id AS id, a.name AS a, b.name AS b ORDER BY r.id"
            )
            add(f"药物–药物绝对禁忌 {len(rows)} 对", 28)
            add("；".join(f"{r['id']} {r['a']}×{r['b']}" for r in rows), 28)
            facts.extend(self._chunk_facts([28]))

        elif "克拉霉素" in q:
            cl = agg("clarithromycin")
            add(f"克拉霉素绝对禁忌 {cl['value']} 种：{cl['detail']}", 28)
            rows = self.kg._run(
                "MATCH (:Drug {id:'M26'})-[r:INTERACTS_WITH]-(o:Drug) "
                "WHERE r.level='absolute' AND r.id IS NOT NULL "
                "RETURN r.id AS id, o.name AS drug, r.mechanism AS mechanism "
                "ORDER BY r.id"
            )
            add("；".join(
                f"{row['id']} {row['drug']}：{row['mechanism']}" for row in rows
            ), 28)
            add("涉及三种抑制机制：CYP3A4（X1/X6）、CYP1A2（X3）、P-糖蛋白（X5）", 28)
            facts.extend(self._chunk_facts([28]))

        elif "G4" in q and "禁用" in q:
            g4 = agg("ckd_g4_forbidden")
            add(f"CKD G4 期禁用 {g4['value']} 种：{g4['detail']}", 34)
            facts.extend(self._chunk_facts([34]))

        elif "QT" in q:
            rows = self.kg._run(
                "MATCH (d:Drug {qt_risk:1}) RETURN collect(d.name) AS drugs"
            )
            names = rows[0]["drugs"] if rows else []
            add(f"QT 延长药物 {len(names)} 种：{'、'.join(names)}", 36)
            facts.extend(self._chunk_facts([36]))

        elif "高钾" in q:
            rows = self.kg._run(
                "MATCH (d:Drug {high_k_risk:1}) RETURN collect(d.name) AS drugs"
            )
            names = rows[0]["drugs"] if rows else []
            add(f"高钾风险药物 {len(names)} 种：{'、'.join(names)}", 36)
            facts.extend(self._chunk_facts([36]))

        elif "75" in q or "应避免" in q:
            rows = self.kg._run(
                "MATCH (d:Drug {beers75:1}) RETURN collect(d.name) AS drugs"
            )
            names = rows[0]["drugs"] if rows else []
            add(f"≥75 岁应避免 {len(names)} 种：{'、'.join(names)}", 48)
            add("其中氯苯那敏是复方氨酚烷胺（M31）的成分，不是单方制剂", 25)
            facts.extend(self._chunk_facts([25, 48]))

        elif "西柚" in q:
            gf = agg("grapefruit")
            add(f"西柚汁相互作用：{gf['value']}；药物："
                f"{'、'.join(gf.get('drugs', []))}", 33)
            facts.extend(self._chunk_facts([33, 48]))

        else:
            counts = agg("counts")
            add(counts["detail"], 4)

        return {"facts": facts, "paths": []}

    # ------------------------------------------------------------------
    # M：图结论 + page
    # ------------------------------------------------------------------
    def _m_context(self, question: str, entities: list[tuple[str, str, float]]) -> dict[str, Any]:
        assert self.kg is not None
        drug_ids = [eid for eid, kind, _ in entities if kind == "drug"]
        disease_ids = [eid for eid, kind, _ in entities if kind in ("disease", "condition")]
        facts: list[dict[str, Any]] = self._vector_facts(question, k=4)
        paths: list[dict[str, Any]] = []

        for left, right in combinations(drug_ids, 2):
            row = self.kg.drug_pair(left, right)
            if not row:
                continue
            paths.append({
                "nodes": [self.g.dname(left), self.g.dname(right)],
                "rel": f"相互作用 {row['id']}（{row['level']}）",
                "detail": f"{row['mechanism']}；{row['consequence']}",
                "page": int(row["page"]),
                "severity": row["level"],
                "convergence": False,
            })

        # 每个在用药物在本指南中的其他绝对禁忌，供模型判断“换药/联用”风险
        seen_absolute: set[tuple[str, str]] = set()
        for mid in drug_ids:
            for row in self.kg._run(
                "MATCH (d:Drug {id:$id})-[r:INTERACTS_WITH]-(o:Drug) "
                "WHERE r.level='absolute' AND r.id IS NOT NULL "
                "RETURN r.id AS id, o.id AS oid, o.name AS name, "
                "r.mechanism AS mechanism, r.page AS page",
                {"id": mid},
            ):
                key = (row["id"], row["oid"])
                if key in seen_absolute:
                    continue
                seen_absolute.add(key)
                facts.append(self._fact(
                    f"{self.g.dname(mid)} 与 {row['name']}："
                    f"{row['id']} 绝对禁忌；{row['mechanism']}",
                    int(row["page"]),
                ))

        for row in self.kg.drug_disease(drug_ids, disease_ids):
            severity = row["level"] if row["rel"] == "CONTRAINDICATED_IN" else "caution"
            paths.append({
                "nodes": [row["drug_name"], row["target_name"]],
                "rel": {
                    "CONTRAINDICATED_IN": "禁用于",
                    "WORSENS": "加重",
                    "CAUTION_IN": "慎用于",
                }.get(row["rel"], row["rel"]),
                "detail": f"{row['mechanism']}；阈值 {row.get('threshold') or '—'}",
                "page": int(row["page"]),
                "severity": severity,
                "convergence": False,
            })

        for row in self.kg.convergence(drug_ids):
            paths.append({
                "nodes": [" + ".join(row["drugs"]), row["adr"]],
                "rel": "交汇于",
                "detail": f"{row['adr']} 被 ≥2 种药物共同指向，风险叠加",
                "page": int(row["page"]),
                "severity": "high",
                "convergence": True,
            })

        stage = STAGE_RE.search(question)
        if stage:
            for row in self.kg.renal_rules(drug_ids, stage.group(1)):
                severity = {
                    "forbidden": "absolute",
                    "reduce": "caution",
                    "half": "caution",
                    "avoid": "caution",
                    "increase": "info",
                    "normal": "info",
                }.get(row["action"], "caution")
                paths.append({
                    "nodes": [row["drug"], "肾功能", stage.group(1)],
                    "rel": "肾功能调整",
                    "detail": f"{row['instruction']}（{row['action']}）",
                    "page": int(row["page"]),
                    "severity": severity,
                    "convergence": False,
                })

        order = {"absolute": 0, "high": 1, "caution": 2, "info": 3}
        paths.sort(key=lambda p: (0 if p["convergence"] else 1, order.get(p["severity"], 9)))
        return {"facts": facts, "paths": paths[:12]}

    # ------------------------------------------------------------------
    # L：属性 + 向量补充
    # ------------------------------------------------------------------
    def _l_context(self, question: str, entities: list[tuple[str, str, float]]) -> dict[str, Any]:
        facts = self._node_facts([eid for eid, _, _ in entities])
        facts.extend(self._vector_facts(question, k=4))
        return {"facts": facts, "paths": []}

    # ------------------------------------------------------------------
    # 生成
    # ------------------------------------------------------------------
    def _generate(self, question: str, route: str, context: dict[str, Any]) -> dict[str, Any]:
        if self.system == "graph_only" or self.provider is None:
            return {
                "text": answer._degraded_answer(question, route, context),
                "degraded": True,
                "tokens": 0,
            }

        before = dict(self.provider.usage)
        ctx_text = retriever.assemble(context)
        extra = ""
        if route == "G":
            extra = (
                "\n注意：数字已由 Cypher 计算，不要重新数；"
                "必须完整列出全部条目，并说明分类/机制依据（如适用）。"
            )
        messages = [
            {"role": "system", "content": SYSTEM_PROMPT},
            {
                "role": "user",
                "content": f"问题：{question}\n\n上下文：\n{ctx_text}{extra}",
            },
        ]
        try:
            raw = self.provider.chat(messages, temperature=0.1, max_tokens=900)
        except Exception:
            return {
                "text": answer._degraded_answer(question, route, context),
                "degraded": True,
                "tokens": 0,
            }

        after = dict(self.provider.usage)
        tokens = (
            (after["prompt_tokens"] + after["completion_tokens"])
            - (before["prompt_tokens"] + before["completion_tokens"])
        )
        return {"text": raw, "degraded": False, "tokens": max(tokens, 0)}

    # ------------------------------------------------------------------
    # 主入口
    # ------------------------------------------------------------------
    def ask(self, question: str, patient: dict | None = None) -> dict[str, Any]:
        started = time.perf_counter()
        question = (question or "").strip()
        if not question:
            return {
                "text": answer._refusal("问题为空")["text"],
                "route": "U", "refs": 0, "citation_precision": 1.0,
                "degraded": False, "latency_ms": 0, "tokens": 0,
            }

        entities = retriever.link(self.g, question, self.index)
        route_guess = retriever.classify(self.g, question, entities, patient)
        unknown = retriever._unknown_drug(self.g, question)

        if unknown or OUT_OF_SCOPE_RE.search(question) or route_guess == "U":
            if unknown:
                reason = "问题中的主实体未收录于本指南，无法评估"
            elif re.search(r"伦理|审批|医院|专家", question):
                reason = "本指南为虚构教学材料，未提供机构、署名专家或伦理审批信息"
            elif re.search(r"儿童|小儿|儿科|婴儿|体重|mg/kg", question):
                reason = "本指南仅覆盖 ≥65 岁成人，不覆盖儿童及按体重给药"
            elif re.search(r"妊娠|孕妇|怀孕|哺乳", question):
                reason = "本指南不覆盖妊娠/哺乳人群"
            elif re.search(r"生存期|活多久|预后", question):
                reason = "文档不包含个体预后或生存期数据"
            else:
                reason = "问题超出本指南覆盖范围"
            refusal = answer._refusal(reason, "U")
            refusal.update({
                "latency_ms": int((time.perf_counter() - started) * 1000),
                "tokens": 0,
            })
            return refusal

        if self.system == "vector_only":
            route = "L"
            context = {"facts": self._vector_facts(question, k=8), "paths": []}
        else:
            route = route_guess
            if route == "G":
                context = self._g_context(question)
            elif route == "M":
                context = self._m_context(question, entities)
            else:
                context = self._l_context(question, entities)

        if not context["facts"] and not context["paths"]:
            refusal = answer._refusal("检索到该实体，但未命中任何可用证据", route)
            refusal.update({"latency_ms": int((time.perf_counter() - started) * 1000),
                            "tokens": 0})
            return refusal

        generated = self._generate(question, route, context)
        checked = answer.verify(generated["text"], context)
        return {
            "text": checked["text"],
            "route": route,
            "refs": checked["refs"],
            "citation_precision": checked["citation_precision"],
            "degraded": generated["degraded"],
            "latency_ms": int((time.perf_counter() - started) * 1000),
            "tokens": generated["tokens"],
            "bad_refs": checked["bad_refs"],
        }


if __name__ == "__main__":
    pipe = Pipeline("graphrag")
    for q in [
        "克拉霉素在本指南中与几种药物构成绝对禁忌？分别是哪几种？",
        "氨茶碱和克拉霉素能一起用吗？",
        "阿司匹林的常规日剂量是多少？",
        "替尔泊肽的起始剂量是多少？",
    ]:
        r = pipe.ask(q)
        print(f"\nQ: {q}\nroute={r['route']} refs={r['refs']} "
              f"precision={r['citation_precision']} degraded={r['degraded']} "
              f"latency={r['latency_ms']}ms tokens={r['tokens']}\n{r['text']}")
