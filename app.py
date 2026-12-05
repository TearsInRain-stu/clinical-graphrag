#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
app.py — 老年多重用药安全审查 · 三栏工作台（P5.3）

左：患者数字孪生　中：冲突拓扑　右：结构化审查报告
数据与判定全部来自 data_layer.py / reasoning.py，本文件只负责呈现。
"""
from __future__ import annotations

import csv
import html
import math
import re
import time
from dataclasses import dataclass
from typing import Any

import streamlit as st
import streamlit.components.v1 as components

from data_layer import DATA_DIR, Graph
from reasoning import Finding  # 导入即给 Graph 挂上 review()

import answer as qa
import llm_client

try:  # 拓扑图可选依赖
    from pyvis.network import Network
except Exception:  # pragma: no cover - 未安装时走纯 SVG
    Network = None


SEVERITY_LABEL = {
    "absolute": "绝对禁忌",
    "high": "高危",
    "caution": "慎用",
    "info": "提示",
}
_SEV_RANK = {"absolute": 0, "high": 1, "caution": 2, "info": 3}

NODE_COLOR = {"drug": "#1F3A5F", "disease": "#5B7C99", "adr": "#8C2F39"}
NODE_SHAPE = {"drug": "circle", "disease": "box", "adr": "diamond"}
EDGE_COLOR = {
    "absolute": "#D64545",
    "high": "#E08B3C",
    "caution": "#9AA5B1",
    "info": "#9AA5B1",
}
EDGE_WIDTH = {"absolute": 3, "high": 2, "caution": 1.5, "info": 1}

REQUIRED_COLUMNS = {
    "drugs.csv": [
        "id", "name", "alias", "drug_class", "dose", "metabolism",
        "qt_risk", "high_k_risk", "beers75", "page", "section",
    ],
    "diseases.csv": ["id", "name", "abbr", "category", "page"],
    "adr.csv": ["id", "name", "category", "severity"],
    "conditions.csv": ["id", "name", "criterion", "page"],
    "foods.csv": ["id", "name", "example", "page"],
    "drug_drug.csv": [
        "id", "drug_a", "drug_b", "level", "mechanism", "consequence",
        "evidence", "page", "mechanism_class",
    ],
    "drug_disease.csv": [
        "drug_id", "target_id", "target_label", "t_id", "relation",
        "level", "threshold", "mechanism", "evidence", "page",
    ],
    "drug_food.csv": [
        "drug_id", "food_id", "grapefruit_group", "level",
        "mechanism", "consequence", "page",
    ],
    "renal_stages.csv": ["id", "label", "egfr_range", "page"],
    "renal_adjust.csv": ["drug_id", "stage", "action", "instruction", "page"],
    "alternatives.csv": [
        "id", "from_drug", "to_drug", "to_label", "condition", "reason", "page",
    ],
    "treats.csv": ["drug_id", "disease_id", "line", "page"],
    "patients.csv": [
        "id", "name", "age", "sex", "egfr", "sbp", "dbp", "potassium",
        "diseases", "drugs", "trigger_drug", "trigger_dept", "event", "page",
    ],
}

_UNIT_RE = re.compile(
    r"(?<=[0-9])(mg|kg|g|mL|ml|μg|ug|ng|mmol|μmol|ms)(?![A-Za-z])"
)


# ----------------------------------------------------------------------
# 通用小工具
# ----------------------------------------------------------------------
def _space_units(text: str) -> str:
    """数字与单位之间补空格：15mg → 15 mg。"""
    return _UNIT_RE.sub(r" \1", text)


def _md_cell(value: Any) -> str:
    return str(value).replace("|", "\\|").replace("\n", " ")


def _md_table(headers: list[str], rows: list[dict[str, Any]]) -> str:
    lines = [
        "| " + " | ".join(headers) + " |",
        "|" + "|".join([" --- "] * len(headers)) + "|",
    ]
    for row in rows:
        lines.append("| " + " | ".join(_md_cell(row[h]) for h in headers) + " |")
    return "\n".join(lines)


def _fmt_opt(value: Any) -> str:
    return "未知" if value is None else f"{value:g}"


def _mid_key(mid: str) -> tuple[int, int]:
    try:
        return (0, int(mid[1:]))
    except (TypeError, ValueError):
        return (1, 0)


def _name_maps(g: Graph) -> tuple[dict, dict, dict, dict]:
    drug_map = {r["name"]: mid for mid, r in g.drugs.items()}
    disease_map = {g.sname(sid): sid for sid in g.diseases}
    condition_map = {g.sname(cid): cid for cid in g.conditions}
    adr_map = {g.sname(aid): aid for aid in g.adrs}
    return drug_map, disease_map, condition_map, adr_map


def _target_id(disease_map: dict, condition_map: dict, name: str) -> str | None:
    return disease_map.get(name) or condition_map.get(name)


def _card(label: str, value: int, color: str) -> str:
    return (
        f'<div style="background:{color};color:#FFFFFF;border-radius:8px;'
        f'padding:14px 10px;text-align:center;">'
        f'<div style="font-size:13px;opacity:0.92;">{label}</div>'
        f'<div style="font-size:28px;font-weight:700;line-height:1.25;">{value}</div>'
        f"</div>"
    )


# ----------------------------------------------------------------------
# 报告
# ----------------------------------------------------------------------
def _path_text(g: Graph, finding: Finding) -> str:
    """把 Finding.path 渲染成带编号的图谱路径。"""
    drug_map, disease_map, condition_map, _ = _name_maps(g)

    if finding.kind == "interaction":
        a = drug_map.get(finding.path[0])
        b = drug_map.get(finding.path[2])
        row = g.ix_pair.get(a, {}).get(b) if a and b else None
        relation = f"相互作用 {row['id']}" if row else finding.path[1]
        return f"{finding.path[0]} → {relation} → {finding.path[2]}"

    if finding.kind == "contraindication":
        mid = drug_map.get(finding.path[0])
        tid = _target_id(disease_map, condition_map, finding.path[2])
        row = g.ix_dd.get(mid, {}).get(tid) if mid and tid else None
        relation = (
            f"禁用于 {row['t_id']}"
            if row and row.get("t_id")
            else finding.path[1]
        )
        return f"{finding.path[0]} → {relation} → {finding.path[2]}"

    return " → ".join(finding.path)


def _finding_md(g: Graph, finding: Finding, index: int) -> str:
    title = _space_units(finding.title)
    return (
        f"**{index}. 【{SEVERITY_LABEL[finding.severity]}】{title}**\n\n"
        f"- 判定：{title}\n"
        f"- 证据：对应文档第 {finding.page} 页\n"
        f"- 图谱路径：`{_path_text(g, finding)}`\n"
        f"- 依据：{_space_units(finding.detail)}\n"
        f"- 处置：{_space_units(finding.action)}\n"
    )


def _alternative_rows(g: Graph, absolute: list[Finding]) -> list[dict[str, Any]]:
    """R10：只从绝对禁忌涉及的药查 alternatives，用 to_label 渲染。"""
    drug_map, _, _, _ = _name_maps(g)
    involved: list[str] = []
    for finding in absolute:
        for part in finding.path:
            mid = drug_map.get(part)
            if mid and mid not in involved:
                involved.append(mid)

    rows: list[dict[str, Any]] = []
    seen: set[tuple[str, str]] = set()
    for mid in involved:
        for alt in g.alternatives:
            if alt["from_drug"] != mid:
                continue
            key = (alt["from_drug"], alt["id"])
            if key in seen:
                continue
            seen.add(key)
            rows.append(
                {
                    "原药": g.dname(mid),
                    "建议替代": _space_units(alt["to_label"]),
                    "理由": _space_units(alt["reason"]),
                    "依据页码": f"第 {int(alt['page'])} 页",
                }
            )
    return rows


def _monitor_rows(g: Graph, drugs: list[str], stage: str) -> list[dict[str, str]]:
    rows: list[dict[str, str]] = []

    k_names = [g.dname(mid) for mid in drugs if g.drugs[mid]["high_k_risk"] == "1"]
    if k_names:
        rows.append(
            {
                "项目": f"血钾（{'、'.join(k_names)}）",
                "时间点": "1 周内",
                "目标值": "3.5–5.0 mmol/L",
            }
        )

    qt_names = [g.dname(mid) for mid in drugs if g.drugs[mid]["qt_risk"] == "1"]
    if qt_names:
        rows.append(
            {
                "项目": f"心电图 QTc（{'、'.join(qt_names)}）",
                "时间点": "联用前及 3 天内",
                "目标值": "<500 ms",
            }
        )

    by_name = {r["name"]: mid for mid, r in g.drugs.items()}
    if by_name.get("华法林") in drugs:
        rows.append({"项目": "INR（华法林）", "时间点": "起始每周", "目标值": "2.0–3.0"})
    if by_name.get("地高辛") in drugs:
        rows.append(
            {"项目": "地高辛谷浓度", "时间点": "每 3 个月", "目标值": "0.5–0.9 ng/mL"}
        )
    if by_name.get("氨茶碱") in drugs:
        rows.append(
            {"项目": "氨茶碱血药浓度", "时间点": "起始每周", "目标值": "10–20 μg/mL"}
        )

    frequency = "每 3 个月" if stage in ("G3b", "G4", "G5") else "每 6 个月"
    rows.append({"项目": "eGFR / 肌酐", "时间点": frequency, "目标值": "—"})
    return rows


def _report_md(
    g: Graph, result: dict[str, Any], patient: dict[str, Any], case_id: str
) -> str:
    absolute = result["absolute"]
    high = result["high"]
    caution = result["caution"]
    info = result["info"]
    stage = result["meta"]["stage"]
    all_findings = absolute + high + caution + info

    case_row = g.patients.get(case_id, {})
    case_name = case_row.get("name", case_id)
    bp = "未提供"
    if patient["sbp"] is not None or patient["dbp"] is not None:
        bp = f"{_fmt_opt(patient['sbp'])}/{_fmt_opt(patient['dbp'])} mmHg"
    potassium = (
        "未提供"
        if patient["potassium"] is None
        else f"{patient['potassium']:g} mmol/L"
    )
    disease_names = "、".join(g.sname(d) for d in patient["diseases"]) or "未选择"
    drug_names = "、".join(g.dname(m) for m in patient["drugs"]) or "未选择"

    lines = [
        "# 多重用药审查报告",
        "",
        f"- 载入病例：{case_id} · {case_name}",
        f"- 年龄：{patient['age']} 岁　性别：{patient.get('sex', '未填写')}",
        f"- eGFR：{patient['egfr']:g} mL/min/1.73m²（{stage}）",
        f"- 血压：{bp}　血钾：{potassium}",
        f"- 疾病：{disease_names}",
        f"- 用药：{drug_names}",
        "",
        "## 一、绝对禁忌（须立即处理）",
        "",
    ]

    if absolute:
        for idx, finding in enumerate(absolute, 1):
            lines.append(_finding_md(g, finding, idx))
    else:
        lines += [
            "未发现绝对禁忌。",
            "",
            f"本系统仅覆盖已收录的 {len(g.drugs)} 种药物与 {len(g.diseases)} 种疾病。",
            "",
        ]

    lines += ["## 二、高危相互作用", ""]
    high_interactions = [f for f in high if f.kind != "convergence"]
    if high_interactions:
        for idx, finding in enumerate(high_interactions, 1):
            lines.append(_finding_md(g, finding, idx))
    else:
        lines += ["未发现高危相互作用。", ""]

    lines += ["## 三、药物加重既有疾病与条件性风险", ""]
    conditional = sorted(
        caution + info,
        key=lambda f: (f.page, _SEV_RANK[f.severity], f.title),
    )
    if conditional:
        for idx, finding in enumerate(conditional, 1):
            lines.append(_finding_md(g, finding, idx))
    else:
        lines += ["未发现药物加重既有疾病或条件性风险。", ""]

    lines += ["## 四、风险交汇点", ""]
    convergence = [f for f in high if f.kind == "convergence"]
    if convergence:
        for idx, finding in enumerate(convergence, 1):
            lines.append(_finding_md(g, finding, idx))
    else:
        lines += ["未发现多药汇聚于同一不良反应。", ""]

    lines += ["## 五、替代方案建议", ""]
    alternative_rows = _alternative_rows(g, absolute)
    if alternative_rows:
        lines.append(
            _md_table(
                ["原药", "建议替代", "理由", "依据页码"],
                alternative_rows,
            )
        )
        lines += ["", "替代方案须由医师结合患者具体情况确认。", ""]
    else:
        lines += ["未找到已收录的替代方案。", ""]

    lines += ["## 六、监测计划", ""]
    lines.append(
        _md_table(
            ["项目", "时间点", "目标值"],
            _monitor_rows(g, patient["drugs"], stage),
        )
    )
    lines.append("")

    pages = sorted({f.page for f in all_findings})
    lines += ["## 七、证据完整性与局限", ""]
    lines.append(
        f"- 本报告共生成 {len(all_findings)} 条结论："
        f"绝对禁忌 {len(absolute)} 条、高危 {len(high)} 条、"
        f"慎用 {len(caution)} 条、提示 {len(info)} 条。"
    )
    if pages:
        lines.append(
            f"- 全部结论均带页码，共引用 {len(pages)} 个不同页码"
            f"（第 {pages[0]}–{pages[-1]} 页）。"
        )
    else:
        lines.append("- 本报告未生成结论，因此没有可引用的页码。")
    lines.append(
        f"- 本系统仅覆盖已收录的 {len(g.drugs)} 种药物与 "
        f"{len(g.diseases)} 种疾病；未收录的药物、疾病、食物与相互作用"
        "不在本报告范围内。"
    )
    lines.append("- 空白检验值按未知处理；条件性结论已在正文注明判定阈值与当前值。")
    lines.append("- 数据来源为虚构教学指南（v1.0），不得用于任何真实临床决策。")
    lines.append("")
    return "\n".join(lines)


# ----------------------------------------------------------------------
# 拓扑
# ----------------------------------------------------------------------
@dataclass
class _Node:
    id: str
    label: str
    kind: str
    x: float = 0.0
    y: float = 0.0


@dataclass
class _Edge:
    source: str
    target: str
    severity: str
    mechanism: str
    page: int


def _topology_data(
    g: Graph,
    result: dict[str, Any],
    drug_ids: list[str],
    disease_ids: list[str],
) -> tuple[list[_Node], list[_Edge]]:
    """只把当前结论画成边：报告里没有的冲突不在图上出现。"""
    drug_map, disease_map, condition_map, adr_map = _name_maps(g)

    nodes: dict[str, _Node] = {}
    for mid in drug_ids:
        nodes[mid] = _Node(mid, g.dname(mid), "drug")
    for did in disease_ids:
        nodes[did] = _Node(did, g.sname(did), "disease")

    edges: dict[tuple[str, str], _Edge] = {}

    def ensure_node(nid: str, label: str, kind: str) -> None:
        if nid not in nodes:
            nodes[nid] = _Node(nid, label, kind)

    def add_edge(
        source: str, target: str, severity: str, mechanism: str, page: int
    ) -> None:
        if source == target or source not in nodes or target not in nodes:
            return
        key = (source, target) if source < target else (target, source)
        old = edges.get(key)
        if old is None or _SEV_RANK[severity] < _SEV_RANK[old.severity]:
            edges[key] = _Edge(source, target, severity, mechanism, int(page))

    for finding in result["absolute"] + result["high"] + result["caution"] + result["info"]:
        if finding.kind == "interaction":
            source = drug_map.get(finding.path[0])
            target = drug_map.get(finding.path[2])
            if not source or not target:
                continue
            row = g.ix_pair.get(source, {}).get(target)
            add_edge(
                source,
                target,
                finding.severity,
                row["mechanism"] if row else finding.detail,
                int(row["page"]) if row else finding.page,
            )
        elif finding.kind in ("contraindication", "worsens"):
            source = drug_map.get(finding.path[0])
            target = _target_id(disease_map, condition_map, finding.path[2])
            if not source or not target:
                continue
            ensure_node(target, g.sname(target), "disease")
            row = g.ix_dd.get(source, {}).get(target)
            add_edge(
                source,
                target,
                finding.severity,
                row["mechanism"] if row else finding.detail,
                int(row["page"]) if row else finding.page,
            )
        elif finding.kind == "convergence":
            adr_id = adr_map.get(finding.path[2])
            if not adr_id:
                continue
            ensure_node(adr_id, g.sname(adr_id), "adr")
            for name in finding.path[0].split(" + "):
                mid = drug_map.get(name)
                if not mid:
                    continue
                row = g.ix_adr.get(mid, {}).get(adr_id)
                add_edge(
                    mid,
                    adr_id,
                    finding.severity,
                    row["mechanism"] if row else finding.detail,
                    int(row["page"]) if row else finding.page,
                )
        # renal / age 结论没有对应的节点类型，拓扑里不画

    return list(nodes.values()), list(edges.values())


def _assign_positions(nodes: list[_Node]) -> None:
    """横向椭圆极坐标：药物内圈，疾病与 ADR 外圈，按索引均匀分布。"""
    inner = [n for n in nodes if n.kind == "drug"]
    outer = [n for n in nodes if n.kind != "drug"]
    cx, cy = 450.0, 210.0
    rx1, ry1 = 168.0, 88.0
    rx2, ry2 = 345.0, 172.0

    for index, node in enumerate(inner):
        angle = -math.pi / 2 + 2 * math.pi * index / max(len(inner), 1)
        node.x = cx + rx1 * math.cos(angle)
        node.y = cy + ry1 * math.sin(angle)
    for index, node in enumerate(outer):
        angle = -math.pi / 2 + 2 * math.pi * index / max(len(outer), 1)
        node.x = cx + rx2 * math.cos(angle)
        node.y = cy + ry2 * math.sin(angle)


def _wrap_label(label: str, max_chars: int) -> list[str]:
    if len(label) <= max_chars:
        return [label]
    return [label[i : i + max_chars] for i in range(0, len(label), max_chars)]


def _svg(nodes: list[_Node], edges: list[_Edge]) -> str:
    node_by_id = {n.id: n for n in nodes}
    parts = [
        '<svg viewBox="0 0 900 420" xmlns="http://www.w3.org/2000/svg" '
        'style="width:100%;height:auto;display:block;">',
        '<rect width="900" height="420" fill="#FFFFFF"/>',
    ]

    for edge in edges:
        a = node_by_id[edge.source]
        b = node_by_id[edge.target]
        dash = ' stroke-dasharray="6 4"' if edge.severity == "caution" else ""
        parts.append(
            f'<line x1="{a.x:.1f}" y1="{a.y:.1f}" x2="{b.x:.1f}" y2="{b.y:.1f}" '
            f'stroke="{EDGE_COLOR[edge.severity]}" '
            f'stroke-width="{EDGE_WIDTH[edge.severity]}"'
            f'{dash} stroke-linecap="round">'
            f"<title>{html.escape(edge.mechanism)}｜第 {edge.page} 页</title>"
            f"</line>"
        )

    for node in nodes:
        cx, cy = node.x, node.y
        if node.kind == "drug":
            parts.append(
                f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="34" '
                f'fill="{NODE_COLOR["drug"]}" stroke="#FFFFFF" stroke-width="1.5"/>'
            )
            max_chars, font_size = 8, 10.5
        elif node.kind == "disease":
            parts.append(
                f'<rect x="{cx - 52:.1f}" y="{cy - 21:.1f}" width="104" height="42" '
                f'rx="11" fill="{NODE_COLOR["disease"]}" '
                'stroke="#FFFFFF" stroke-width="1.5"/>'
            )
            max_chars, font_size = 8, 10.5
        else:
            parts.append(
                f'<polygon points="{cx:.1f},{cy - 28:.1f} {cx + 36:.1f},{cy:.1f} '
                f'{cx:.1f},{cy + 28:.1f} {cx - 36:.1f},{cy:.1f}" '
                f'fill="{NODE_COLOR["adr"]}" stroke="#FFFFFF" stroke-width="1.5"/>'
            )
            max_chars, font_size = 4, 10

        lines = _wrap_label(node.label, max_chars)
        start_y = cy - (len(lines) - 1) * 6
        parts.append(
            f'<text x="{cx:.1f}" y="{start_y:.1f}" fill="#FFFFFF" '
            f'font-size="{font_size}" text-anchor="middle" '
            'dominant-baseline="middle" '
            'font-family="Microsoft YaHei, PingFang SC, sans-serif">'
        )
        for index, line in enumerate(lines):
            dy = 0 if index == 0 else 12
            parts.append(
                f'<tspan x="{cx:.1f}" dy="{dy}">{html.escape(line)}</tspan>'
            )
        parts.append("</text>")

    parts.append("</svg>")
    return "".join(parts)


def _pyvis_html(nodes: list[_Node], edges: list[_Edge]) -> str:
    if Network is None:
        raise RuntimeError("pyvis 未安装")
    net = Network(
        height="520px",
        width="100%",
        bgcolor="#FFFFFF",
        font_color="#1F2933",
        directed=False,
        cdn_resources="remote",
    )
    net.toggle_physics(False)

    for node in nodes:
        options: dict[str, Any] = {
            "label": node.label,
            "title": node.label,
            "shape": NODE_SHAPE[node.kind],
            "x": node.x,
            "y": node.y,
            "physics": False,
            "color": {"background": NODE_COLOR[node.kind], "border": "#FFFFFF"},
            "font": {"color": "#FFFFFF", "size": 12},
            "size": 22 if node.kind == "drug" else 18,
        }
        if node.kind == "disease":
            options["shapeProperties"] = {"borderRadius": 8}
        net.add_node(node.id, **options)

    for edge in edges:
        net.add_edge(
            edge.source,
            edge.target,
            color=EDGE_COLOR[edge.severity],
            width=EDGE_WIDTH[edge.severity],
            dashes=edge.severity == "caution",
            title=f"{edge.mechanism}｜第 {edge.page} 页",
        )
    return net.generate_html()


def _render_topology(nodes: list[_Node], edges: list[_Edge]) -> None:
    _assign_positions(nodes)
    if Network is not None:
        try:
            components.html(_pyvis_html(nodes, edges), height=540, scrolling=False)
            return
        except Exception:
            pass
    st.markdown(_svg(nodes, edges), unsafe_allow_html=True)


# ----------------------------------------------------------------------
# 数据与状态
# ----------------------------------------------------------------------
def _schema_problem() -> str | None:
    problems: list[str] = []
    for name, columns in REQUIRED_COLUMNS.items():
        path = DATA_DIR / name
        try:
            with path.open("r", encoding="utf-8-sig", newline="") as f:
                header = next(csv.reader(f), None)
        except (OSError, UnicodeError) as exc:
            problems.append(f"{name} 读取失败（{exc}）")
            continue
        if not header:
            problems.append(f"{name} 为空文件或缺少表头")
            continue
        missing = [column for column in columns if column not in header]
        if missing:
            problems.append(f"{name} 缺少列：{'、'.join(missing)}")
    return "；".join(problems) if problems else None


@st.cache_resource
def get_graph() -> Graph:
    return Graph()


def _ss_get(key: str, default: Any = None) -> Any:
    return st.session_state[key] if key in st.session_state else default


def _apply_case(g: Graph, case_id: str) -> None:
    row = g.patients[case_id]
    st.session_state.age = int(row["age"])
    st.session_state.sex = row["sex"]
    st.session_state.egfr = int(round(float(row["egfr"])))
    st.session_state.sbp = int(row["sbp"]) if row["sbp"] else None
    st.session_state.dbp = int(row["dbp"]) if row["dbp"] else None
    st.session_state.potassium = float(row["potassium"]) if row["potassium"] else None
    st.session_state.disease_ids = [x for x in row["diseases"].split("|") if x]
    merged = [x for x in row["drugs"].split("|") if x]
    merged += [x for x in row["trigger_drug"].split("|") if x]
    st.session_state.drug_ids = list(dict.fromkeys(merged))


def _load_case() -> None:
    _apply_case(get_graph(), st.session_state.case_id)


def _init_state(g: Graph) -> None:
    if "case_id" not in st.session_state:
        st.session_state.case_id = next(iter(g.patients))
    if "age" not in st.session_state:
        _apply_case(g, st.session_state.case_id)
    if "view" not in st.session_state:
        st.session_state.view = "冲突拓扑"


def _review(g: Graph, patient: dict[str, Any]) -> dict[str, Any]:
    # review 很快；上一轮超过 0.3 秒时本轮显示 spinner
    slow = bool(_ss_get("_review_slow", False))
    start = time.perf_counter()
    if slow:
        with st.spinner("审查中…"):
            result = g.review(patient)
    else:
        result = g.review(patient)
    st.session_state["_review_slow"] = (time.perf_counter() - start) > 0.3
    return result


def _warn_drug_ids(g: Graph, absolute: list[Finding]) -> set[str]:
    drug_map, _, _, _ = _name_maps(g)
    ids: set[str] = set()
    for finding in absolute:
        if not finding.path:
            continue
        mid = drug_map.get(finding.path[0])
        if mid:
            ids.add(mid)
    return ids


# ----------------------------------------------------------------------
# 页面
# ----------------------------------------------------------------------
def _render_qa(g: Graph, patient: dict[str, Any]) -> None:
    """GraphRAG 问答视图：自然语言 → 意图路由 → 图谱检索 → 生成 → 引用校验。

    与左侧勾选式审查的区别：
      勾选式走 reasoning.review()，穷举已知边，结果可复现；
      问答走 answer.ask()，先判断「该查什么」，再由模型组织语言。
    """
    if llm_client.enabled():
        st.success("AI 已启用 · 回答附 [E*]/[P*] 引用，可回查原文页码")
    else:
        st.warning(
            "AI 未启用（未检测到 LLM_API_KEY）。当前展示的是图谱检索结果，**非模型生成**。\n\n"
            "在项目根目录创建 .env 并填入 LLM_API_KEY 后即可启用生成。"
        )

    def _fill(text: str) -> None:
        st.session_state["qa_input"] = text

    st.text_input(
        "提问",
        key="qa_input",
        placeholder="例如：氨茶碱和克拉霉素能一起用吗？",
        label_visibility="collapsed",
    )

    ex1, ex2, ex3 = st.columns(3)
    with ex1:
        st.button(
            "G 类 · 西柚汁几类几种",
            use_container_width=True,
            on_click=_fill,
            args=("这份指南中，与西柚汁有相互作用的药物共有几类几种？",),
        )
    with ex2:
        st.button(
            "M 类 · 两药能否联用",
            use_container_width=True,
            on_click=_fill,
            args=("氨茶碱和克拉霉素能一起用吗？",),
        )
    with ex3:
        st.button(
            "U 类 · 库外药物",
            use_container_width=True,
            on_click=_fill,
            args=("替尔泊肽的起始剂量是多少？",),
        )

    if st.button("提问", type="primary", use_container_width=True):
        question = (st.session_state.get("qa_input") or "").strip()
        if not question:
            st.info("请先输入问题。")
        else:
            with st.spinner("检索图谱并生成回答…"):
                st.session_state["qa_result"] = qa.ask(g, question, patient)

    result = st.session_state.get("qa_result")
    if not result:
        st.caption(
            "四类问题分别考察：L 单点事实 ｜ M 多跳联用 ｜ G 全局统计 ｜ U 库外拒答。"
        )
        return

    st.markdown(result["text"])

    tags = [f"路由 {result['route']}"]
    if result.get("degraded"):
        tags.append("规则降级")
    if result.get("refused"):
        tags.append("已拒答")
    if result.get("refs"):
        tags.append(
            f"引用 {result['refs']} 处 · 有效 {result['citation_precision'] * 100:.0f}%"
        )
    st.caption(" · ".join(tags))


def main() -> None:
    st.set_page_config(layout="wide", page_title="老年多重用药安全审查")
    st.header("老年多重用药安全审查")
    st.caption(
        "数据来源：02_data/*.csv ｜ 虚构教学资料，基于真实药理机制构造，"
        "不得用于任何真实临床决策"
    )

    problem = _schema_problem()
    if problem:
        st.error(f"数据列校验失败：{problem}")
        st.stop()

    try:
        g = get_graph()
    except Exception as exc:
        st.error(f"数据加载失败：{exc}")
        st.stop()

    _init_state(g)

    # ---------------- 侧栏：患者数字孪生 ----------------
    with st.sidebar:
        st.subheader("患者数字孪生")

        def case_label(pid: str) -> str:
            row = g.patients[pid]
            return f"{pid} · {row['name']} · {row['event']}"

        st.selectbox(
            "载入病例",
            options=list(g.patients),
            format_func=case_label,
            key="case_id",
            on_change=_load_case,
        )

        age_col, sex_col = st.columns(2)
        with age_col:
            age = st.number_input(
                "年龄（岁）", min_value=65, max_value=100, step=1, key="age"
            )
        with sex_col:
            sex = st.selectbox("性别", options=["男", "女"], key="sex")

        egfr_col, k_col = st.columns(2)
        with egfr_col:
            egfr = st.number_input(
                "eGFR",
                min_value=5,
                max_value=120,
                step=1,
                key="egfr",
                help="单位：mL/min/1.73 m²",
            )
        with k_col:
            potassium = st.number_input(
                "血钾（mmol/L）",
                min_value=2.0,
                max_value=7.5,
                step=0.1,
                format="%.1f",
                key="potassium",
                placeholder="未知",
            )

        bp_left, bp_right = st.columns(2)
        with bp_left:
            sbp = st.number_input(
                "收缩压（mmHg）",
                min_value=0,
                max_value=250,
                step=1,
                key="sbp",
                placeholder="未知",
            )
        with bp_right:
            dbp = st.number_input(
                "舒张压（mmHg）",
                min_value=0,
                max_value=250,
                step=1,
                key="dbp",
                placeholder="未知",
            )

        diseases = st.multiselect(
            "疾病",
            options=list(g.diseases),
            format_func=lambda did: (
                f"{g.diseases[did]['name']} · {g.diseases[did]['abbr']}"
            ),
            key="disease_ids",
        )

        # 先用当前已选药物算一遍，用于给选项加 ⚠（值仍是 id，不会改动已选）
        preview_patient = {
            "age": age,
            "egfr": egfr,
            "sbp": sbp,
            "dbp": dbp,
            "potassium": potassium,
            "diseases": diseases,
            "drugs": list(_ss_get("drug_ids", [])),
            "sex": sex,
        }
        preview = _review(g, preview_patient)
        warn_ids = _warn_drug_ids(g, preview["absolute"])

        def drug_label(mid: str) -> str:
            row = g.drugs[mid]
            alias = row["alias"].replace("|", "/")
            label = f"{row['name']} · {alias}" if alias else row["name"]
            return label + (" ⚠" if mid in warn_ids else "")

        drugs = st.multiselect(
            "药物",
            options=list(g.drugs),
            format_func=drug_label,
            key="drug_ids",
        )
        if warn_ids:
            names = "、".join(
                g.dname(mid) for mid in sorted(warn_ids, key=_mid_key)
            )
            st.error(f"⚠ 已触发绝对禁忌的药物：{names}")

        patient = {
            "age": age,
            "egfr": egfr,
            "sbp": sbp,
            "dbp": dbp,
            "potassium": potassium,
            "diseases": diseases,
            "drugs": drugs,
            "sex": sex,
        }
        result = _review(g, patient)
        st.caption(f"已选 {len(drugs)} 种药 × {len(diseases)} 种病")

    # ---------------- 主区：指标卡 + 视图切换 ----------------
    card_left, card_mid, card_right = st.columns(3)
    with card_left:
        st.markdown(
            _card("绝对禁忌", len(result["absolute"]), "#D64545"),
            unsafe_allow_html=True,
        )
    with card_mid:
        st.markdown(
            _card("高危", len(result["high"]), "#E08B3C"),
            unsafe_allow_html=True,
        )
    with card_right:
        st.markdown(
            _card("慎用", len(result["caution"]), "#9AA5B1"),
            unsafe_allow_html=True,
        )

    def _generate_report() -> None:
        st.session_state["show_report"] = True
        st.session_state["view"] = "审查报告"

    action_col, view_col = st.columns([3.2, 1])
    with action_col:
        st.button(
            "⚠️ 生成全维用药安全评估",
            type="primary",
            use_container_width=True,
            on_click=_generate_report,
        )
    with view_col:
        view = st.radio(
            "视图",
            options=["冲突拓扑", "审查报告", "智能问答"],
            horizontal=True,
            key="view",
            label_visibility="collapsed",
        )

    if view == "冲突拓扑":
        if not drugs:
            st.markdown(
                '<div style="color:#9AA5B1;padding:3rem 0;text-align:center;">'
                "勾选左侧药物后生成拓扑</div>",
                unsafe_allow_html=True,
            )
        else:
            nodes, edges = _topology_data(g, result, drugs, diseases)
            _render_topology(nodes, edges)
            st.caption(
                "形状：圆＝药物　圆角矩形＝疾病　菱形＝不良反应 ｜ "
                "颜色：红＝绝对禁忌　橙＝高危　灰＝慎用　"
                "（悬停边查看机制与页码）"
            )
            if not edges:
                st.caption("当前未发现可绘制的冲突边。")
    elif view == "审查报告":
        if _ss_get("show_report", False):
            report = _report_md(g, result, patient, st.session_state.case_id)
            st.markdown(report)
            st.download_button(
                "下载 Markdown",
                data=report,
                file_name="用药审查报告.md",
                mime="text/markdown",
                use_container_width=True,
            )
            with st.expander("复制报告文本（st.code 兜底）"):
                st.code(report, language="markdown")
        else:
            st.info("点击上方「⚠️ 生成全维用药安全评估」生成报告。")
    else:
        _render_qa(g, patient)


if __name__ == "__main__":
    main()
