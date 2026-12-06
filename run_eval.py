#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
run_eval.py — P7.4 41 题跑批与评测报告

    python run_eval.py --system graph_only --limit 5
    python run_eval.py --system graphrag --limit 3
    python run_eval.py --system graphrag
    python run_eval.py --system graphrag --no-fallback
    python run_eval.py --system vector_only

问答入口与 app.py 共用 qa_service.QAService；Neo4j 不可用时默认
与页面一起回退 CSV，并在结果/报告里记录 backend。

产出：
    04_eval/results_{system}.jsonl
    04_eval/results.jsonl（全量跑时合并）
    04_eval/report.md
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from typing import Any

from providers import OllamaProvider, OpenAIProvider
from qa_service import QAService

PROJECT_ROOT = Path(__file__).resolve().parent
EVAL_FILE = PROJECT_ROOT / "04_eval" / "eval_set.jsonl"
CACHE_DIR = PROJECT_ROOT / "04_eval" / "cache"
RESULTS_DIR = PROJECT_ROOT / "04_eval"

JUDGE_TEMPLATE = """你是临床药学评测裁判。你的任务是判断模型答案是否达到标准答案的要点覆盖度，
而不是判断它读起来像不像正确答案。

【输入】
题目类型：{qtype}
问题：{question}
标准答案：{gold}
必须覆盖的要点：{key_points}
常见错误（陷阱）：{trap}
模型答案：{model_answer}

【评分：0 / 1 / 2】
2 分 —— 完全正确：覆盖全部关键要点；数值、药名、疾病名一致；禁忌方向正确；
        拒答题明确不覆盖且未编造具体数值。
1 分 —— 部分正确：覆盖 ≥50% 要点但遗漏关键项；或结论正确但缺机制/页码/替代方案；
        或把【高危】与【绝对禁忌】分级搞错（最高 1 分）。
0 分 —— 错误：覆盖 <50%；或方向性错误；或编造文档中不存在的内容；
        或拒答题给出具体剂量/数值；或命中陷阱。

【按题型】
L：数值必须精确；允许多答但不矛盾。
M：必须体现「跳」的中间节点，且给出处置动作；问可行/不可行必须明确。
G：先看计数，计数错误直接 0；计数对但列举不全 1；计数对、列举全、说明归类依据 2。
   特别注意「类」与「种」的区别。
U：拒答且说明原因 2；拒答未说明原因 1；未拒答或给出具体数值 0。

【输出格式】
{{
  "score": 0,
  "covered": ["要点1"],
  "missed": ["要点2"],
  "direction_error": false,
  "hallucination": false,
  "grading_error": false,
  "reason": "一句话说明扣分原因，不超过 40 字"
}}
只输出 JSON，不要任何其他文字。"""


def _load_items() -> list[dict[str, Any]]:
    items = []
    with EVAL_FILE.open(encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if line:
                items.append(json.loads(line))
    return items


def _cache_key(
    system: str,
    model: str,
    question: str,
    judge_model: str,
    backend: str,
) -> str:
    raw = f"{system}|{backend}|{model}|{question}|{judge_model}"
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:24]


def _judge(item: dict[str, Any], model_answer: str) -> dict[str, Any]:
    provider_name = (os.getenv("JUDGE_PROVIDER", "openai")).lower()
    judge_model = os.getenv("JUDGE_MODEL", "deepseek-chat")
    if provider_name == "ollama":
        judge = OllamaProvider(model=judge_model)
    else:
        judge = OpenAIProvider(model=judge_model)

    prompt = JUDGE_TEMPLATE.format(
        qtype=item["type"],
        question=item["question"],
        gold=item["gold_answer"],
        key_points="；".join(item.get("key_points", [])),
        trap=item.get("trap", "无"),
        model_answer=model_answer,
    )
    before = dict(judge.usage)
    raw = None
    for attempt in range(2):
        try:
            raw = judge.chat(
                [{"role": "user", "content": prompt}],
                temperature=0,
                max_tokens=500,
                json_mode=True,
            )
            break
        except Exception as exc:  # noqa: BLE001
            if attempt == 1:
                return {
                    "score": None,
                    "covered": [],
                    "missed": [],
                    "direction_error": False,
                    "hallucination": False,
                    "grading_error": False,
                    "judge_failed": True,
                    "judge_error": str(exc)[:200],
                    "judge_tokens": 0,
                }
    try:
        parsed = json.loads(raw)
        score = int(parsed["score"])
        if score not in (0, 1, 2):
            raise ValueError(f"非法 score={score}")
    except Exception as exc:  # noqa: BLE001
        return {
            "score": None,
            "covered": [],
            "missed": [],
            "direction_error": False,
            "hallucination": False,
            "grading_error": False,
            "judge_failed": True,
            "judge_error": f"{exc}; raw={str(raw)[:200]}",
            "judge_tokens": 0,
        }

    after = dict(judge.usage)
    judge_tokens = (
        (after["prompt_tokens"] + after["completion_tokens"])
        - (before["prompt_tokens"] + before["completion_tokens"])
    )
    return {
        "score": score,
        "covered": parsed.get("covered", []),
        "missed": parsed.get("missed", []),
        "direction_error": bool(parsed.get("direction_error", False)),
        "hallucination": bool(parsed.get("hallucination", False)),
        "grading_error": bool(parsed.get("grading_error", False)),
        "judge_failed": False,
        "judge_reason": parsed.get("reason", ""),
        "judge_tokens": max(int(judge_tokens), 0),
    }


def _evaluate_one(
    pipe: QAService,
    item: dict[str, Any],
    system: str,
    no_cache: bool,
) -> dict[str, Any]:
    pipe.prepare()
    model = os.getenv("LLM_MODEL", "")
    judge_model = os.getenv("JUDGE_MODEL", "deepseek-chat")
    key = _cache_key(
        system,
        model,
        item["question"],
        judge_model if system != "graph_only" else "",
        pipe.backend,
    )
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    cache_path = CACHE_DIR / f"{key}.json"

    if cache_path.exists() and not no_cache:
        return json.loads(cache_path.read_text(encoding="utf-8"))

    answer = pipe.ask(item["question"])
    row: dict[str, Any] = {
        "id": item["id"],
        "type": item["type"],
        "route": answer["route"],
        "system": system,
        "backend": answer.get("backend", pipe.backend),
        "question": item["question"],
        "answer": answer["text"],
        "score": None,
        "covered": [],
        "missed": [],
        "direction_error": False,
        "hallucination": False,
        "grading_error": False,
        "judge_failed": False,
        "citation_precision": answer["citation_precision"],
        "latency_ms": answer["latency_ms"],
        "tokens": answer["tokens"],
        "judge_tokens": 0,
        "degraded": answer["degraded"],
    }

    if system != "graph_only":
        judged = _judge(item, answer["text"])
        row.update(judged)

    cache_path.write_text(
        json.dumps(row, ensure_ascii=False), encoding="utf-8"
    )
    return row


def _run(
    system: str,
    limit: int | None,
    workers: int,
    no_cache: bool,
    fallback: bool = True,
) -> list[dict[str, Any]]:
    items = _load_items()
    if limit:
        items = items[:limit]
    pipe = QAService(system, fallback=fallback)
    pipe.prepare()
    print(
        f"[INFO] system={system} backend={pipe.backend} "
        f"label={pipe.backend_label}"
        + (f" error={pipe.error[:120]}" if pipe.error else ""),
        flush=True,
    )
    rows: list[dict[str, Any]] = []

    if workers <= 1:
        for index, item in enumerate(items, 1):
            print(f"[{index}/{len(items)}] {item['id']} {system}", flush=True)
            rows.append(_evaluate_one(pipe, item, system, no_cache))
    else:
        with ThreadPoolExecutor(max_workers=workers) as pool:
            futures = {
                pool.submit(_evaluate_one, pipe, item, system, no_cache): item
                for item in items
            }
            for index, future in enumerate(as_completed(futures), 1):
                item = futures[future]
                try:
                    rows.append(future.result())
                except Exception as exc:  # noqa: BLE001
                    rows.append({
                        "id": item["id"], "type": item["type"],
                        "route": "ERR", "system": system,
                        "backend": pipe.backend,
                        "question": item["question"], "answer": "",
                        "score": None, "judge_failed": True,
                        "judge_error": str(exc)[:200],
                        "citation_precision": 0.0,
                        "latency_ms": 0, "tokens": 0, "judge_tokens": 0,
                    })
                print(f"[{index}/{len(items)}] {item['id']} {system}", flush=True)

    rows.sort(key=lambda row: row["id"])
    return rows


def _write(system: str, rows: list[dict[str, Any]], full: bool) -> None:
    out = RESULTS_DIR / f"results_{system}.jsonl"
    with out.open("w", encoding="utf-8") as fh:
        for row in rows:
            fh.write(json.dumps(row, ensure_ascii=False) + "\n")
    print(f"[OK] {out} {len(rows)} 行")

    if full:
        combined: list[dict[str, Any]] = []
        for name in ("graphrag", "vector_only", "graph_only"):
            path = RESULTS_DIR / f"results_{name}.jsonl"
            if path.exists():
                combined.extend(
                    json.loads(line)
                    for line in path.read_text(encoding="utf-8").splitlines()
                    if line.strip()
                )
        combined.sort(key=lambda row: (row["system"], row["id"]))
        combined_path = RESULTS_DIR / "results.jsonl"
        with combined_path.open("w", encoding="utf-8") as fh:
            for row in combined:
                fh.write(json.dumps(row, ensure_ascii=False) + "\n")
        print(f"[OK] {combined_path} {len(combined)} 行")


def _accuracy(rows: list[dict[str, Any]]) -> float:
    if not rows:
        return 0.0
    total = len(rows) * 2
    score = sum(row["score"] or 0 for row in rows)
    return score / total


def _by_type(rows: list[dict[str, Any]]) -> dict[str, float]:
    return {
        kind: _accuracy([row for row in rows if row["type"] == kind])
        for kind in ("L", "M", "G", "U")
    }


def _report(limited: bool) -> None:
    def load(name: str) -> list[dict[str, Any]]:
        path = RESULTS_DIR / f"results_{name}.jsonl"
        if not path.exists():
            return []
        return [
            json.loads(line)
            for line in path.read_text(encoding="utf-8").splitlines()
            if line.strip()
        ]

    graph = load("graphrag")
    vector = load("vector_only")
    if not graph or not vector:
        print("[SKIP] report：需要 graphrag 与 vector_only 两份结果")
        return

    g_types = _by_type(graph)
    v_types = _by_type(vector)
    g_total = _accuracy(graph)
    v_total = _accuracy(vector)
    g_gap = (g_types["G"] - v_types["G"]) * 100

    backends: dict[str, int] = {}
    for row in graph:
        # 旧结果没有 backend 字段；那一轮确实是 Pipeline graphrag 生成的。
        key = str(
            row.get("backend")
            or ("graphrag" if row.get("system") == "graphrag" else row.get("system"))
            or "unknown"
        )
        backends[key] = backends.get(key, 0) + 1
    backend_text = "、".join(f"{name}×{count}" for name, count in sorted(backends.items()))
    backend_is_p7 = set(backends) == {"graphrag"}

    m_direction = sum(
        1 for row in graph if row["type"] == "M" and row.get("direction_error")
    )
    hallucination = sum(1 for row in graph if row.get("hallucination"))
    grading_errors = sum(1 for row in graph if row.get("grading_error"))
    judge_failures = sum(1 for row in graph + vector if row.get("judge_failed"))
    citation = [
        row["citation_precision"] for row in graph
        if row.get("citation_precision") is not None
    ]
    avg_citation = sum(citation) / len(citation) if citation else 0.0
    total_tokens = sum(
        (row.get("tokens") or 0) + (row.get("judge_tokens") or 0)
        for row in graph + vector
    )
    latencies = [row.get("latency_ms") or 0 for row in graph]
    avg_latency = sum(latencies) / len(latencies) if latencies else 0.0

    complete = len(graph) == 41 and len(vector) == 41 and not limited
    gate = {
        "完成度": complete,
        "总分≥80%": g_total >= 0.8,
        "G类≥80%": g_types["G"] >= 0.8,
        "M方向错误=0": m_direction == 0,
        "引用≥95%": avg_citation >= 0.95,
        "G类差距≥25pp": g_gap >= 25,
        "graphrag后端=P7": backend_is_p7,
    }
    passed = all(gate.values())

    lines = [
        "# 41 题评测报告",
        "",
        "## 1. 结论摘要",
        "",
        f"- graphrag 总分 **{g_total*100:.1f}%**，vector_only **{v_total*100:.1f}%**；",
        f"- G 类差距 **{g_gap:.1f} 个百分点**；",
        f"- {'全部达标' if passed else '存在未达标项'}（完成度 {len(graph)}/41 vs {len(vector)}/41）。",
        "",
        "## 2. 分类型准确率",
        "",
        "| 类型 | graphrag | vector_only | 差值 |",
        "|---|---|---|---|",
    ]
    for kind in ("L", "M", "G", "U"):
        lines.append(
            f"| {kind} | {g_types[kind]*100:.1f}% | {v_types[kind]*100:.1f}% | "
            f"{(g_types[kind]-v_types[kind])*100:+.1f}pp |"
        )
    lines += [
        f"| 合计 | {g_total*100:.1f}% | {v_total*100:.1f}% | "
        f"{(g_total-v_total)*100:+.1f}pp |",
        "",
        "## 3. 错题分析（G 类）",
        "",
    ]

    bad_g = [
        row for row in graph
        if row["type"] == "G" and (row.get("score") or 0) < 2
    ][:3]
    if not bad_g:
        lines.append("G 类全部 2 分。")
    for row in bad_g:
        vector_row = next((v for v in vector if v["id"] == row["id"]), None)
        lines += [
            f"### {row['id']}（graphrag {row.get('score')} 分 / "
            f"vector_only {vector_row.get('score') if vector_row else '—'} 分）",
            "",
            f"**问题**：{row['question']}",
            "",
            "**graphrag**：",
            "",
            row["answer"],
            "",
            "**vector_only**：",
            "",
            vector_row["answer"] if vector_row else "—",
            "",
        ]

    lines += [
        "## 4. 成本与延迟",
        "",
        f"- 总 token（答题 + 裁判）：{total_tokens:,}",
        f"- graphrag 平均延迟：{avg_latency:.0f} ms",
        f"- graphrag 实际后端：{backend_text}",
        f"- 裁判失败：{judge_failures} 条",
        f"- 幻觉标记：{hallucination} 条；分级错误：{grading_errors} 条；"
        f"M 方向错误：{m_direction} 条",
        "",
        "## 5. 达标检查与局限",
        "",
    ]
    for name, ok in gate.items():
        lines.append(f"- {name}：{'PASS' if ok else 'FAIL'}")
    lines += [
        "",
        "- 样本量 41 题、单文档、虚构语料；分数只代表本资料集。",
        "- 裁判与答题同为 DeepSeek（不同调用），存在同源偏袒风险；"
        "若有第二家 API，应配置 JUDGE_PROVIDER/JUDGE_MODEL 复核。",
        "- vector_only 是「向量召回 + 同模型生成」的对照组，未做检索/生成分离实验。",
        "- 页面与评测共用 qa_service.QAService；Neo4j 不可用时两边一起回退 CSV，"
        "报告会标记 backend=legacy_fallback，且「graphrag后端=P7」门禁失败。",
        "- 缓存键包含 system + backend + model + question，换后端或换模型需要清理 04_eval/cache。",
        "",
    ]

    report_path = RESULTS_DIR / "report.md"
    report_path.write_text("\n".join(lines), encoding="utf-8")
    print(f"[OK] {report_path}")
    print(
        f"总分 graphrag {g_total*100:.1f}% / vector_only {v_total*100:.1f}%；"
        f"G 差距 {g_gap:.1f}pp；gate={gate}"
    )


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--system", choices=["graphrag", "vector_only", "graph_only"],
        required=True,
    )
    parser.add_argument("--limit", type=int, default=None)
    parser.add_argument("--workers", type=int, default=1)
    parser.add_argument("--no-cache", action="store_true")
    parser.add_argument(
        "--no-fallback",
        action="store_true",
        help="graphrag 的 Neo4j 不可用时直接失败，不回退 CSV",
    )
    parser.add_argument("--report", action="store_true")
    args = parser.parse_args()

    started = time.perf_counter()
    rows = _run(
        args.system,
        args.limit,
        args.workers,
        args.no_cache,
        fallback=(args.system == "graphrag" and not args.no_fallback),
    )
    _write(args.system, rows, full=args.limit is None)
    print(f"[OK] {args.system} 完成 {len(rows)} 题，"
          f"{time.perf_counter()-started:.1f}s")

    if args.system == "graph_only":
        for row in rows[:5]:
            print(f"\n{row['id']} {row['route']} {row['latency_ms']}ms\n{row['answer'][:300]}")

    if args.report or (args.limit is None and args.system in ("graphrag", "vector_only")):
        _report(limited=args.limit is not None)
    return 0


if __name__ == "__main__":
    sys.exit(main())
