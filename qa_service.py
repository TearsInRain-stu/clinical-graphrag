#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""qa_service.py — 用户问答与 41 题评测的统一入口。

    QAService("graphrag").ask(question, patient)
    QAService("vector_only").ask(question)

正常情况下走 P7 的 Pipeline：Neo4j + 向量混合检索。
如果 graphrag 初始化失败（例如 Neo4j 未启动），可选回退到 P5/P6 的
CSV 图谱路径；回退会写入结果字段 backend=legacy_fallback，页面和评测
都会显示实际后端，避免把回退结果当成 P7 分数。
"""
from __future__ import annotations

from typing import Any

BACKEND_LABELS = {
    "uninitialized": "自动选择",
    "graphrag": "Neo4j + 向量",
    "vector_only": "向量检索",
    "graph_only": "Neo4j 图谱",
    "legacy_fallback": "CSV 回退",
}


class QAService:
    """一个统一 ask() 接口，屏蔽底层使用哪条检索链路。"""

    def __init__(
        self,
        system: str = "graphrag",
        fallback: bool = True,
        graph: Any = None,
    ) -> None:
        self.system = system
        self.allow_fallback = fallback
        self._graph = graph
        self._engine: Any = None
        self._backend: str | None = None
        self.error: str | None = None

    # ------------------------------------------------------------------
    # 初始化与状态
    # ------------------------------------------------------------------
    def prepare(self) -> "QAService":
        """首次调用时再连接 Neo4j/加载模型，避免拖慢页面启动。"""
        if self._backend is not None:
            return self

        try:
            from pipeline import Pipeline

            self._engine = Pipeline(self.system)
            self._backend = self.system
            return self
        except Exception as exc:  # noqa: BLE001
            if self.system != "graphrag" or not self.allow_fallback:
                raise
            from data_layer import Graph

            self._graph = self._graph or Graph()
            self._backend = "legacy_fallback"
            self.error = f"{type(exc).__name__}: {exc}"
            return self

    @property
    def backend(self) -> str:
        return self._backend or "uninitialized"

    @property
    def backend_label(self) -> str:
        return self.label_for(self.backend)

    @staticmethod
    def label_for(backend: str) -> str:
        return BACKEND_LABELS.get(backend, backend)

    def status(self) -> dict[str, Any]:
        return {
            "system": self.system,
            "backend": self.backend,
            "backend_label": self.backend_label,
            "fallback": self.backend == "legacy_fallback",
            "error": self.error,
        }

    # ------------------------------------------------------------------
    # 主入口
    # ------------------------------------------------------------------
    def ask(
        self,
        question: str,
        patient: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        self.prepare()

        if self._backend == "legacy_fallback":
            from answer import ask as legacy_ask

            result = legacy_ask(self._graph, question, patient)
        else:
            result = self._engine.ask(question, patient)

        result = dict(result)
        result.setdefault("backend", self._backend)
        result.setdefault("refused", False)
        return result


if __name__ == "__main__":
    service = QAService("graphrag", fallback=True).prepare()
    print(service.status())
    demo = service.ask("氨茶碱和克拉霉素能一起用吗？")
    print(
        f"backend={demo['backend']} route={demo['route']} "
        f"refs={demo['refs']} degraded={demo['degraded']}"
    )
    print(demo["text"][:300])
