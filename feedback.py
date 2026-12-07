#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""feedback.py — 问答反馈落盘与评测集回流辅助。

用法：
    python feedback.py --stats
    python feedback.py --list-down
    python feedback.py --export-review

落盘文件：04_eval/feedback.jsonl（默认已被 .gitignore 排除）。
导出的待审查文件：04_eval/feedback_review.jsonl。
"""
from __future__ import annotations

import argparse
import json
import os
import threading
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent
DEFAULT_PATH = ROOT / "04_eval" / "feedback.jsonl"
DEFAULT_REVIEW_PATH = ROOT / "04_eval" / "feedback_review.jsonl"
_LOCK = threading.Lock()


def feedback_path(path: str | Path | None = None) -> Path:
    if path is not None:
        return Path(path)
    return Path(os.getenv("FEEDBACK_PATH") or DEFAULT_PATH)


def record_feedback(
    question: str,
    result: dict[str, Any],
    patient: dict[str, Any] | None,
    rating: str,
    case_id: str = "",
    path: str | Path | None = None,
) -> dict[str, Any]:
    """追加一条反馈；返回写入的记录（不含任何密钥）。"""
    if rating not in ("up", "down"):
        raise ValueError("rating 必须是 up 或 down")
    if not question:
        raise ValueError("question 不能为空")

    patient = patient or {}
    record = {
        "schema_version": 1,
        "feedback_id": uuid.uuid4().hex[:12],
        "ts": datetime.now(timezone.utc).isoformat(),
        "rating": rating,
        "case_id": case_id,
        "question": question,
        "answer": result.get("text", ""),
        "route": result.get("route"),
        "refs": result.get("refs"),
        "citation_precision": result.get("citation_precision"),
        "backend": result.get("backend"),
        "degraded": bool(result.get("degraded")),
        "refused": bool(result.get("refused")),
        "model": os.getenv("LLM_MODEL", ""),
        "patient": {
            key: patient.get(key)
            for key in (
                "age", "sex", "egfr", "sbp", "dbp",
                "potassium", "diseases", "drugs",
            )
        },
    }

    target = feedback_path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    line = json.dumps(record, ensure_ascii=False)
    with _LOCK:
        with target.open("a", encoding="utf-8") as fh:
            fh.write(line + "\n")
    return record


def load_feedback(path: str | Path | None = None) -> list[dict[str, Any]]:
    target = feedback_path(path)
    if not target.exists():
        return []
    rows: list[dict[str, Any]] = []
    for line in target.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            rows.append(json.loads(line))
        except json.JSONDecodeError:
            continue
    return rows


def export_review(
    path: str | Path | None = None,
    out: str | Path | None = None,
) -> Path:
    """导出 down 反馈作为人工审查队列；不自动伪造 gold answer。"""
    rows = load_feedback(path)
    down = [row for row in rows if row.get("rating") == "down"]

    # 同一问题只保留最后一条，避免重复审题。
    latest: dict[str, dict[str, Any]] = {}
    for row in down:
        latest[row.get("question", "")] = row
    review = list(latest.values())
    for row in review:
        row["status"] = "needs_gold"
        row["note"] = "人工补 gold_answer / key_points 后，再写入 eval_set.jsonl"

    target = Path(out) if out else DEFAULT_REVIEW_PATH
    target.parent.mkdir(parents=True, exist_ok=True)
    with target.open("w", encoding="utf-8") as fh:
        for row in review:
            fh.write(json.dumps(row, ensure_ascii=False) + "\n")
    return target


def _print_stats(rows: list[dict[str, Any]]) -> None:
    up = sum(1 for row in rows if row.get("rating") == "up")
    down = sum(1 for row in rows if row.get("rating") == "down")
    print(f"feedback={len(rows)} up={up} down={down}")


def _print_down(rows: list[dict[str, Any]]) -> None:
    for row in rows:
        if row.get("rating") != "down":
            continue
        print(
            f"{row.get('feedback_id')} {row.get('ts')} "
            f"route={row.get('route')} backend={row.get('backend')} "
            f"refs={row.get('refs')}"
        )
        print(f"  Q: {row.get('question')}")
        print(f"  A: {(row.get('answer') or '')[:180].replace(chr(10), ' ')}")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--path", default=None, help="feedback JSONL 路径")
    parser.add_argument("--stats", action="store_true")
    parser.add_argument("--list-down", action="store_true")
    parser.add_argument("--export-review", action="store_true")
    args = parser.parse_args()

    rows = load_feedback(args.path)
    if args.stats:
        _print_stats(rows)
    if args.list_down:
        _print_down(rows)
    if args.export_review:
        target = export_review(args.path)
        print(f"[OK] review -> {target}")
    if not (args.stats or args.list_down or args.export_review):
        parser.print_help()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
