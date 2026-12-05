#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
reasoning.py — P5.2 推理层

为 data_layer.Graph 挂上 review(patient)，不修改 data_layer.py 的既有接口：
导入本模块后，任何 Graph 实例都能直接调用 g.review(patient)。

review 只回答「发现了什么问题」，不回答「该换成什么」——
替代方案由呈现层查 alternatives（R10）。

用法：
    python reasoning.py     # 对 patients.csv 的 8 例逐一审查并打印
"""
from __future__ import annotations

from dataclasses import dataclass
from itertools import combinations
from typing import Any

from data_layer import Graph, stage_of


@dataclass
class Finding:
    severity: str    # absolute | high | caution | info
    kind: str        # interaction | contraindication | worsens | convergence | renal | age
    title: str
    detail: str
    page: int        # 取自对应 CSV 行的 page 列，恒 > 0
    path: list[str]  # [起点, 关系名, 终点]
    action: str      # 祈使句


_SEVERITY_RANK = {"absolute": 0, "high": 1, "caution": 2, "info": 3}
_BUCKETS = ("absolute", "high", "caution", "info")


# ----------------------------------------------------------------------
# 输入归一化
# ----------------------------------------------------------------------
def _as_list(value: Any) -> list[str]:
    """把 "M1|M2" / ["M1","M2"] / None 统一成 list[str]。"""
    if value is None:
        return []
    if isinstance(value, str):
        return [x.strip() for x in value.split("|") if x.strip()]
    return [str(x) for x in value]


def _float_or_none(value: Any) -> float | None:
    if value is None or value == "":
        return None
    return float(value)


def normalize_patient(patient: dict[str, Any]) -> dict[str, Any]:
    """把 patients.csv 原始行（字符串 + 竖线分隔）或已解析 dict 统一成 review 输入。

    合并 drugs 与 trigger_drug 并按首次出现顺序去重（R4）：
    C6 的 M30 在两处都出现，不去重会把同一药对算两次。
    """
    drugs = _as_list(patient.get("drugs")) + _as_list(patient.get("trigger_drug"))
    return {
        "age": int(patient["age"]),
        "egfr": float(patient["egfr"]),
        "sbp": _float_or_none(patient.get("sbp")),
        "dbp": _float_or_none(patient.get("dbp")),
        "potassium": _float_or_none(patient.get("potassium")),
        "diseases": list(dict.fromkeys(_as_list(patient.get("diseases")))),
        "drugs": list(dict.fromkeys(drugs)),
    }


# ----------------------------------------------------------------------
# R2：阈值判定
# ----------------------------------------------------------------------
def _fmt_num(value: float | None) -> str:
    return "?" if value is None else f"{value:g}"


def _evaluate_threshold(threshold: str, p: dict[str, Any]) -> str:
    """返回 met / not_met / unknown / unknown_bp。

    T4 的阈值是「eGFR<30或血钾>5.0」，必须按 OR 组合，
    不能因为先命中「血钾」分支就跳过 eGFR 分支。
    """
    if "160/100" in threshold:
        sbp, dbp = p["sbp"], p["dbp"]
        if sbp is None and dbp is None:
            return "unknown_bp"
        met = (sbp is not None and sbp >= 160) or (dbp is not None and dbp >= 100)
        return "met" if met else "not_met"

    states: list[bool | None] = []
    if "eGFR" in threshold:
        states.append(p["egfr"] < 30)
    if "CrCl" in threshold:
        states.append(p["egfr"] < 15)
    if "血钾" in threshold:
        k = p["potassium"]
        states.append(None if k is None else k > 5.0)
    if "任何年龄" in threshold:
        # 「任何年龄任何剂量」是“存在即成立”，不是年龄阈值
        states.append(True)
    elif "年龄" in threshold:
        states.append(p["age"] >= 75)
    if not states:
        # 确诊冠心病 / 溃疡活动期 / 有AERD病史 等：患者有该目标即成立
        states.append(True)

    if "或" in threshold:
        if any(s is True for s in states):
            return "met"
        if any(s is None for s in states):
            return "unknown"
        return "not_met"

    if any(s is False for s in states):
        return "not_met"
    if any(s is None for s in states):
        return "unknown"
    return "met"


def _threshold_context(threshold: str, p: dict[str, Any]) -> str:
    """把患者当前值拼进 detail，避免报告只写阈值不写实测值。"""
    if "160/100" in threshold:
        if p["sbp"] is None and p["dbp"] is None:
            return "未提供血压"
        return f"当前血压 {_fmt_num(p['sbp'])}/{_fmt_num(p['dbp'])} mmHg"
    if "血钾" in threshold:
        if p["potassium"] is not None:
            return (
                f"当前血钾 {_fmt_num(p['potassium'])} mmol/L"
                f"，eGFR {_fmt_num(p['egfr'])}"
            )
        return f"未提供血钾，当前 eGFR {_fmt_num(p['egfr'])}"
    if "CrCl" in threshold or "eGFR" in threshold:
        return f"当前 eGFR {_fmt_num(p['egfr'])}"
    if "任何年龄" not in threshold and "年龄" in threshold:
        return f"当前年龄 {p['age']} 岁"
    return ""


# ----------------------------------------------------------------------
# 各类结论
# ----------------------------------------------------------------------
def _pair_findings(g: Graph, drugs: list[str]) -> list[Finding]:
    """R1：无序药对遍历，ix_pair 已双向填充，按实际勾选顺序取即可。"""
    out: list[Finding] = []
    for a, b in combinations(drugs, 2):
        row = g.ix_pair.get(a, {}).get(b)
        if row is None:
            continue
        severity = {"absolute": "absolute", "high": "high"}.get(row["level"], "caution")
        a_name, b_name = g.dname(row["drug_a"]), g.dname(row["drug_b"])
        out.append(
            Finding(
                severity=severity,
                kind="interaction",
                title=f"{a_name} × {b_name}",
                detail=f"{row['mechanism']}；{row['consequence']}",
                page=int(row["page"]),
                path=[a_name, "相互作用", b_name],
                action=(
                    "立即停用其中一种"
                    if severity == "absolute"
                    else "避免联用；确需联用时调整剂量并监测"
                ),
            )
        )
    return out


def _dd_findings(
    g: Graph, drugs: list[str], targets: list[str], p: dict[str, Any]
) -> list[Finding]:
    """R2/R5/R6：药–疾病/状态绝对禁忌按 threshold 真正判定；相对禁忌为 caution。"""
    out: list[Finding] = []
    for drug in drugs:
        for target in targets:
            row = g.ix_dd.get(drug, {}).get(target)
            if row is None:
                continue
            relation, level = row["relation"], row["level"]
            d_name, t_name = g.dname(drug), g.sname(target)
            page = int(row["page"])

            if relation == "CONTRAINDICATED_IN" and level == "absolute":
                state = _evaluate_threshold(row["threshold"], p)
                detail = f"{row['mechanism']}；阈值 {row['threshold']}"
                context = _threshold_context(row["threshold"], p)
                if context:
                    detail += f"；{context}"

                if state == "met":
                    out.append(
                        Finding(
                            "absolute",
                            "contraindication",
                            f"{d_name} 禁用于 {t_name}",
                            detail,
                            page,
                            [d_name, "禁用于", t_name],
                            "立即停用",
                        )
                    )
                elif "160/100" in row["threshold"]:
                    # R2：血压未达标或缺失时降级为 caution，不得报绝对禁忌
                    unknown = state == "unknown_bp"
                    out.append(
                        Finding(
                            "caution",
                            "contraindication",
                            (
                                f"{d_name}：{t_name} 需先确认血压"
                                if unknown
                                else f"{d_name}：{t_name} 未达禁用阈值"
                            ),
                            detail,
                            page,
                            [d_name, "禁用于", t_name],
                            (
                                "先测量血压，达标即停用"
                                if unknown
                                else "监测血压，≥160/100 时立即停用"
                            ),
                        )
                    )
            elif relation in ("CAUTION_IN", "WORSENS") and level != "absolute":
                verb = "加重" if relation == "WORSENS" else "慎用于"
                out.append(
                    Finding(
                        "caution",
                        "worsens",
                        f"{d_name} {verb} {t_name}",
                        row["mechanism"],
                        page,
                        [d_name, verb, t_name],
                        "密切监测相关指标，必要时调整或换药",
                    )
                )
    return out


def _renal_findings(g: Graph, drugs: list[str], p: dict[str, Any]) -> list[Finding]:
    """R6/R7：CKD 清单只从 renal_adjust 取，四个 action 方向分别映射。"""
    out: list[Finding] = []
    stage = stage_of(p["egfr"])
    for drug in drugs:
        row = g.ix_renal.get(drug, {}).get(stage)
        if row is None or row["action"] == "normal":
            continue

        action = row["action"]
        instruction = row["instruction"]
        if action == "forbidden":
            severity, suffix, act = "absolute", "禁用", "立即停用"
        elif action in ("reduce", "half"):
            severity, suffix, act = "caution", f"需{instruction}", instruction
        elif action == "avoid":
            severity, suffix, act = "caution", "避免使用", "避免使用"
        elif action == "caution":
            # 数据里还有 action="caution"（慎用），R7 未列，但不能丢
            severity, suffix, act = "caution", "慎用", "慎用"
        elif action == "increase":
            # 呋塞米在肾功能下降时需加量，方向与“减量”相反
            severity, suffix, act = "info", "需加量", "加量"
        else:
            continue

        d_name = g.dname(drug)
        label = g.stages.get(stage, {}).get("label", "")
        detail = (
            f"{g.drugs.get(drug, {}).get('drug_class', '')}；"
            f"CKD {stage} 期（{label}），当前 eGFR {_fmt_num(p['egfr'])}；{instruction}"
        )
        out.append(
            Finding(
                severity,
                "renal",
                f"{d_name}：CKD {stage} 期{suffix}",
                detail,
                int(row["page"]),
                [d_name, "肾功能", f"{stage} 期"],
                act,
            )
        )
    return out


def _convergence_findings(g: Graph, drugs: list[str]) -> list[Finding]:
    """R8：同一 ADR 被 ≥2 种患者用药指向 → high convergence。"""
    per_adr: dict[str, list[tuple[str, dict[str, str]]]] = {}
    for drug in drugs:
        for adr_id, row in g.ix_adr.get(drug, {}).items():
            per_adr.setdefault(adr_id, []).append((drug, row))

    out: list[Finding] = []
    for adr_id, hits in per_adr.items():
        if len(hits) < 2:
            continue
        # 按 M 编号排序，保证结论与患者勾选顺序无关（R1 自测）
        hits.sort(key=lambda item: int(item[0][1:]))
        names = [g.dname(mid) for mid, _ in hits]
        adr_name = g.sname(adr_id)
        out.append(
            Finding(
                "high",
                "convergence",
                f"{len(hits)} 种药物在「{adr_name}」处交汇",
                f"{' + '.join(names)} 均指向{adr_name}，风险叠加而非独立",
                min(int(row["page"]) for _, row in hits),
                [" + ".join(names), "交汇于", adr_name],
                "复核联用必要性，停用或替换其中至少一种",
            )
        )
    return out


def _beers_findings(
    g: Graph, drugs: list[str], p: dict[str, Any], absolute: list[Finding]
) -> list[Finding]:
    """R3：beers75=1 只是 caution；已有 absolute 的同名药物不再补一条。"""
    if p["age"] < 75:
        return []
    out: list[Finding] = []
    for drug in drugs:
        row = g.drugs.get(drug)
        if row is None or row.get("beers75") != "1":
            continue
        name = g.dname(drug)
        if any(f.path and f.path[0] == name for f in absolute):
            continue
        out.append(
            Finding(
                "caution",
                "age",
                f"{name}：≥75 岁应避免",
                f"{row['drug_class']}；老年用药清单标注为 ≥75 岁应避免使用",
                int(row["page"]),
                [name, "年龄", "≥75 岁"],
                "避免使用；改用更安全的替代方案",
            )
        )
    return out


# ----------------------------------------------------------------------
# Graph.review
# ----------------------------------------------------------------------
def review(self: Graph, patient: dict[str, Any]) -> dict[str, Any]:
    """审查一个患者，返回四档 Finding 与 meta。"""
    p = normalize_patient(patient)
    drugs = p["drugs"]

    # 有效目标 = 患者疾病 + 由年龄/肾功能/血钾隐含的状态（C1/C2/C3）
    targets = list(p["diseases"])
    implied = []
    if p["age"] >= 75:
        implied.append("C1")
    if p["egfr"] < 15:
        implied.append("C2")
    if p["potassium"] is not None and p["potassium"] > 5.0:
        implied.append("C3")
    for cond_id in implied:
        if cond_id not in targets:
            targets.append(cond_id)

    findings: list[Finding] = []
    findings.extend(_pair_findings(self, drugs))
    findings.extend(_dd_findings(self, drugs, targets, p))
    findings.extend(_renal_findings(self, drugs, p))
    findings.extend(_convergence_findings(self, drugs))
    absolute = [f for f in findings if f.severity == "absolute"]
    findings.extend(_beers_findings(self, drugs, p, absolute))

    findings = sorted(
        (f for f in findings if f.page > 0),
        key=lambda f: (f.page, _SEVERITY_RANK[f.severity], f.title),
    )

    result: dict[str, Any] = {key: [] for key in _BUCKETS}
    for finding in findings:
        result[finding.severity].append(finding)
    result["meta"] = {
        "stage": stage_of(p["egfr"]),
        "egfr": p["egfr"],
        "age": p["age"],
        "n_drug": len(drugs),
        "n_disease": len(p["diseases"]),
    }
    return result


# 扩展而非修改：data_layer.py 一行不动。
Graph.review = review  # type: ignore[method-assign]


# ----------------------------------------------------------------------
# 自检：8 例逐条打印（断言在 P5.4）
# ----------------------------------------------------------------------
def _flatten(result: dict[str, Any]) -> list[tuple]:
    rows = []
    for key in _BUCKETS:
        for f in result[key]:
            rows.append(
                (f.severity, f.kind, f.title, f.detail, f.page, tuple(f.path), f.action)
            )
    return rows


if __name__ == "__main__":
    g = Graph()
    print("=" * 100)
    print("P5.2 推理层 · 8 例审查结果")
    print("=" * 100)

    for pid, row in g.patients.items():
        p = normalize_patient(row)
        result = g.review(p)
        meta = result["meta"]
        print(
            f"\n{pid} {row['name']}（{meta['age']} 岁，eGFR {meta['egfr']:g} / {meta['stage']}，"
            f"{meta['n_drug']} 药 / {meta['n_disease']} 病）"
        )
        for key, label in (
            ("absolute", "绝对禁忌"),
            ("high", "高危"),
            ("caution", "慎用"),
            ("info", "提示"),
        ):
            titles = " ｜ ".join(f.title for f in result[key]) or "—"
            print(f"  {label}：{titles}")

    # R1 自测：药物列表反转后，结论集合必须完全相同
    mismatched = []
    for pid, row in g.patients.items():
        p = normalize_patient(row)
        reversed_p = {**p, "drugs": list(reversed(p["drugs"]))}
        if _flatten(g.review(p)) != _flatten(g.review(reversed_p)):
            mismatched.append(pid)

    print("\n" + "-" * 100)
    if mismatched:
        print(f"R1 反序自检失败：{mismatched}")
        raise SystemExit(1)
    print(f"R1 反序自检通过：{len(g.patients)}/{len(g.patients)} 例反转用药顺序后结论完全一致")
