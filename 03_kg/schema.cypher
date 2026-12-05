// ============================================================
// GraphRAG 临床决策支持 — Neo4j 图模型
// 文档：GR-2026-CDS-001《老年多重用药安全审查指南与病例记录》
// 用法：neo4j-client -f schema.cypher，再执行 seed.cypher
// ============================================================

// ---------- 1. 唯一性约束 ----------
CREATE CONSTRAINT drug_id IF NOT EXISTS FOR (n:Drug) REQUIRE n.id IS UNIQUE;
CREATE CONSTRAINT disease_id IF NOT EXISTS FOR (n:Disease) REQUIRE n.id IS UNIQUE;
CREATE CONSTRAINT adr_id IF NOT EXISTS FOR (n:ADR) REQUIRE n.id IS UNIQUE;
CREATE CONSTRAINT condition_id IF NOT EXISTS FOR (n:Condition) REQUIRE n.id IS UNIQUE;
CREATE CONSTRAINT food_id IF NOT EXISTS FOR (n:Food) REQUIRE n.id IS UNIQUE;
CREATE CONSTRAINT patient_id IF NOT EXISTS FOR (n:Patient) REQUIRE n.id IS UNIQUE;
CREATE CONSTRAINT guideline_id IF NOT EXISTS FOR (n:Guideline) REQUIRE n.id IS UNIQUE;

// ---------- 2. 检索索引 ----------
CREATE INDEX drug_name IF NOT EXISTS FOR (n:Drug) ON (n.name);
CREATE INDEX drug_alias IF NOT EXISTS FOR (n:Drug) ON (n.alias);
CREATE INDEX disease_name IF NOT EXISTS FOR (n:Disease) ON (n.name);
CREATE INDEX adr_name IF NOT EXISTS FOR (n:ADR) ON (n.name);

// ---------- 3. 节点模型说明 ----------
// (:Drug      {id,name,alias,drug_class,dose,metabolism,qt_risk,high_k_risk,beers75,page,section})
// (:Disease   {id,name,abbr,category,page})
// (:ADR       {id,name,category,severity})
// (:Condition {id,name,criterion,page})           // 高龄≥75、CrCl<15、高钾血症
// (:Food      {id,name,example,page})
// (:Patient   {id,name,age,sex,egfr,event,page})
// (:Guideline {id,title,version,total_pages})

// ---------- 4. 关系模型 ----------
// (Drug)-[:TREATS {line,page}]->(Disease)                     治疗
// (Drug)-[:CONTRAINDICATED_IN {t_id,level,threshold,mechanism,evidence,page}]->(Disease|Condition)  绝对/相对禁忌
// (Drug)-[:WORSENS {mechanism,page}]->(Disease|ADR)           加重
// (Drug)-[:CAUSES {mechanism,page}]->(ADR)                    导致
// (Drug)-[:INTERACTS_WITH {id,level,mechanism,consequence,evidence,page}]->(Drug)   相互作用（双向）
// (Drug)-[:INTERACTS_WITH_FOOD {level,mechanism,consequence,page}]->(Food)
// (Drug)-[:ALTERNATIVE_TO {condition,reason,page}]->(Drug)    替代（有向）
// (Patient)-[:HAS_DISEASE]->(Disease)
// (Patient)-[:TAKES]->(Drug)
// (Guideline)-[:CONTAINS]->(Drug|Disease)

// ---------- 5. 核心查询：多跳冲突检测（示例） ----------
// 5.1 三跳：患者用药 A 加重疾病 D，而 D 又禁用患者正在用的药 B
// MATCH (p:Patient {id:'C1'})-[:TAKES]->(a:Drug)
// MATCH (a)-[:WORSENS]->(d)<-[:CONTRAINDICATED_IN]-(b:Drug)
// MATCH (p)-[:TAKES]->(b)
// RETURN p.name, a.name, d.name, b.name;

// 5.2 双药汇聚：两种药共同加重同一 ADR（"交汇点"推理）
// MATCH (p:Patient {id:'C1'})-[:TAKES]->(a:Drug)
// MATCH (p)-[:TAKES]->(b:Drug)
// MATCH (a)-[:WORSENS|CAUSES]->(x:ADR)<-[:WORSENS|CAUSES]-(b)
// RETURN a.name, b.name, x.name, x.severity;

// 5.3 全局聚合：西柚汁涉及几类几种
// MATCH (d:Drug)-[r:INTERACTS_WITH_FOOD]->(:Food {id:'F1'})
// RETURN count(d) AS 种数, count(DISTINCT r.grapefruit_group) AS 类数;

// 5.4 全局聚合：克拉霉素与几种药绝对禁忌
// MATCH (m:Drug {id:'M26'})-[r:INTERACTS_WITH {level:'absolute'}]-(o:Drug)
// RETURN count(DISTINCT o) AS 数量, collect(DISTINCT o.name) AS 药名;
