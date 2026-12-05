#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
kg_client.py — P7.1 Neo4j 查询层

只做图查询，不做自然语言处理。
所有查询参数化（$param），不拼接 Cypher。

用法：
    python kg_client.py        # 先对账，再跑五条样例查询
"""
from __future__ import annotations

import csv
import os
import re
import sys
from pathlib import Path
from typing import Any

from neo4j import GraphDatabase
from neo4j.exceptions import AuthError, ServiceUnavailable, SessionExpired

PROJECT_ROOT = Path(__file__).resolve().parent
DATA_DIR = PROJECT_ROOT / "02_data"
GUIDE_FILE = DATA_DIR / "老年多重用药安全审查指南_v1.md"
DEFAULT_ENV = PROJECT_ROOT / ".env"


class KGError(RuntimeError):
    """查询层异常基类。"""


class KGUnavailable(KGError):
    """Neo4j 连不上，或 .env 配置不完整。"""


class KGSchemaError(KGError):
    """图谱计数与 02_data 基线不一致。"""


def _load_env(path: Path) -> None:
    """极简 .env 读取，不引入额外依赖；已存在的环境变量优先。"""
    if not path.exists():
        return
    for raw in path.read_text(encoding="utf-8-sig").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip().strip('"').strip("'")
        os.environ.setdefault(key, value)


def _unavailable_message(uri: str, exc: Exception | None = None) -> str:
    detail = f"\n原始错误：{exc}" if exc else ""
    return (
        f"无法连接 Neo4j（{uri}）。请确认：\n"
        "  1. Neo4j 5.11+ 已启动（Windows：bin\\neo4j.bat console）\n"
        "  2. 已导入 schema 与 seed：\n"
        "       bin\\cypher-shell.bat -u neo4j -p <password> -f 03_kg/schema.cypher\n"
        "       bin\\cypher-shell.bat -u neo4j -p <password> -f 03_kg/seed.cypher\n"
        "  3. 项目根目录 .env 中 NEO4J_URI / NEO4J_USER / NEO4J_PASSWORD 正确"
        + detail
    )


class KGClient:
    def __init__(
        self,
        uri: str | None = None,
        user: str | None = None,
        password: str | None = None,
        database: str | None = None,
        env_path: str | Path | None = None,
    ) -> None:
        _load_env(Path(env_path) if env_path is not None else DEFAULT_ENV)
        self.uri = uri or os.getenv("NEO4J_URI", "bolt://localhost:7687")
        self.user = user or os.getenv("NEO4J_USER", "neo4j")
        self.password = password or os.getenv("NEO4J_PASSWORD", "")
        self.database = database or os.getenv("NEO4J_DATABASE", "neo4j")

        if not self.password:
            raise KGUnavailable(_unavailable_message(self.uri))

        try:
            self.driver = GraphDatabase.driver(
                self.uri, auth=(self.user, self.password), connection_timeout=5.0
            )
            self.driver.verify_connectivity()
        except Exception as exc:  # noqa: BLE001 - 统一转成可读异常
            raise KGUnavailable(_unavailable_message(self.uri, exc)) from exc

    def close(self) -> None:
        self.driver.close()

    # ------------------------------------------------------------------
    # 基础查询
    # ------------------------------------------------------------------
    def _run(
        self, cypher: str, params: dict[str, Any] | None = None, timeout: float = 10.0
    ) -> list[dict[str, Any]]:
        try:
            with self.driver.session(database=self.database) as session:
                with session.begin_transaction(timeout=timeout) as tx:
                    result = tx.run(cypher, params or {})
                    rows = [record.data() for record in result]
                    tx.commit()
            return rows
        except (ServiceUnavailable, SessionExpired, AuthError) as exc:
            raise KGUnavailable(_unavailable_message(self.uri, exc)) from exc

    def _one(
        self, cypher: str, params: dict[str, Any] | None = None
    ) -> dict[str, Any]:
        rows = self._run(cypher, params)
        return rows[0] if rows else {}

    @staticmethod
    def _page(value: Any, label: str = "") -> int:
        try:
            page = int(value or 0)
        except (TypeError, ValueError):
            page = 0
        if page <= 0:
            print(f"[WARN] {label or '查询结果'} 的 page 缺失或非正数，按 0 处理", file=sys.stderr)
        return page

    # ------------------------------------------------------------------
    # 先对账，再干活
    # ------------------------------------------------------------------
    def verify_schema(self) -> dict[str, tuple[int, int]]:
        checks: list[tuple[str, str, int]] = [
            ("药物节点", "MATCH (d:Drug) RETURN count(d) AS n", 31),
            ("疾病节点", "MATCH (s:Disease) RETURN count(s) AS n", 12),
            ("ADR 节点", "MATCH (a:ADR) RETURN count(a) AS n", 16),
            ("状态节点", "MATCH (c:Condition) RETURN count(c) AS n", 3),
            ("食物节点", "MATCH (f:Food) RETURN count(f) AS n", 6),
            ("病例节点", "MATCH (p:Patient) RETURN count(p) AS n", 8),
            ("肾功能分期", "MATCH (r:RenalStage) RETURN count(r) AS n", 4),
            (
                "相互作用（去反向）",
                "MATCH ()-[r:INTERACTS_WITH]->() WHERE r.id IS NOT NULL "
                "RETURN count(r) AS n",
                27,
            ),
            (
                "其中绝对禁忌",
                "MATCH ()-[r:INTERACTS_WITH]->() "
                "WHERE r.id IS NOT NULL AND r.level='absolute' RETURN count(r) AS n",
                6,
            ),
            (
                "药病关系总边数",
                "MATCH ()-[r]->() WHERE type(r) IN "
                "['CONTRAINDICATED_IN','CAUTION_IN','WORSENS','CAUSES'] "
                "RETURN count(r) AS n",
                39,
            ),
            (
                "其中 CONTRAINDICATED_IN",
                "MATCH ()-[r:CONTRAINDICATED_IN]->() RETURN count(r) AS n",
                11,
            ),
            (
                "其中 CAUTION_IN",
                "MATCH ()-[r:CAUTION_IN]->() RETURN count(r) AS n",
                7,
            ),
            ("其中 WORSENS", "MATCH ()-[r:WORSENS]->() RETURN count(r) AS n", 14),
            ("其中 CAUSES", "MATCH ()-[r:CAUSES]->() RETURN count(r) AS n", 7),
            (
                "药病绝对禁忌条目",
                "MATCH ()-[r:CONTRAINDICATED_IN {level:'absolute'}]->() "
                "RETURN count(DISTINCT r.t_id) AS n",
                9,
            ),
            (
                "食物相互作用",
                "MATCH ()-[r:INTERACTS_WITH_FOOD]->() RETURN count(r) AS n",
                15,
            ),
            ("肾功能规则", "MATCH ()-[r:RENAL_ADJUST]->() RETURN count(r) AS n", 32),
            ("治疗关系", "MATCH ()-[r:TREATS]->() RETURN count(r) AS n", 30),
            (
                "替代关系",
                "MATCH ()-[r:ALTERNATIVE_TO]->() RETURN count(r) AS n",
                5,
            ),
        ]

        results: dict[str, tuple[int, int]] = {}
        mismatches: list[str] = []
        for label, cypher, expected in checks:
            row = self._one(cypher)
            actual = int(row.get("n", -1))
            results[label] = (actual, expected)
            if actual != expected:
                mismatches.append(f"{label}: 实际 {actual} / 期望 {expected}")

        if mismatches:
            print("图谱计数与 02_data 基线不一致：", file=sys.stderr)
            for item in mismatches:
                print(f"  [FAIL] {item}", file=sys.stderr)
            raise KGSchemaError("；".join(mismatches))
        return results

    # ------------------------------------------------------------------
    # 3.1 药对
    # ------------------------------------------------------------------
    def drug_pair(self, a: str, b: str) -> dict[str, Any] | None:
        rows = self._run(
            """
            MATCH (a:Drug {id:$a})-[r:INTERACTS_WITH]-(b:Drug {id:$b})
            WHERE r.id IS NOT NULL
            RETURN r.id AS id, r.level AS level, r.mechanism AS mechanism,
                   r.consequence AS consequence, r.page AS page
            LIMIT 1
            """,
            {"a": a, "b": b},
        )
        if not rows:
            return None
        row = dict(rows[0])
        row["page"] = self._page(row.get("page"), f"drug_pair({a},{b})")
        return row

    # ------------------------------------------------------------------
    # 3.2 药 → 疾病/ADR
    # ------------------------------------------------------------------
    def drug_disease(
        self, drug_ids: list[str], disease_ids: list[str]
    ) -> list[dict[str, Any]]:
        if not drug_ids or not disease_ids:
            return []
        rows = self._run(
            """
            MATCH (d:Drug)-[r:CONTRAINDICATED_IN|WORSENS|CAUTION_IN]->(s)
            WHERE d.id IN $drugs AND s.id IN $diseases
            RETURN d.id AS drug_id, d.name AS drug_name,
                   s.id AS target_id, s.name AS target_name,
                   type(r) AS rel, r.level AS level, r.threshold AS threshold,
                   r.t_id AS t_id, r.mechanism AS mechanism, r.page AS page
            ORDER BY d.id, s.id
            """,
            {"drugs": list(drug_ids), "diseases": list(disease_ids)},
        )
        for row in rows:
            row["page"] = self._page(row.get("page"), "drug_disease")
        return rows

    # ------------------------------------------------------------------
    # 3.3 双药汇聚
    # ------------------------------------------------------------------
    def convergence(self, drug_ids: list[str]) -> list[dict[str, Any]]:
        if len(drug_ids) < 2:
            return []
        rows = self._run(
            """
            MATCH (a:Drug)-[:WORSENS|CAUSES]->(x:ADR)<-[:WORSENS|CAUSES]-(b:Drug)
            WHERE a.id IN $ids AND b.id IN $ids AND a.id < b.id
            RETURN x.id AS adr_id, x.name AS adr, x.severity AS severity,
                   collect(DISTINCT a.name) + collect(DISTINCT b.name) AS drugs,
                   min(a.page) AS page
            ORDER BY page, adr
            """,
            {"ids": list(drug_ids)},
        )
        for row in rows:
            row["page"] = self._page(row.get("page"), "convergence")
            row["drugs"] = sorted(row.get("drugs") or [])
        return rows

    # ------------------------------------------------------------------
    # 3.4 肾功能规则
    # ------------------------------------------------------------------
    def renal_rules(self, drug_ids: list[str], stage: str) -> list[dict[str, Any]]:
        if not drug_ids:
            return []
        rows = self._run(
            """
            MATCH (d:Drug)-[r:RENAL_ADJUST]->(s:RenalStage {id:$stage})
            WHERE d.id IN $drugs
            RETURN d.id AS drug_id, d.name AS drug, r.action AS action,
                   r.instruction AS instruction, r.page AS page
            ORDER BY d.id
            """,
            {"drugs": list(drug_ids), "stage": stage},
        )
        for row in rows:
            row["page"] = self._page(row.get("page"), "renal_rules")
        return rows

    # ------------------------------------------------------------------
    # 3.5 固定聚合
    # ------------------------------------------------------------------
    def aggregate(self, topic: str) -> dict[str, Any]:
        topic = topic.strip()
        if topic == "grapefruit":
            row = self._one(
                """
                MATCH (d:Drug)-[r:INTERACTS_WITH_FOOD]->(:Food {id:'F1'})
                RETURN count(DISTINCT d) AS items,
                       count(DISTINCT r.grapefruit_group) AS classes,
                       collect(DISTINCT d.name) AS drugs
                """
            )
            drugs = sorted(row.get("drugs") or [])
            items = int(row.get("items", 0))
            classes = int(row.get("classes", 0))
            return {
                "value": f"{classes} 类 {items} 种",
                "items": items,
                "classes": classes,
                "drugs": drugs,
                "detail": "、".join(drugs),
                "source": "graph",
            }

        if topic == "ckd_g4_forbidden":
            return self._drug_list(
                """
                MATCH (d:Drug)-[r:RENAL_ADJUST]->(:RenalStage {id:'G4'})
                WHERE r.action='forbidden'
                RETURN collect(DISTINCT d.name) AS drugs
                """
            )

        if topic == "ckd_g4_adjust":
            return self._drug_list(
                """
                MATCH (d:Drug)-[r:RENAL_ADJUST]->(:RenalStage {id:'G4'})
                WHERE r.action IN ['reduce','half','increase']
                RETURN collect(DISTINCT d.name) AS drugs
                """
            )

        if topic == "clarithromycin":
            return self._drug_list(
                """
                MATCH (:Drug {id:'M26'})-[r:INTERACTS_WITH]-(o:Drug)
                WHERE r.level='absolute' AND r.id IS NOT NULL
                RETURN collect(DISTINCT o.name) AS drugs
                """
            )

        scalar_queries = {
            "x_pairs": (
                "MATCH ()-[r:INTERACTS_WITH {level:'absolute'}]->() "
                "WHERE r.id IS NOT NULL RETURN count(r) AS n",
                6,
            ),
            "t_items": (
                "MATCH ()-[r:CONTRAINDICATED_IN {level:'absolute'}]->() "
                "RETURN count(DISTINCT r.t_id) AS n",
                9,
            ),
            "qt_drugs": ("MATCH (d:Drug {qt_risk:1}) RETURN count(d) AS n", 4),
            "high_k_drugs": (
                "MATCH (d:Drug {high_k_risk:1}) RETURN count(d) AS n",
                4,
            ),
            "beers75": ("MATCH (d:Drug {beers75:1}) RETURN count(d) AS n", 6),
            "renal_drugs": (
                "MATCH (d:Drug)-[:RENAL_ADJUST]->() RETURN count(DISTINCT d) AS n",
                8,
            ),
        }
        if topic in scalar_queries:
            cypher, expected = scalar_queries[topic]
            value = int(self._one(cypher).get("n", 0))
            return {
                "value": value,
                "expected": expected,
                "detail": "",
                "source": "graph",
            }

        if topic == "counts":
            drugs = int(self._one("MATCH (d:Drug) RETURN count(d) AS n").get("n", 0))
            diseases = int(
                self._one("MATCH (s:Disease) RETURN count(s) AS n").get("n", 0)
            )
            return {
                "value": {"药物": drugs, "疾病": diseases},
                "detail": f"药物 {drugs} / 疾病 {diseases}",
                "source": "graph",
            }

        if topic == "alternatives":
            rows = list(csv.DictReader(
                (DATA_DIR / "alternatives.csv").open(encoding="utf-8-sig", newline="")
            ))
            concrete = sum(1 for r in rows if r["to_drug"] not in ("", "NA"))
            return {
                "value": len(rows),
                "detail": f"{len(rows)} 条；其中 {concrete} 条指向具体药物，"
                f"{len(rows) - concrete} 条为范围外或非药物方案",
                "source": "csv",
            }

        if topic == "tdm":
            rows = list(csv.DictReader(
                (DATA_DIR / "drugs.csv").open(encoding="utf-8-sig", newline="")
            ))
            names = {"华法林", "地高辛", "氨茶碱"}
            found = sorted(r["name"] for r in rows if r["name"] in names)
            return {
                "value": len(found),
                "detail": "、".join(found),
                "source": "csv",
            }

        raise ValueError(f"未知聚合主题：{topic}")

    def _drug_list(self, cypher: str) -> dict[str, Any]:
        row = self._one(cypher)
        drugs = sorted(str(name) for name in (row.get("drugs") or []))
        return {
            "value": len(drugs),
            "drugs": drugs,
            "detail": "、".join(drugs),
            "source": "graph",
        }

    # ------------------------------------------------------------------
    # 3.6 图 → 文回填
    # ------------------------------------------------------------------
    def chunks_by_page(self, pages: list[int] | None = None) -> list[dict[str, Any]]:
        text = GUIDE_FILE.read_text(encoding="utf-8-sig")
        markers = list(re.finditer(r"〔P\.(\d+)〕", text))
        chunks: list[dict[str, Any]] = []

        for index, marker in enumerate(markers):
            page = int(marker.group(1))
            start = marker.end()
            end = markers[index + 1].start() if index + 1 < len(markers) else len(text)
            body = text[start:end].strip()

            # 第一页把章标题带上；其余页的正文在标记之后，不能前移
            if page == 1:
                prefix = text[: marker.start()]
                heading = ""
                for line in reversed(prefix.splitlines()):
                    if line.startswith("#"):
                        heading = line.strip()
                        break
                if heading:
                    body = f"{heading}\n\n{body}"

            chunks.append({"page": page, "text": body})

        if pages:
            wanted = {int(p) for p in pages}
            chunks = [chunk for chunk in chunks if chunk["page"] in wanted]
        return chunks


# ----------------------------------------------------------------------
# 自检
# ----------------------------------------------------------------------
def _main() -> int:
    try:
        kg = KGClient()
    except KGUnavailable as exc:
        print(exc, file=sys.stderr)
        return 1

    try:
        counts = kg.verify_schema()
        print(
            "[OK] Drug {0} / Disease {1} / ADR {2} / Condition {3} / "
            "Food {4} / Patient {5} / RenalStage {6}".format(
                counts["药物节点"][0],
                counts["疾病节点"][0],
                counts["ADR 节点"][0],
                counts["状态节点"][0],
                counts["食物节点"][0],
                counts["病例节点"][0],
                counts["肾功能分期"][0],
            )
        )
        print(
            f"[OK] INTERACTS_WITH {counts['相互作用（去反向）'][0]}"
            f"（absolute {counts['其中绝对禁忌'][0]}，反向已排除）"
        )
        print(
            f"[OK] 药病关系 {counts['药病关系总边数'][0]} = "
            f"禁忌 {counts['其中 CONTRAINDICATED_IN'][0]} + "
            f"慎用 {counts['其中 CAUTION_IN'][0]} + "
            f"加重 {counts['其中 WORSENS'][0]} + "
            f"导致 {counts['其中 CAUSES'][0]}；"
            f"绝对禁忌 t_id {counts['药病绝对禁忌条目'][0]}"
        )
        print(
            f"[OK] FOOD {counts['食物相互作用'][0]} / "
            f"RENAL {counts['肾功能规则'][0]} / "
            f"TREATS {counts['治疗关系'][0]} / "
            f"ALTERNATIVE_TO {counts['替代关系'][0]}"
        )

        pair = kg.drug_pair("M23", "M26")
        assert pair is not None, "drug_pair(M23,M26) 返回空"
        assert pair["id"] == "X3", pair
        assert pair["level"] == "absolute", pair
        assert pair["page"] == 28, pair
        print(f"[OK] drug_pair(M23,M26) = {pair['id']} {pair['level']} P.{pair['page']}")

        conv = kg.convergence(["M23", "M22"])
        assert any(row["adr"] == "心律失常" for row in conv), conv
        print("[OK] convergence(M23,M22) = 心律失常")

        grape = kg.aggregate("grapefruit")
        assert grape["items"] == 7 and grape["classes"] == 6, grape
        print(f"[OK] grapefruit = {grape['items']} items / {grape['classes']} classes")

        g4 = kg.aggregate("ckd_g4_forbidden")
        assert g4["value"] == 5, g4
        print(f"[OK] ckd_g4_forbidden = {g4['value']} 种")

        return 0
    finally:
        kg.close()


if __name__ == "__main__":
    sys.exit(_main())
