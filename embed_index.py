#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
embed_index.py — P7.2 切块、嵌入、向量检索、混合检索

只负责召回，不做生成、不做临床判断。
存储优先 Neo4j 向量索引（5.11+），失败时降级为 chunks.npz + 内存 cosine。

用法：
    python embed_index.py
"""
from __future__ import annotations

import json
import math
import os
import re
import sys
import time
from pathlib import Path
from typing import Any

import numpy as np
import requests

import retriever
from data_layer import Graph
from kg_client import KGClient, KGUnavailable, _load_env

PROJECT_ROOT = Path(__file__).resolve().parent
DATA_DIR = PROJECT_ROOT / "02_data"
GUIDE_FILE = DATA_DIR / "老年多重用药安全审查指南_v1.md"
EVAL_FILE = PROJECT_ROOT / "04_eval" / "eval_set.jsonl"
NPZ_FILE = PROJECT_ROOT / "chunks.npz"

_load_env(PROJECT_ROOT / ".env")

EMBED_PROVIDER = os.getenv("EMBED_PROVIDER", "local").strip().lower()
EMBED_MODEL = os.getenv("EMBED_MODEL", "BAAI/bge-small-zh-v1.5").strip()
EMBED_MODEL_PATH = os.getenv("EMBED_MODEL_PATH", "").strip()
EMBED_DIM = int(os.getenv("EMBED_DIM", "512"))
VECTOR_INDEX = os.getenv("VECTOR_INDEX", "chunk_emb").strip()
CHUNK_SIZE = 300
CHUNK_OVERLAP = 60

PAGE_RE = re.compile(r"〔P\.(\d+)〕")
PAGE_NUM_RE = re.compile(r"P\.(\d+)")


def _norm(text: str) -> str:
    return re.sub(r"\s+", "", text or "")


# ----------------------------------------------------------------------
# 一、切块
# ----------------------------------------------------------------------
def _page_texts() -> dict[int, str]:
    text = GUIDE_FILE.read_text(encoding="utf-8-sig")
    markers = list(PAGE_RE.finditer(text))
    pages = [int(m.group(1)) for m in markers]

    if pages != list(range(1, 50)):
        raise ValueError(f"页标记不是 1..49 连续：{pages}")

    result: dict[int, str] = {}
    for index, marker in enumerate(markers):
        page = int(marker.group(1))
        start = marker.end()
        end = markers[index + 1].start() if index + 1 < len(markers) else len(text)
        body = text[start:end].strip()

        if page == 1:
            prefix = text[: marker.start()]
            heading = ""
            for line in reversed(prefix.splitlines()):
                if line.startswith("#"):
                    heading = line.strip()
                    break
            if heading:
                body = f"{heading}\n\n{body}"
        result[page] = body
    return result


def _split_text(text: str, target: int = CHUNK_SIZE, overlap: int = CHUNK_OVERLAP) -> list[str]:
    text = text.strip()
    if not text:
        return []
    if len(text) <= target:
        return [text]

    chunks: list[str] = []
    start = 0
    while start < len(text):
        end = min(start + target, len(text))
        if end < len(text):
            window = text[start:end]
            cut = max(
                window.rfind("。"),
                window.rfind("；"),
                window.rfind("\n"),
            )
            if cut >= int(target * 0.55):
                end = start + cut + 1

        chunk = text[start:end].strip()
        if chunk:
            chunks.append(chunk)
        if end >= len(text):
            break
        next_start = end - overlap
        if next_start <= start:
            next_start = start + 1
        start = next_start
    return chunks


def _page_parts(page_text: str) -> list[str]:
    """表格整块保留；正文按目标长度切，带 overlap。"""
    lines = page_text.splitlines()
    blocks: list[tuple[str, str]] = []  # (kind, text)
    text_buf: list[str] = []
    table_buf: list[str] = []

    def flush_text() -> None:
        if text_buf:
            block = "\n".join(text_buf).strip()
            if block:
                blocks.append(("text", block))
            text_buf.clear()

    def flush_table() -> None:
        if table_buf:
            block = "\n".join(table_buf).strip()
            if block:
                blocks.append(("table", block))
            table_buf.clear()

    for line in lines:
        if line.strip().startswith("|"):
            flush_text()
            table_buf.append(line)
        else:
            flush_table()
            text_buf.append(line)
    flush_text()
    flush_table()

    parts: list[str] = []
    for kind, block in blocks:
        if kind == "table":
            parts.append(block)
        else:
            parts.extend(_split_text(block))
    return parts


def chunk_guide() -> list[dict[str, Any]]:
    pages = _page_texts()
    chunks: list[dict[str, Any]] = []
    for page in sorted(pages):
        for index, text in enumerate(_page_parts(pages[page])):
            chunks.append(
                {
                    "id": f"P{page}-{index:02d}",
                    "page": page,
                    "text": text,
                }
            )
    return chunks


# ----------------------------------------------------------------------
# 二、嵌入
# ----------------------------------------------------------------------
class Embedder:
    def __init__(self) -> None:
        self.provider = EMBED_PROVIDER
        self.model_name = EMBED_MODEL
        self.model_path = EMBED_MODEL_PATH
        self.dim = EMBED_DIM
        self._local_model = None

    def _get_local_model(self):
        if self._local_model is None:
            from sentence_transformers import SentenceTransformer

            target = self.model_path or self.model_name
            self._local_model = SentenceTransformer(target)
            getter = getattr(self._local_model, "get_embedding_dimension", None)
            actual = (
                getter()
                if getter is not None
                else self._local_model.get_sentence_embedding_dimension()
            )
            if actual != self.dim:
                raise ValueError(
                    f"维度不匹配：模型输出 {actual}，配置 EMBED_DIM={self.dim}"
                )
        return self._local_model

    def _embed_batch(self, batch: list[str]) -> list[list[float]]:
        if self.provider == "local":
            model = self._get_local_model()
            vectors = model.encode(
                batch,
                batch_size=32,
                normalize_embeddings=True,
                show_progress_bar=False,
            )
            return [list(map(float, vector)) for vector in vectors]

        if self.provider == "ollama":
            base = os.getenv("LLM_BASE_URL", "http://localhost:11434").rstrip("/")
            if base.endswith("/v1"):
                base = base[:-3]
            response = requests.post(
                f"{base}/api/embed",
                json={"model": self.model_name, "input": batch},
                timeout=180,
            )
            if response.status_code == 404:
                vectors = []
                for text in batch:
                    old = requests.post(
                        f"{base}/api/embeddings",
                        json={"model": self.model_name, "prompt": text},
                        timeout=180,
                    )
                    old.raise_for_status()
                    vectors.append(old.json()["embedding"])
                return vectors
            response.raise_for_status()
            return response.json()["embeddings"]

        if self.provider == "openai":
            base = os.getenv("LLM_BASE_URL", "https://api.openai.com/v1").rstrip("/")
            key = os.getenv("LLM_API_KEY", "")
            response = requests.post(
                f"{base}/embeddings",
                headers={"Authorization": f"Bearer {key}"},
                json={"model": self.model_name, "input": batch},
                timeout=180,
            )
            response.raise_for_status()
            data = sorted(response.json()["data"], key=lambda item: item["index"])
            return [item["embedding"] for item in data]

        raise ValueError(f"未知 EMBED_PROVIDER：{self.provider}")

    def embed(self, texts: list[str], batch_size: int = 32) -> list[list[float] | None]:
        results: list[list[float] | None] = [None] * len(texts)
        for start in range(0, len(texts), batch_size):
            batch = texts[start : start + batch_size]
            for attempt in range(3):
                try:
                    vectors = self._embed_batch(batch)
                    if len(vectors) != len(batch):
                        raise RuntimeError(
                            f"批量返回数量不符：{len(vectors)} != {len(batch)}"
                        )
                    results[start : start + len(batch)] = vectors
                    break
                except Exception as exc:  # noqa: BLE001
                    if attempt == 2:
                        print(
                            f"[WARN] 第 {start // batch_size + 1} 批嵌入失败，跳过：{exc}",
                            file=sys.stderr,
                        )
                    else:
                        time.sleep(0.8)
        return results

    def dimension_check(self) -> int:
        vectors = self.embed(["维度自检"])
        vector = next((item for item in vectors if item), None)
        if vector is None:
            raise RuntimeError("维度自检失败：嵌入服务没有返回向量")
        if len(vector) != self.dim:
            raise ValueError(
                f"维度不匹配：模型输出 {len(vector)}，配置 EMBED_DIM={self.dim}"
            )
        return len(vector)


# ----------------------------------------------------------------------
# 三/四、存储与检索
# ----------------------------------------------------------------------
class VectorIndex:
    def __init__(self, kg: KGClient | None = None, force_npz: bool = False) -> None:
        self.embedder = Embedder()
        self.index_name = VECTOR_INDEX
        self.kg = kg
        self.backend = "none"
        self._npz: dict[str, Any] | None = None
        if not force_npz:
            try:
                if self.kg is None:
                    self.kg = KGClient()
            except KGUnavailable as exc:
                print(f"[WARN] Neo4j 不可用，降级 chunks.npz：{exc}", file=sys.stderr)
                self.kg = None
        else:
            self.kg = None

    # ---------- NPZ ----------
    def _load_npz(self) -> dict[str, Any] | None:
        if self._npz is not None:
            return self._npz
        if not NPZ_FILE.exists():
            return None
        data = np.load(NPZ_FILE, allow_pickle=True)
        self._npz = {
            "ids": list(data["ids"]),
            "pages": [int(page) for page in data["pages"]],
            "texts": list(data["texts"]),
            "matrix": data["matrix"],
            "model": str(data["model"][0]),
            "dim": int(data["dim"][0]),
        }
        return self._npz

    def _save_npz(self, rows: list[dict[str, Any]]) -> None:
        np.savez_compressed(
            NPZ_FILE,
            ids=np.array([row["id"] for row in rows]),
            pages=np.array([row["page"] for row in rows], dtype=np.int32),
            texts=np.array([row["text"] for row in rows], dtype=object),
            matrix=np.array([row["embedding"] for row in rows], dtype=np.float32),
            model=np.array([rows[0]["model"]] if rows else [self.embedder.model_name]),
            dim=np.array([rows[0]["dim"]] if rows else [self.embedder.dim]),
        )
        self._npz = None

    # ---------- health ----------
    def health(self) -> dict[str, Any]:
        if self.kg is not None:
            try:
                row = self.kg._one("MATCH (c:Chunk) RETURN count(c) AS n")
                count = int(row.get("n", 0))
                if count > 0:
                    sample = self.kg._one(
                        "MATCH (c:Chunk) RETURN c.model AS model, c.dim AS dim LIMIT 1"
                    )
                    return {
                        "chunks": count,
                        "dim": int(sample.get("dim") or self.embedder.dim),
                        "model": sample.get("model") or self.embedder.model_name,
                    }
            except Exception:
                pass

        data = self._load_npz()
        if data is not None:
            return {
                "chunks": len(data["ids"]),
                "dim": data["dim"],
                "model": data["model"],
            }
        return {"chunks": 0, "dim": self.embedder.dim, "model": self.embedder.model_name}

    # ---------- Neo4j ----------
    def _build_neo4j(self, rows: list[dict[str, Any]], force: bool) -> int:
        if self.kg is None:
            raise RuntimeError("Neo4j 未连接")
        if not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", self.index_name):
            raise ValueError(f"非法向量索引名：{self.index_name}")

        with self.kg.driver.session(database=self.kg.database) as session:
            if force:
                session.run("MATCH (c:Chunk) DETACH DELETE c").consume()
                session.run(f"DROP INDEX {self.index_name} IF EXISTS").consume()

            ddl = (
                f"CREATE VECTOR INDEX {self.index_name} IF NOT EXISTS "
                "FOR (c:Chunk) ON c.embedding "
                "OPTIONS {indexConfig: {"
                f"`vector.dimensions`: {int(self.embedder.dim)}, "
                "`vector.similarity_function`: 'cosine'}}"
            )
            session.run(ddl).consume()

        for start in range(0, len(rows), 100):
            batch = rows[start : start + 100]
            self.kg._run(
                """
                UNWIND $rows AS row
                MERGE (c:Chunk {id: row.id})
                SET c.page = row.page, c.text = row.text,
                    c.model = row.model, c.dim = row.dim,
                    c.embedding = row.embedding
                """,
                {"rows": batch},
                timeout=60.0,
            )

        ids = [row["id"] for row in rows]
        self.kg._run(
            "MATCH (c:Chunk) WHERE NOT c.id IN $ids DETACH DELETE c",
            {"ids": ids},
            timeout=30.0,
        )
        with self.kg.driver.session(database=self.kg.database) as session:
            session.run("CALL db.awaitIndexes(60)").consume()

        count = int(self.kg._one("MATCH (c:Chunk) RETURN count(c) AS n").get("n", 0))
        if count != len(rows):
            raise RuntimeError(f"Chunk 写入条数不符：{count} != {len(rows)}")
        self.backend = "neo4j"
        return count

    # ---------- build ----------
    def build(self, force: bool = False) -> dict[str, Any]:
        chunks = chunk_guide()
        current = self.health()
        if (
            not force
            and current["chunks"] == len(chunks)
            and current["dim"] == self.embedder.dim
            and current["model"] == self.embedder.model_name
        ):
            print(f"[SKIP] 已存在 {current['chunks']} 块，build 幂等")
            return current

        print(f"[INFO] 切块 {len(chunks)}（目标 {CHUNK_SIZE}/{CHUNK_OVERLAP}）")
        self.embedder.dimension_check()

        vectors = self.embedder.embed([chunk["text"] for chunk in chunks])
        rows: list[dict[str, Any]] = []
        for chunk, vector in zip(chunks, vectors):
            if vector is None:
                continue
            rows.append(
                {
                    "id": chunk["id"],
                    "page": chunk["page"],
                    "text": chunk["text"],
                    "model": self.embedder.model_name,
                    "dim": self.embedder.dim,
                    "embedding": vector,
                }
            )

        if not rows:
            raise RuntimeError("没有任何块成功嵌入")

        written = 0
        if self.kg is not None:
            try:
                written = self._build_neo4j(rows, force=force)
                print(f"[OK] Neo4j 向量索引 {self.index_name} 写入 {written} 条")
            except Exception as exc:
                print(f"[WARN] Neo4j 向量索引失败，降级 chunks.npz：{exc}", file=sys.stderr)
                self.kg = None

        if self.kg is None:
            self._save_npz(rows)
            self.backend = "npz"
            written = len(rows)
            print(f"[OK] chunks.npz 写入 {written} 条")

        print(
            f"[OK] chunks={len(chunks)} dim={self.embedder.dim} "
            f"written={written} backend={self.backend}"
        )
        return self.health()

    # ---------- search ----------
    def search(self, query: str, k: int = 8) -> list[dict[str, Any]]:
        k = min(max(int(k), 1), 20)
        vectors = self.embedder.embed([query])
        vector = vectors[0] if vectors else None
        if vector is None:
            raise RuntimeError("查询嵌入失败")

        hits: list[dict[str, Any]] = []
        if self.kg is not None:
            try:
                fetch_k = min(60, max(k * 4, k))
                cypher = (
                    f"CALL db.index.vector.queryNodes('{self.index_name}', $k, $vec) "
                    "YIELD node, score "
                    "RETURN node.page AS page, node.text AS text, score AS score "
                    "ORDER BY score DESC"
                )
                rows = self.kg._run(
                    cypher, {"k": fetch_k, "vec": vector}, timeout=30.0
                )
                hits = [
                    {
                        "page": int(row["page"]),
                        "text": row["text"],
                        "score": float(row["score"]),
                    }
                    for row in rows
                ]
            except Exception as exc:
                print(f"[WARN] Neo4j 向量查询失败，尝试 npz：{exc}", file=sys.stderr)

        if not hits:
            data = self._load_npz()
            if data is None:
                raise RuntimeError("没有可用的向量索引")
            matrix = data["matrix"]
            query_vec = np.asarray(vector, dtype=np.float32)
            scores = matrix @ query_vec
            order = np.argsort(-scores)[: min(60, len(scores))]
            hits = [
                {
                    "page": data["pages"][index],
                    "text": data["texts"][index],
                    "score": float(scores[index]),
                }
                for index in order
            ]

        deduped: list[dict[str, Any]] = []
        seen_pages: set[int] = set()
        for hit in hits:
            page = int(hit["page"])
            if page in seen_pages:
                continue
            seen_pages.add(page)
            deduped.append(hit)
            if len(deduped) >= k:
                break

        top = deduped[0]["score"] if deduped else 0.0
        print(
            f"Q={query[:32]} | hits={len(deduped)} | "
            f"pages={[hit['page'] for hit in deduped]} | top={top:.3f}"
        )
        return deduped


# ----------------------------------------------------------------------
# 五、混合检索
# ----------------------------------------------------------------------
def hybrid(
    question: str, kg: KGClient | None, idx: VectorIndex, k: int = 8
) -> dict[str, Any]:
    g = Graph()
    alias_index = retriever.build_index(g)
    entities = retriever.link(g, question, alias_index)
    drug_ids = [eid for eid, kind, _ in entities if kind == "drug"]
    disease_ids = [eid for eid, kind, _ in entities if kind == "disease"]
    condition_ids = [eid for eid, kind, _ in entities if kind == "condition"]

    if kg is None:
        kg = idx.kg

    graph_result: dict[str, Any] = {
        "pairs": [],
        "drug_disease": [],
        "convergence": [],
        "renal": [],
    }
    if kg is not None:
        for i, left in enumerate(drug_ids):
            for right in drug_ids[i + 1 :]:
                row = kg.drug_pair(left, right)
                if row:
                    graph_result["pairs"].append(row)
        graph_result["drug_disease"] = kg.drug_disease(
            drug_ids, disease_ids + condition_ids
        )
        graph_result["convergence"] = kg.convergence(drug_ids)
        stage_match = re.search(
            r"(?<![A-Za-z0-9])(G[1-5][ab]?)(?![A-Za-z0-9])", question
        )
        if stage_match:
            graph_result["renal"] = kg.renal_rules(drug_ids, stage_match.group(1))

    chunks = idx.search(question, k=k)

    aliases: set[str] = set()
    for mid, row in g.drugs.items():
        aliases.add(_norm(row["name"]))
        aliases.update(_norm(a) for a in (row.get("alias") or "").split("|") if a)
        aliases.update(_norm(a) for a in retriever.EXTRA_ALIAS.get(mid, []))
    for row in list(g.diseases.values()) + list(g.conditions.values()) + list(g.adrs.values()):
        aliases.add(_norm(row["name"]))
    aliases = {alias for alias in aliases if len(alias) >= 2}

    boosted: list[dict[str, Any]] = []
    for chunk in chunks:
        text = _norm(chunk["text"])
        contains = any(alias in text for alias in aliases)
        if contains:
            chunk = dict(chunk)
            chunk["score"] = round(chunk["score"] + 0.05, 4)
        if contains or not aliases:
            boosted.append(chunk)

    if boosted:
        chunks = boosted
    chunks.sort(key=lambda item: -item["score"])
    return {"graph": graph_result, "chunks": chunks}


# ----------------------------------------------------------------------
# 六、自检
# ----------------------------------------------------------------------
def _sample_questions(limit_each: int = 5) -> list[dict[str, Any]]:
    items = []
    with EVAL_FILE.open(encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if not line:
                continue
            item = json.loads(line)
            pages = [int(p) for p in PAGE_NUM_RE.findall(item.get("evidence", ""))]
            if item.get("type") in ("G", "M") and pages:
                item["_gold_pages"] = sorted(set(pages))
                items.append(item)

    selected = []
    for kind in ("G", "M"):
        selected.extend([item for item in items if item["type"] == kind][:limit_each])
    return selected


def _main() -> int:
    try:
        chunks = chunk_guide()
    except Exception as exc:
        print(f"[FAIL] 切块失败：{exc}")
        return 1

    print(f"[OK] 页标记 1..49 连续；切块 {len(chunks)} 条")
    covered = {chunk["page"] for chunk in chunks}
    if covered != set(range(1, 50)):
        print(f"[FAIL] 入库页不完整：缺 {sorted(set(range(1, 50)) - covered)}")
        return 1
    if not 120 <= len(chunks) <= 180:
        print(f"[FAIL] 块数 {len(chunks)} 不在 120–180，需要调整切块参数")
        return 1

    idx = VectorIndex()
    try:
        idx.build()
    except Exception as exc:
        print(f"[FAIL] build 失败：{exc}")
        return 1

    health = idx.health()
    print(f"[OK] health = {health}")
    if health["chunks"] != len(chunks):
        print(f"[FAIL] health.chunks {health['chunks']} != 切块数 {len(chunks)}")
        return 1

    samples = _sample_questions()
    if not samples:
        print("[FAIL] 没有可抽样的 G/M 题")
        return 1

    hits = 0
    for item in samples:
        results = idx.search(item["question"], k=8)
        pages = [hit["page"] for hit in results]
        gold = item["_gold_pages"]
        matched = bool(set(pages) & set(gold))
        hits += 1 if matched else 0
        print(
            f"{item['id']} gold={gold} hits={pages} -> "
            f"{'HIT' if matched else 'MISS'}"
        )
    recall = hits / len(samples)
    print(f"RECALL@8 = {recall:.2f}（{hits}/{len(samples)}）")
    if recall < 0.8:
        print("[FAIL] recall@8 < 0.80，先修检索再往下走")
        return 1

    before = idx.health()["chunks"]
    idx.build()
    after = idx.health()["chunks"]
    print(f"[OK] 幂等：build 前 {before} / build 后 {after}")
    return 0 if before == after else 1


if __name__ == "__main__":
    sys.exit(_main())
