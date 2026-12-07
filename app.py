#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
app.py — 老年多重用药安全审查 · 侧栏工作台（P5.3）

侧栏：患者数字孪生　主区：冲突拓扑 / 结构化审查报告 / 智能问答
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

from feedback import record_feedback
from qa_service import QAService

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

NODE_COLOR = {"drug": "#0F4C81", "disease": "#64748B", "adr": "#B42318"}
NODE_SHAPE = {"drug": "circle", "disease": "box", "adr": "diamond"}
EDGE_COLOR = {
    "absolute": "#C2413B",
    "high": "#C77A2E",
    "caution": "#94A3B8",
    "info": "#94A3B8",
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


_CSS = """
<style>
:root {
  --brand: #0F766E;
  --brand-deep: #115E59;
  --ink: #0F172A;
  --muted: #64748B;
  --line: #E3E9F0;
  --surface: #FFFFFF;
  --canvas: #F4F7FA;
}
html, body, [class*="css"] {
  font-family: "Inter", "Segoe UI", "PingFang SC", "Microsoft YaHei", sans-serif;
}
[data-testid="stAppViewContainer"] {
  background:
    radial-gradient(1100px 480px at 78% -12%, rgba(15,118,110,.075), transparent 62%),
    linear-gradient(180deg, #F7F9FC 0%, #F3F6F9 100%);
}
[data-testid="stHeader"] { background: transparent; }
[data-testid="stToolbar"] { right: 1rem; top: .45rem; }
#MainMenu, footer, [data-testid="stDecoration"] { visibility: hidden; }
.block-container {
  padding-top: 1.25rem;
  padding-bottom: 2.5rem;
  max-width: 1460px;
}
[data-testid="stSidebar"] {
  background: #FFFFFF;
  border-right: 1px solid var(--line);
}
[data-testid="stSidebar"] [data-testid="stSidebarContent"] { padding-top: .55rem; }
[data-testid="stSidebar"] [data-testid="stVerticalBlock"] { gap: .5rem; }
h1, h2, h3, h4 { color: var(--ink); letter-spacing: -.02em; }

/* ---------- 页头 ---------- */
.app-head {
  display: flex; justify-content: space-between; align-items: flex-start;
  gap: 1.4rem; padding: .05rem 0 .78rem;
}
.brand { display: flex; align-items: center; gap: .85rem; }
.brand-mark {
  width: 42px; height: 42px; flex: 0 0 42px; border-radius: 12px;
  background: linear-gradient(135deg, #0F766E, #115E59);
  color: #FFFFFF; display: flex; align-items: center; justify-content: center;
  font-size: 23px; font-weight: 700;
  box-shadow: 0 8px 18px rgba(15,118,110,.22);
}
.eyebrow {
  font-size: 9.5px; letter-spacing: .14em; font-weight: 800;
  color: #6B7C93; text-transform: uppercase;
  white-space: nowrap; overflow: hidden; text-overflow: ellipsis;
}
.app-head .brand h1 {
  font-size: 1.55rem; line-height: 1.16; font-weight: 800;
  margin: .13rem 0 .16rem;
}
.app-head .sub { font-size: .77rem; color: #6B7C93; }
.head-chips {
  display: flex; gap: .42rem; flex-wrap: wrap;
  justify-content: flex-end; padding-top: .35rem;
}
.chip {
  display: inline-flex; align-items: center; gap: .38rem;
  padding: .32rem .6rem; border-radius: 999px;
  font-size: .68rem; font-weight: 650; white-space: nowrap;
  border: 1px solid #E2E8F0; background: #FFFFFF; color: #475569;
}
.chip.on { background: #E8F7F4; border-color: #B7E4DD; color: #0F766E; }
.chip.off { background: #FFF7ED; border-color: #FED7AA; color: #B45309; }
.chip .dot {
  width: 6px; height: 6px; border-radius: 50%;
  background: #94A3B8; display: inline-block;
}
.chip.on .dot { background: #0F766E; }
.chip.off .dot { background: #D97706; }

/* ---------- 患者横幅 ---------- */
.patient-card {
  position: relative; overflow: hidden;
  display: flex; align-items: center; justify-content: space-between;
  gap: 1.1rem; flex-wrap: wrap;
  background: var(--surface); border: 1px solid var(--line);
  border-radius: 16px; padding: .8rem 1rem .8rem 1.15rem;
  box-shadow: 0 8px 24px rgba(15,23,42,.045);
  margin-bottom: .85rem;
}
.patient-card::before {
  content: ""; position: absolute; left: 0; top: 0; bottom: 0; width: 4px;
  background: linear-gradient(180deg, #0F766E, #5EEAD4);
}
.patient-main {
  display: flex; align-items: center; gap: .75rem;
  flex: 1 1 210px; min-width: 210px;
}
.p-avatar {
  width: 42px; height: 42px; flex: 0 0 42px; border-radius: 11px;
  background: #EEF6F5; color: #0F766E;
  display: flex; align-items: center; justify-content: center;
  font-weight: 800; font-size: .9rem; letter-spacing: .03em;
}
.p-name { font-size: 1.08rem; font-weight: 750; line-height: 1.25; }
.p-meta { font-size: .7rem; color: #6B7C93; margin-top: .12rem; }
.p-event {
  display: inline-block; margin-top: .28rem; padding: .1rem .42rem;
  border: 1px solid #EEF2F6; border-radius: 6px;
  background: #F8FAFC; color: #334155; font-size: .72rem;
}
.vitals {
  display: flex; gap: .32rem; flex-wrap: wrap;
  flex: 1 1 330px; justify-content: flex-end;
}
.vital {
  min-width: 58px; padding: .36rem .52rem; border-radius: 9px;
  background: #F8FAFC; border: 1px solid #EDF1F5;
}
.vital span {
  display: block; font-size: .58rem; font-weight: 650;
  color: #8493A5; letter-spacing: .02em; line-height: 1.3;
}
.vital b {
  display: block; margin-top: .05rem; font-size: .8rem;
  color: var(--ink); white-space: nowrap; line-height: 1.3;
}
.risk {
  min-width: 96px; padding: .48rem .62rem; border-radius: 10px;
  border: 1px solid; text-align: left; flex: 0 0 auto;
}
.risk .r-label {
  display: block; font-size: .6rem; font-weight: 700;
  letter-spacing: .04em; opacity: .8;
}
.risk .r-num {
  display: block; margin-top: .1rem; font-size: 1.3rem;
  font-weight: 800; line-height: 1.05;
}
.risk .r-sub { display: block; font-size: .62rem; margin-top: .12rem; }
.risk.danger { background: #FEF2F2; border-color: #FECACA; color: #B42318; }
.risk.warn { background: #FFF8ED; border-color: #FDE3BF; color: #B45309; }
.risk.safe { background: #ECFDF5; border-color: #BBF7D0; color: #047857; }

/* ---------- KPI ---------- */
.kpi {
  background: var(--surface); border: 1px solid var(--line);
  border-radius: 14px; padding: .62rem .85rem;
  box-shadow: 0 6px 18px rgba(15,23,42,.035);
  position: relative; overflow: hidden; min-height: 78px;
}
.kpi::before {
  content: ""; position: absolute; left: 0; top: 0; bottom: 0;
  width: 3px; background: var(--tone);
}
.kpi.red { --tone: #B42318; }
.kpi.amber { --tone: #B54708; }
.kpi.slate { --tone: #64748B; }
.kpi-label {
  display: flex; align-items: center; gap: .4rem;
  font-size: .72rem; font-weight: 650; color: #5B6B7F;
}
.kpi-dot {
  width: 7px; height: 7px; border-radius: 50%;
  background: var(--tone); display: inline-block;
}
.kpi-value {
  font-size: 1.55rem; font-weight: 800; color: var(--ink);
  line-height: 1.08; margin-top: .1rem;
}
.kpi-hint { font-size: .6rem; color: #8A97A8; }

/* ---------- 视图标题 ---------- */
.view-head {
  display: flex; align-items: flex-end; justify-content: space-between;
  gap: 1rem; flex-wrap: wrap; margin: .25rem 0 .65rem;
}
.view-head h2 { font-size: 1.14rem; font-weight: 800; margin: .06rem 0 0; }
.view-note { font-size: .68rem; color: #7B8A9E; margin-top: .1rem; }
.legend-row {
  display: flex; align-items: center; gap: .65rem; flex-wrap: wrap;
  padding: .3rem .55rem; border-radius: 9px;
  border: 1px solid #E8EDF3; background: rgba(255,255,255,.7);
}
.legend-item {
  display: inline-flex; align-items: center; gap: .28rem;
  font-size: .62rem; color: #64748B; white-space: nowrap;
}
.lg-dot { width: 8px; height: 8px; border-radius: 50%; background: #0F4C81; }
.lg-rect { width: 11px; height: 8px; border-radius: 2px; background: #64748B; }
.lg-diamond {
  width: 8px; height: 8px; background: #B42318;
  transform: rotate(45deg); border-radius: 1px;
}
.lg-line { width: 14px; height: 2px; border-radius: 2px; background: #C2413B; }
.lg-line.amber { background: #C77A2E; }
.lg-line.gray { background: #94A3B8; }

/* ---------- 图表卡片 / 空状态 ---------- */
.graph-shell {
  background: #FFFFFF; border: 1px solid var(--line); border-radius: 16px;
  padding: .45rem; box-shadow: 0 10px 28px rgba(15,23,42,.05);
  overflow: hidden;
}
.empty {
  display: flex; flex-direction: column; align-items: center;
  justify-content: center; gap: .28rem; text-align: center;
  padding: 2.6rem 1rem; border: 1px dashed #D7E0EA;
  border-radius: 14px; background: rgba(255,255,255,.55);
}
.empty-icon { font-size: 1.6rem; color: #A7B4C4; line-height: 1; }
.empty b { font-size: .88rem; color: #334155; }
.empty span { font-size: .72rem; color: #8493A5; max-width: 420px; }

/* ---------- 侧栏 ---------- */
.side-brand {
  display: flex; align-items: center; gap: .65rem;
  padding: .1rem 0 .75rem; margin-bottom: .1rem;
  border-bottom: 1px solid #EEF2F6;
}
.side-logo {
  width: 32px; height: 32px; border-radius: 9px;
  display: flex; align-items: center; justify-content: center;
  background: #E8F7F4; color: #0F766E; font-size: 15px; font-weight: 800;
}
.side-brand b { display: block; font-size: .84rem; color: var(--ink); line-height: 1.2; }
.side-brand span {
  display: block; font-size: .56rem; letter-spacing: .13em;
  color: #94A3B8; font-weight: 700; margin-top: .1rem;
}
.side-section {
  display: flex; align-items: center; justify-content: space-between;
  gap: .5rem; min-height: 22px; margin: .68rem 0 .18rem;
  padding: .05rem 0 .1rem; line-height: 1.4;
}
.side-section span {
  font-size: .72rem; font-weight: 800; letter-spacing: .07em;
  color: #0B5F58; text-transform: uppercase; line-height: 1.4;
}
[data-testid="stSidebar"] [data-testid="stMarkdownContainer"]:has(> .side-section) {
  margin-bottom: 0 !important; height: auto !important; overflow: visible !important;
}
.side-section em {
  font-size: .62rem; font-style: normal; color: #9AA7B8;
  line-height: 1.4; text-align: right;
}
.side-summary {
  display: flex; align-items: center; gap: .38rem;
  margin-top: .3rem; padding: .48rem .6rem;
  border-radius: 9px; background: #F8FAFC; border: 1px solid #EEF2F6;
  font-size: .68rem; color: #64748B;
}
.side-summary b { color: var(--ink); }
.side-summary .s-dot {
  width: 6px; height: 6px; border-radius: 50%;
  background: #0F766E; display: inline-block;
}
[data-testid="stSidebar"] label p {
  font-size: .72rem; font-weight: 600; color: #5B6B7F;
}
[data-testid="stSidebar"] [data-baseweb="select"] > div,
[data-testid="stSidebar"] [data-baseweb="input"] > div {
  border-radius: 8px; border-color: #DCE3EB; background: #FBFCFE;
}
[data-testid="stSidebar"] [data-baseweb="input"] input { font-size: .8rem; }
[data-testid="stMultiSelectTagsContainer"] > span > span {
  background: #E8F7F4 !important; border-radius: 6px !important;
}
[data-testid="stMultiSelectTagsContainer"] > span > span span {
  color: #0F766E !important; font-weight: 600;
}
[data-testid="stMultiSelectTagsContainer"] > span > span svg {
  color: #0F766E !important; fill: #0F766E !important;
}

/* ---------- 控件 ---------- */
.stButton > button, .stDownloadButton > button {
  border-radius: 10px; border: 1px solid #D8E0EA;
  font-weight: 650; min-height: 2.55rem;
  transition: transform .12s ease, box-shadow .12s ease, border-color .12s ease;
}
.stButton > button:hover, .stDownloadButton > button:hover {
  transform: translateY(-1px); border-color: #B9C6D4;
  box-shadow: 0 6px 16px rgba(15,23,42,.08);
}
.stButton > button[kind="primary"], .stDownloadButton > button[kind="primary"] {
  background: var(--brand); border-color: var(--brand); color: #FFFFFF;
  box-shadow: 0 5px 14px rgba(15,118,110,.2);
}
.stButton > button[kind="primary"]:hover,
.stDownloadButton > button[kind="primary"]:hover {
  background: var(--brand-deep); border-color: var(--brand-deep);
  color: #FFFFFF;
}
[data-testid="stRadio"] [role="radiogroup"] {
  display: flex; flex-wrap: nowrap; gap: 3px;
  background: #EDF2F6; border: 1px solid #E5EBF2;
  padding: 4px; border-radius: 11px;
}
[data-testid="stRadio"] [role="radiogroup"] label {
  flex: 1 1 0; display: flex; align-items: center; justify-content: center;
  margin: 0 !important; padding: 6px 10px !important;
  border-radius: 8px; background: transparent;
  transition: background .12s ease, box-shadow .12s ease;
}
[data-testid="stRadio"] [role="radiogroup"] label > div > div:first-child {
  display: none !important;
}
[data-testid="stRadio"] [role="radiogroup"] label:has(input:checked) {
  background: #FFFFFF; box-shadow: 0 1px 5px rgba(15,23,42,.13);
}
[data-testid="stRadio"] [role="radiogroup"] label p {
  font-size: .76rem; font-weight: 650; color: #64748B; white-space: nowrap;
}
[data-testid="stRadio"] [role="radiogroup"] label:has(input:checked) p {
  color: #0F766E;
}
[data-testid="stForm"] { border: 0; padding: 0; }
[data-testid="stTextInput"] [data-baseweb="input"] {
  border-radius: 10px; background: #FFFFFF;
}
[data-testid="stTextInput"] input { font-size: .86rem; }
[data-testid="stAlert"] { border-radius: 11px; border: 1px solid #E2E8F0; }
[data-testid="stVerticalBlockBorderWrapper"] {
  background: #FFFFFF; border-color: var(--line) !important;
  border-radius: 14px;
}

/* ---------- Markdown 报告 ---------- */
[data-testid="stMarkdownContainer"] h1 {
  font-size: 1.48rem; line-height: 1.25; font-weight: 800;
  margin: .1rem 0 .85rem;
}
[data-testid="stMarkdownContainer"] h2 {
  font-size: 1.02rem; font-weight: 800; margin-top: 1.45rem;
  border-left: 3px solid var(--brand); padding-left: .55rem;
}
[data-testid="stMarkdownContainer"] h3 {
  font-size: .9rem; font-weight: 750; margin-top: 1rem;
}
[data-testid="stMarkdownContainer"] table {
  width: 100%; border-collapse: collapse; font-size: .78rem;
  margin: .55rem 0 .9rem; border-radius: 8px; overflow: hidden;
}
[data-testid="stMarkdownContainer"] th {
  background: #F1F5F9; color: #334155; font-weight: 700;
  text-align: left; padding: .4rem .55rem; border: 1px solid #E2E8F0;
}
[data-testid="stMarkdownContainer"] td {
  padding: .38rem .55rem; border: 1px solid #E8EDF3; vertical-align: top;
}
[data-testid="stMarkdownContainer"] tr:nth-child(even) td { background: #FBFCFE; }
[data-testid="stMarkdownContainer"] blockquote {
  border-left: 3px solid #CBD5E1; color: #475569;
  background: #F8FAFC; padding: .45rem .7rem; border-radius: 0 7px 7px 0;
}
[data-testid="stMarkdownContainer"] code {
  background: #F1F5F9; color: #0F4C81; border-radius: 4px;
}

/* ---------- 问答 ---------- */
.qa-banner {
  display: flex; align-items: flex-start; gap: .65rem;
  padding: .7rem .9rem .76rem; border-radius: 12px; margin-bottom: .7rem;
  border: 1px solid; line-height: 1.5;
}
.qa-banner.on { background: #F0FBF9; border-color: #B7E4DD; color: #115E59; }
.qa-banner.off { background: #FFF8ED; border-color: #FDE3BF; color: #92400E; }
.qa-ico {
  width: 24px; height: 24px; flex: 0 0 24px; border-radius: 7px;
  display: flex; align-items: center; justify-content: center;
  background: rgba(255,255,255,.75); font-size: .8rem;
}
.qa-banner b { display: block; font-size: .76rem; line-height: 1.45; }
.qa-banner span {
  display: block; font-size: .68rem; opacity: .85;
  margin-top: .12rem; line-height: 1.55;
}
.answer-meta {
  display: flex; align-items: center; gap: .38rem; flex-wrap: wrap;
  margin: .7rem 0 .45rem;
}
.tag {
  display: inline-flex; align-items: center; padding: .18rem .46rem;
  border-radius: 999px; font-size: .62rem; font-weight: 650;
  background: #F1F5F9; border: 1px solid #E2E8F0; color: #475569;
}
.tag.ok { background: #ECFDF5; border-color: #BBF7D0; color: #047857; }
.tag.warn { background: #FFF7ED; border-color: #FED7AA; color: #B45309; }
.feedback-hint {
  margin: .8rem 0 .2rem; font-size: .68rem; color: #7B8A9E;
}
.app-foot {
  display: flex; justify-content: space-between; gap: 1rem; flex-wrap: wrap;
  margin-top: 2rem; padding-top: .8rem;
  border-top: 1px solid #E2E8F0; font-size: .65rem; color: #94A3B8;
}

@media (max-width: 980px) {
  .app-head { flex-direction: column; }
  .head-chips { justify-content: flex-start; padding-top: 0; }
  .patient-card { align-items: flex-start; }
}
</style>
"""


def _inject_theme() -> None:
    st.markdown(_CSS, unsafe_allow_html=True)


def _header_html() -> str:
    ai_on = llm_client.enabled()
    ai_chip = (
        '<span class="chip on"><span class="dot"></span>AI 已启用</span>'
        if ai_on
        else '<span class="chip off"><span class="dot"></span>AI 未启用 · 规则模式</span>'
    )
    return (
        '<div class="app-head">'
        '<div class="brand">'
        '<div class="brand-mark">✚</div>'
        '<div>'
        '<div class="eyebrow">Geriatric Polypharmacy · CDS</div>'
        '<h1>老年多重用药安全审查</h1>'
        '<div class="sub">跨科室用药清单合并 · 相互作用与肾功能核查 · 每条结论可回溯页码</div>'
        "</div>"
        "</div>"
        f'<div class="head-chips">{ai_chip}'
        '<span class="chip"><span class="dot"></span>虚构教学数据</span>'
        "</div>"
        "</div>"
    )


def _hero_html(
    g: Graph,
    patient: dict[str, Any],
    case_id: str,
    result: dict[str, list[Finding]],
) -> str:
    row = g.patients.get(case_id, {})
    name = html.escape(str(row.get("name") or "当前患者"))
    dept = html.escape(str(row.get("trigger_dept") or "门诊"))
    event = html.escape(str(row.get("event") or ""))
    stage = g.stage_of(patient.get("egfr", 0))
    sbp, dbp = patient.get("sbp"), patient.get("dbp")
    bp = "未知" if sbp is None or dbp is None else f"{int(sbp)}/{int(dbp)}"
    potassium = _fmt_opt(patient.get("potassium"))
    sex = html.escape(str(patient.get("sex") or "—"))
    drugs_n = len(patient.get("drugs") or [])
    diseases_n = len(patient.get("diseases") or [])

    absolute_n = len(result.get("absolute", []))
    high_n = len(result.get("high", []))
    if absolute_n:
        risk_cls, risk_num, risk_sub = "danger", f"{absolute_n} 项", "绝对禁忌 · 立即处置"
    elif high_n:
        risk_cls, risk_num, risk_sub = "warn", f"{high_n} 项", "高危 · 需调整方案"
    else:
        risk_cls, risk_num, risk_sub = "safe", "0 项", "未发现绝对禁忌"

    return (
        '<div class="patient-card">'
        '<div class="patient-main">'
        f'<div class="p-avatar">{html.escape(case_id)}</div>'
        "<div>"
        f'<div class="p-name">{name}</div>'
        f'<div class="p-meta">{html.escape(case_id)} · {dept} · 当前患者</div>'
        f'<div class="p-event">{event}</div>'
        "</div>"
        "</div>"
        '<div class="vitals">'
        f'<div class="vital"><span>年龄 / 性别</span><b>{int(patient.get("age", 0))} 岁 · {sex}</b></div>'
        f'<div class="vital"><span>eGFR</span><b>{float(patient.get("egfr", 0)):.0f} · {stage}</b></div>'
        f'<div class="vital"><span>血压 mmHg</span><b>{bp}</b></div>'
        f'<div class="vital"><span>血钾 mmol/L</span><b>{potassium}</b></div>'
        f'<div class="vital"><span>用药 / 合并症</span><b>{drugs_n} / {diseases_n}</b></div>'
        "</div>"
        f'<div class="risk {risk_cls}">'
        '<span class="r-label">风险状态</span>'
        f'<span class="r-num">{risk_num}</span>'
        f'<span class="r-sub">{risk_sub}</span>'
        "</div>"
        "</div>"
    )


def _kpi(label: str, value: int, hint: str, tone: str) -> str:
    return (
        f'<div class="kpi {tone}">'
        f'<div class="kpi-label"><span class="kpi-dot"></span>{html.escape(label)}</div>'
        f'<div class="kpi-value">{value}</div>'
        f'<div class="kpi-hint">{html.escape(hint)}</div>'
        "</div>"
    )


def _side_brand() -> str:
    return (
        '<div class="side-brand">'
        '<div class="side-logo">✚</div>'
        "<div><b>用药审查</b><span>CDS WORKBENCH</span></div>"
        "</div>"
    )


def _side_section(title: str, note: str = "") -> None:
    note_html = f"<em>{html.escape(note)}</em>" if note else ""
    st.markdown(
        f'<div class="side-section"><span>{html.escape(title)}</span>{note_html}</div>',
        unsafe_allow_html=True,
    )


def _view_head(eyebrow: str, title: str, note: str = "", extra: str = "") -> str:
    return (
        '<div class="view-head">'
        "<div>"
        f'<div class="eyebrow">{html.escape(eyebrow)}</div>'
        f"<h2>{html.escape(title)}</h2>"
        f'<div class="view-note">{html.escape(note)}</div>'
        "</div>"
        f"{extra}"
        "</div>"
    )


def _legend_html() -> str:
    return (
        '<div class="legend-row">'
        '<span class="legend-item"><i class="lg-dot"></i>药物</span>'
        '<span class="legend-item"><i class="lg-rect"></i>疾病</span>'
        '<span class="legend-item"><i class="lg-diamond"></i>不良反应</span>'
        '<span class="legend-item"><i class="lg-line"></i>绝对禁忌</span>'
        '<span class="legend-item"><i class="lg-line amber"></i>高危</span>'
        '<span class="legend-item"><i class="lg-line gray"></i>慎用</span>'
        "</div>"
    )


def _empty_state(title: str, detail: str, icon: str = "◌") -> None:
    st.markdown(
        '<div class="empty">'
        f'<div class="empty-icon">{html.escape(icon)}</div>'
        f"<b>{html.escape(title)}</b>"
        f"<span>{html.escape(detail)}</span>"
        "</div>",
        unsafe_allow_html=True,
    )


def _qa_banner(ai_on: bool) -> str:
    if ai_on:
        return (
            '<div class="qa-banner on"><div class="qa-ico">✦</div><div>'
            "<b>AI 已启用 · GraphRAG 回答</b>"
            "<span>问答与 41 题评测共用 qa_service 入口；回答后标注实际检索后端，附引用可回查页码。</span>"
            "</div></div>"
        )
    return (
        '<div class="qa-banner off"><div class="qa-ico">◇</div><div>'
        "<b>AI 未启用 · 当前展示图谱检索结果</b>"
        "<span>这不是模型生成。在 .env 填入 LLM_API_KEY 后启用；问答与评测仍共用同一入口。</span>"
        "</div></div>"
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
        'style="width:100%;height:auto;display:block;border-radius:12px;">',
        "<defs>"
        '<pattern id="dotGrid" width="22" height="22" patternUnits="userSpaceOnUse">'
        '<circle cx="1" cy="1" r="1" fill="#E2E8F0"/>'
        "</pattern>"
        '<filter id="nodeShadow" x="-25%" y="-25%" width="150%" height="150%">'
        '<feDropShadow dx="0" dy="2" stdDeviation="3" flood-color="#0F172A" flood-opacity="0.18"/>'
        "</filter>"
        "</defs>",
        '<rect width="900" height="420" fill="#FCFDFE"/>',
        '<rect width="900" height="420" fill="url(#dotGrid)"/>',
    ]

    for edge in edges:
        a = node_by_id[edge.source]
        b = node_by_id[edge.target]
        dash = ' stroke-dasharray="6 4"' if edge.severity == "caution" else ""
        parts.append(
            f'<line x1="{a.x:.1f}" y1="{a.y:.1f}" x2="{b.x:.1f}" y2="{b.y:.1f}" '
            f'stroke="{EDGE_COLOR[edge.severity]}" '
            f'stroke-width="{EDGE_WIDTH[edge.severity]}" stroke-opacity="0.9"'
            f'{dash} stroke-linecap="round">'
            f"<title>{html.escape(edge.mechanism)}｜第 {edge.page} 页</title>"
            f"</line>"
        )

    for node in nodes:
        cx, cy = node.x, node.y
        if node.kind == "drug":
            parts.append(
                f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="34" '
                f'fill="{NODE_COLOR["drug"]}" stroke="#FFFFFF" stroke-width="2" '
                'filter="url(#nodeShadow)"/>'
            )
            max_chars, font_size = 8, 10.5
        elif node.kind == "disease":
            parts.append(
                f'<rect x="{cx - 52:.1f}" y="{cy - 21:.1f}" width="104" height="42" '
                f'rx="11" fill="{NODE_COLOR["disease"]}" '
                'stroke="#FFFFFF" stroke-width="2" filter="url(#nodeShadow)"/>'
            )
            max_chars, font_size = 8, 10.5
        else:
            parts.append(
                f'<polygon points="{cx:.1f},{cy - 28:.1f} {cx + 36:.1f},{cy:.1f} '
                f'{cx:.1f},{cy + 28:.1f} {cx - 36:.1f},{cy:.1f}" '
                f'fill="{NODE_COLOR["adr"]}" stroke="#FFFFFF" stroke-width="2" '
                'filter="url(#nodeShadow)"/>'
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
    st.markdown(
        f'<div class="graph-shell">{_svg(nodes, edges)}</div>',
        unsafe_allow_html=True,
    )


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


@st.cache_resource
def get_qa_service() -> QAService:
    """页面与 run_eval.py 使用同一个 QAService 入口。"""
    return QAService("graphrag", fallback=True)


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
      问答走 QAService，与 run_eval.py 的 41 题评测共用同一入口。
    """
    ai_on = llm_client.enabled()
    service = get_qa_service()
    st.markdown(_qa_banner(ai_on), unsafe_allow_html=True)

    def _fill(text: str) -> None:
        st.session_state["qa_input"] = text

    with st.form("qa_form"):
        q_col, ask_col = st.columns([5.2, 1.1])
        with q_col:
            st.text_input(
                "提问",
                key="qa_input",
                placeholder="例如：氨茶碱和克拉霉素能一起用吗？",
                label_visibility="collapsed",
            )
        with ask_col:
            ask = st.form_submit_button(
                "提问", type="primary", use_container_width=True
            )

    _side_section("示例问题", "L / M / G / U")
    ex1, ex2, ex3 = st.columns(3)
    with ex1:
        st.button(
            "G · 西柚汁几类几种",
            use_container_width=True,
            on_click=_fill,
            args=("这份指南中，与西柚汁有相互作用的药物共有几类几种？",),
        )
    with ex2:
        st.button(
            "M · 两药能否联用",
            use_container_width=True,
            on_click=_fill,
            args=("氨茶碱和克拉霉素能一起用吗？",),
        )
    with ex3:
        st.button(
            "U · 库外药物拒答",
            use_container_width=True,
            on_click=_fill,
            args=("替尔泊肽的起始剂量是多少？",),
        )

    if ask:
        question = (st.session_state.get("qa_input") or "").strip()
        if not question:
            st.info("请先输入问题。")
        else:
            with st.spinner("检索图谱并生成回答…"):
                try:
                    answer = service.ask(question, patient)
                    st.session_state["qa_result"] = answer
                    st.session_state["qa_question"] = question
                    st.session_state["qa_context"] = {
                        "case_id": st.session_state.get("case_id", ""),
                        "patient": dict(patient),
                    }
                    st.session_state.pop("qa_feedback", None)
                    st.session_state.pop("qa_feedback_error", None)
                except Exception as exc:  # noqa: BLE001
                    st.session_state.pop("qa_result", None)
                    st.error(f"问答失败：{exc}")

    result = st.session_state.get("qa_result")
    if not result:
        st.caption(
            "四类问题分别考察：L 单点事实 ｜ M 多跳联用 ｜ G 全局统计 ｜ U 库外拒答。"
        )
        return

    backend = str(result.get("backend") or "graphrag")
    backend_class = " warn" if backend == "legacy_fallback" else ""
    tags = [
        f'<span class="tag{backend_class}">后端 {html.escape(QAService.label_for(backend))}</span>',
        f'<span class="tag">路由 {html.escape(str(result["route"]))}</span>',
    ]
    if result.get("degraded"):
        tags.append('<span class="tag warn">规则降级</span>')
    if result.get("refused"):
        tags.append('<span class="tag warn">已拒答</span>')
    if result.get("refs"):
        precision = (result.get("citation_precision") or 0) * 100
        tags.append(
            f'<span class="tag ok">引用 {result["refs"]} 处 · 有效 {precision:.0f}%</span>'
        )
    st.markdown(f'<div class="answer-meta">{"".join(tags)}</div>', unsafe_allow_html=True)

    if backend == "legacy_fallback":
        st.caption("Neo4j 当前不可用：页面与评测均已回退到 CSV 路径。")

    with st.container(border=True):
        st.markdown(result["text"])

    def _save_feedback(rating: str) -> None:
        context = st.session_state.get("qa_context") or {}
        current = st.session_state.get("qa_result")
        if not current:
            return
        try:
            record_feedback(
                question=st.session_state.get("qa_question", ""),
                result=current,
                patient=context.get("patient"),
                rating=rating,
                case_id=context.get("case_id", ""),
            )
            st.session_state["qa_feedback"] = rating
        except Exception as exc:  # noqa: BLE001
            st.session_state["qa_feedback_error"] = str(exc)

    st.markdown(
        '<div class="feedback-hint">这条回答对你有帮助吗？</div>',
        unsafe_allow_html=True,
    )
    current_feedback = st.session_state.get("qa_feedback")
    fb_up, fb_down, _ = st.columns([1.1, 1.25, 4])
    with fb_up:
        st.button(
            "👍 有用",
            key="qa_feedback_up",
            use_container_width=True,
            disabled=bool(current_feedback),
            on_click=_save_feedback,
            args=("up",),
        )
    with fb_down:
        st.button(
            "👎 有问题",
            key="qa_feedback_down",
            use_container_width=True,
            disabled=bool(current_feedback),
            on_click=_save_feedback,
            args=("down",),
        )
    if current_feedback:
        label = "有用" if current_feedback == "up" else "有问题"
        st.caption(f"已记录：{label}。反馈写入 04_eval/feedback.jsonl，定期筛选进评测集。")
    if st.session_state.get("qa_feedback_error"):
        st.error(f"反馈写入失败：{st.session_state['qa_feedback_error']}")


def main() -> None:
    st.set_page_config(
        layout="wide",
        page_title="老年多重用药安全审查 · CDS",
        page_icon="✚",
    )
    _inject_theme()
    st.markdown(_header_html(), unsafe_allow_html=True)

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
        st.markdown(_side_brand(), unsafe_allow_html=True)
        _side_section("患者数字孪生", "载入病例")

        def case_label(pid: str) -> str:
            row = g.patients[pid]
            return f"{pid} · {row['name']}"

        st.selectbox(
            "载入病例",
            options=list(g.patients),
            format_func=case_label,
            key="case_id",
            on_change=_load_case,
            label_visibility="collapsed",
        )

        _side_section("生命体征", "可手动覆盖")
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

        # 先用当前已选药物与合并症算一遍，用于给药物选项加 ⚠
        preview_patient = {
            "age": age,
            "egfr": egfr,
            "sbp": sbp,
            "dbp": dbp,
            "potassium": potassium,
            "diseases": list(_ss_get("disease_ids", [])),
            "drugs": list(_ss_get("drug_ids", [])),
            "sex": sex,
        }
        preview = _review(g, preview_patient)
        warn_ids = _warn_drug_ids(g, preview["absolute"])

        def drug_label(mid: str) -> str:
            row = g.drugs[mid]
            alias = row["alias"].replace("|", "/")
            label = f"{row['name']} · {alias}" if alias else row["name"]
            return ("⚠ " if mid in warn_ids else "") + label

        _side_section("用药清单", "⚠ = 绝对禁忌")
        drugs = st.multiselect(
            "药物",
            options=list(g.drugs),
            format_func=drug_label,
            key="drug_ids",
            label_visibility="collapsed",
        )
        if warn_ids:
            names = "、".join(
                g.dname(mid) for mid in sorted(warn_ids, key=_mid_key)
            )
            st.error(f"⚠ 已触发绝对禁忌的药物：{names}")

        _side_section("合并症", "多选")
        diseases = st.multiselect(
            "疾病",
            options=list(g.diseases),
            format_func=lambda did: g.diseases[did]["name"],
            key="disease_ids",
            label_visibility="collapsed",
        )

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
        st.markdown(
            '<div class="side-summary"><span class="s-dot"></span>'
            f"已选 <b>{len(drugs)}</b> 种药 · <b>{len(diseases)}</b> 种合并症"
            "</div>",
            unsafe_allow_html=True,
        )

    # ---------------- 主区：患者摘要 + 指标卡 + 视图切换 ----------------
    st.markdown(
        _hero_html(g, patient, st.session_state.case_id, result),
        unsafe_allow_html=True,
    )

    card_left, card_mid, card_right = st.columns(3)
    with card_left:
        st.markdown(
            _kpi("绝对禁忌", len(result["absolute"]), "立即停用 / 换药", "red"),
            unsafe_allow_html=True,
        )
    with card_mid:
        st.markdown(
            _kpi("高危", len(result["high"]), "需调整方案", "amber"),
            unsafe_allow_html=True,
        )
    with card_right:
        st.markdown(
            _kpi("慎用", len(result["caution"]), "监测与随访", "slate"),
            unsafe_allow_html=True,
        )

    def _generate_report() -> None:
        st.session_state["show_report"] = True
        st.session_state["view"] = "审查报告"

    action_col, view_col = st.columns([1.15, 2.2])
    with action_col:
        st.button(
            "生成全维用药安全评估",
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
        st.markdown(
            _view_head(
                "Interaction Topology",
                "冲突拓扑",
                "红色为绝对禁忌，悬停边查看机制与页码",
                _legend_html(),
            ),
            unsafe_allow_html=True,
        )
        if not drugs:
            _empty_state(
                "尚未选择药物",
                "从左侧「用药清单」勾选药物，药物、疾病与不良反应之间的冲突会在这里展开。",
            )
        else:
            nodes, edges = _topology_data(g, result, drugs, diseases)
            _render_topology(nodes, edges)
            if not edges:
                st.caption("当前用药组合未发现可绘制的冲突边。")
    elif view == "审查报告":
        st.markdown(
            _view_head(
                "Structured Review",
                "审查报告",
                "七节结构 · 每条结论附证据页码 · 可导出 Markdown",
            ),
            unsafe_allow_html=True,
        )
        if _ss_get("show_report", False):
            report = _report_md(g, result, patient, st.session_state.case_id)
            meta_col, dl_col = st.columns([3.2, 1.1])
            with meta_col:
                st.markdown(
                    '<div class="answer-meta">'
                    '<span class="tag ok">报告已生成</span>'
                    '<span class="tag">七节</span>'
                    '<span class="tag">可回溯</span>'
                    "</div>",
                    unsafe_allow_html=True,
                )
            with dl_col:
                st.download_button(
                    "导出 Markdown",
                    data=report,
                    file_name="用药审查报告.md",
                    mime="text/markdown",
                    use_container_width=True,
                )
            with st.container(border=True):
                st.markdown(report)
            with st.expander("复制报告文本（st.code 兜底）"):
                st.code(report, language="markdown")
        else:
            _empty_state(
                "报告尚未生成",
                "点击上方「生成全维用药安全评估」，按当前患者与用药清单生成七节报告。",
                icon="▤",
            )
    else:
        st.markdown(
            _view_head(
                "GraphRAG Assistant",
                "智能问答",
                "与 41 题评测共用入口 · 提问 → 路由 → 检索 → 生成 → 引用校验",
            ),
            unsafe_allow_html=True,
        )
        _render_qa(g, patient)

    st.markdown(
        '<div class="app-foot">'
        "<span>数据来源：02_data/*.csv · 49 页虚构指南 · 8 例跨科室病例</span>"
        "<span>仅供教学演示，不得用于任何真实临床决策</span>"
        "</div>",
        unsafe_allow_html=True,
    )


if __name__ == "__main__":
    main()
