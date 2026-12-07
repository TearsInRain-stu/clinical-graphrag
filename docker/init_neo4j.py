#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""容器启动时等待 Neo4j，并导入 schema.cypher / seed.cypher。

schema 使用 IF NOT EXISTS，seed 使用 MERGE，因此重复执行是幂等的。
"""
from __future__ import annotations

import os
import sys
import time
from pathlib import Path

from neo4j import GraphDatabase

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "03_kg"


def split_statements(text: str) -> list[str]:
    """按分号切 Cypher，跳过 // 注释，并保护字符串里的分号。"""
    statements: list[str] = []
    buf: list[str] = []
    i = 0
    quote = None
    escaped = False
    line_comment = False

    while i < len(text):
        ch = text[i]
        if line_comment:
            if ch == "\n":
                line_comment = False
                buf.append(ch)
            i += 1
            continue
        if quote:
            buf.append(ch)
            if escaped:
                escaped = False
            elif ch == "\\":
                escaped = True
            elif ch == quote:
                quote = None
            i += 1
            continue
        if ch in ("'", '"', "`"):
            quote = ch
            buf.append(ch)
            i += 1
            continue
        if ch == "/" and i + 1 < len(text) and text[i + 1] == "/":
            line_comment = True
            i += 2
            continue
        if ch == ";":
            statement = "".join(buf).strip()
            if statement:
                statements.append(statement)
            buf = []
            i += 1
            continue
        buf.append(ch)
        i += 1

    tail = "".join(buf).strip()
    if tail:
        statements.append(tail)
    return statements


def connect_with_retry(uri: str, user: str, password: str, database: str):
    last_error: Exception | None = None
    for attempt in range(1, 61):
        driver = GraphDatabase.driver(uri, auth=(user, password))
        try:
            driver.verify_connectivity()
            with driver.session(database=database) as session:
                session.run("RETURN 1").consume()
            return driver
        except Exception as exc:  # noqa: BLE001
            last_error = exc
            driver.close()
            print(f"[wait] Neo4j 未就绪，重试 {attempt}/60：{exc}", flush=True)
            time.sleep(2)
    raise RuntimeError(f"Neo4j 连接失败：{last_error}")


def main() -> int:
    uri = os.getenv("NEO4J_URI", "bolt://neo4j:7687")
    user = os.getenv("NEO4J_USER", "neo4j")
    password = os.getenv("NEO4J_PASSWORD", "")
    database = os.getenv("NEO4J_DATABASE", "neo4j")
    if not password:
        print("[FAIL] 缺少 NEO4J_PASSWORD")
        return 1

    print(f"[INFO] 连接 {uri} / db={database}", flush=True)
    driver = connect_with_retry(uri, user, password, database)
    try:
        with driver.session(database=database) as session:
            for filename in ("schema.cypher", "seed.cypher"):
                path = DATA / filename
                statements = split_statements(path.read_text(encoding="utf-8-sig"))
                print(f"[INFO] {filename}: {len(statements)} statements", flush=True)
                for index, statement in enumerate(statements, 1):
                    try:
                        session.run(statement).consume()
                    except Exception as exc:  # noqa: BLE001
                        print(f"[FAIL] {filename} #{index}: {statement[:300]}")
                        print(exc)
                        return 1
                    if index % 50 == 0:
                        print(f"  {index}/{len(statements)}", flush=True)

            counts = session.run(
                "MATCH (n) WITH count(n) AS nodes "
                "MATCH ()-[r]->() RETURN nodes, count(r) AS rels"
            ).single()
            print(
                f"[OK] import complete: nodes={counts['nodes']} rels={counts['rels']}",
                flush=True,
            )
    finally:
        driver.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
