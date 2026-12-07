# GraphRAG 临床决策支持工作台

> 虚构临床语料 + 知识图谱 + **检索生成闭环** + 41 题评测集。
> 不填 API key 时以「规则引擎 + 图谱检索」运行；填入后走完整的
> `问题 → 意图路由 → 子图检索 → 上下文组装 → 生成 → 引用校验`。

---

## 产品逻辑 7 步

> 技术之前先讲清楚产品。这 7 步也是面试 / 答辩时的讲解顺序。

| # | 步骤 | 本项目的回答 |
|---|---|---|
| 1 | 用户 | 老年科医生、临床药师；先服务药师，付费方是医院 / 科室 |
| 2 | 问题 | 跨科室用药清单不完整、警示太泛、证据不可追溯；不是“缺知识” |
| 3 | 方案 | 合并用药清单 → 规则 + GraphRAG → 风险分级 + 证据链 + 可追问 |
| 4 | 取舍 | 规则负责可复现结论；图负责关系/计数；LLM 只负责解释；保留人工确认，证据不足拒答 |
| 5 | 验证 | 41 题离线评测：GraphRAG 91.5% vs 向量 81.7%，G 类 +26.7pp；L/M/U 持平 |
| 6 | 边界 | 虚构数据、无医生试用、裁判同源；这是技术评测，不是临床有效性验证 |
| 7 | 下一步 | 先做 5 位药师访谈、20 条答案人评、工作流集成；不先加功能 |

一句话：

> **不替代医生，而是把跨科室用药冲突整理成一条可解释、可回溯的证据链。**

---

## 当前状态（务必先读）

| 层 | 状态 | 说明 |
|---|---|---|
| 语料 | 已交付 | 49 页指南 + 13 张 CSV，`validate.py` 56 项校验全过 |
| 图谱模型 | 已交付 | `schema.cypher` + `seed.cypher`（318 条语句），可直接导入 Neo4j |
| 评测集 | 已交付 | 41 题，G 类占 36.6% |
| 提示词 | 已交付 | P1–P6，含检索生成闭环 |
| 运行时 | 已交付 | `data_layer` / `reasoning` / `retriever` / `answer` / `qa_service` / `app` |
| **LLM 接入** | **已交付，需填 key** | `llm_client.py` 走 OpenAI 兼容接口；无 key 自动降级 |
| **Neo4j 查询层** | **P7.1–P7.4 已实现** | `kg_client.py` + `embed_index.py` + `providers.py` + `pipeline.py` / `run_eval.py` |

**默认状态：不填 key 也能跑，但那时是「规则引擎 + 图谱检索」，不是模型生成。**

填入 `LLM_API_KEY` 后，主区「智能问答」视图才会真正调用模型：
`问题 → 意图路由 → 图谱检索 → 上下文组装 → 生成 → 引用校验`。

> **怎么确认 AI 真的接进去了**（三步，缺一不可）：
>
> ```bash
> grep -n "chat/completions" llm_client.py   # 1. 代码层存在调用点
> python llm_client.py                        # 2. enabled: True
> python answer.py                            # 3. usage 里 calls > 0
> ```
>
> 反向验证：清空 `LLM_API_KEY` 再跑 `python answer.py`，
> 返回的 `degraded` 应变成 `True`，`calls` 保持 0。
> 如果清空前后输出**毫无差异**，说明模型根本没被调用。

---

## 代码清单

| 文件 | 职责 | 是否调用模型 |
|---|---|---|
| `data_layer.py` | CSV → 图谱与索引 | 否 |
| `reasoning.py` | 规则引擎，给出 Finding 列表 | 否 |
| `retriever.py` | 意图路由 + 实体链接 + 四类检索 | 否 |
| `kg_client.py` | Neo4j 查询层（P7.1） | 否 |
| `embed_index.py` | 切块 + 嵌入 + 向量/混合检索（P7.2） | 否 |
| `providers.py` | OpenAI 兼容 / Ollama 双后端（P7.3） | **是** |
| `pipeline.py` | 真实 GraphRAG 问答链路（P7.4） | **是** |
| `qa_service.py` | 统一问答入口（UI / 评测共用，含 CSV 回退） | 间接 |
| `run_eval.py` | 41 题跑批 / 裁判 / 报告（P7.4） | **是** |
| `answer.py` | 生成 + 引用校验 + 拒答门 | **是** |
| `llm_client.py` | OpenAI 兼容客户端（仅标准库） | **是** |
| `feedback.py` | 问答反馈落盘、筛选、导出审查队列 | 否 |
| `app.py` | 侧栏 + 主区工作台（拓扑 / 报告 / 问答） | 间接 |
| `verify.py` | 36 项验收断言 | 否 |
| `Dockerfile` / `docker-compose.yml` | Neo4j + 应用一键启动 | 否 |

设计上刻意让**只有两个文件**碰网络。这样「有没有接 AI」是一个可以 grep 出来的事实，
而不是一句声明。

---

## 这份资料解决什么问题

用户开头的那个场景——心内科开降压药、呼吸科开平喘药、患者自己买感冒药，三种药单看都对，合起来导致严重心律失常——**普通 RAG 答不出来**。

原因是它需要的信息分布在三个地方：

```
第 3 章 氨茶碱「可加重的疾病」→ 心律失常          （P.20）
第 5 章 氨茶碱 × 克拉霉素 = 绝对禁忌 X3           （P.28）
第 8 章 心律失常患者使用 QT 延长药物 = 高危        （P.36）
```

向量检索能召回每一段，但**召不回它们之间的连接**。模型看到三段孤立文字，只能拼出一个模糊的"有相互作用"。

图谱里这是一条路径：

```
(氨茶碱)-[:WORSENS]->(心律失常)<-[:WORSENS]-(克拉霉素)
        ↑                                      ↑
   患者正在服用                          医生刚开的抗菌药
```

两个节点指向同一个终点，这就是"交汇点"。**这条路径不需要模型读全文，查询直接返回。**

---

## 目录结构

```
clinical-graphrag/
├── README.md                          本文件
├── .env.example                       LLM 接入配置模板（复制为 .env）
├── 01_prompts/
│   ├── P1_数据生成提示词.md            带锁定骨架的生成提示词（可直接喂 DeepSeek）
│   ├── P2_图谱抽取提示词.md            文档 → 三元组，含别名归一化表
│   ├── P3_GraphRAG回答提示词.md        结构化报告生成契约
│   ├── P4_评测裁判提示词.md            LLM-as-Judge，按要点拆解打分
│   ├── P5_程序生成提示词.md            总索引：全局上下文、层间契约、五个关口
│   ├── P5.1_数据层.md                  第 1 步：data_layer.py
│   ├── P5.2_推理层.md                  第 2 步：reasoning.py（10 条判定规则）
│   ├── P6_检索生成闭环.md              第 3 步：llm_client / retriever / answer（GraphRAG 内核）
│   ├── P5.3_呈现层.md                  第 4 步：三栏 app.py（含 AI 问答页）
│   ├── P5.4_验收.md                    第 5 步：verify.py（36 项断言）
│   ├── P7_查询层总索引.md              另一条线：Neo4j + 向量 + 41 题跑批
│   ├── P7.1_Neo4j查询层.md             kg_client.py（8 类 Cypher 查询）
│   ├── P7.2_向量与混合检索.md          embed_index.py（切块/嵌入/召回）
│   ├── P7.3_模型双后端.md              providers.py（API / Ollama）
│   └── P7.4_评测跑批.md                run_eval.py + report.md
├── 02_data/
│   ├── 老年多重用药安全审查指南_v1.md   49 页虚构指南（2.8 万字，含页码锚点）
│   ├── drugs.csv                       31 种药物
│   ├── diseases.csv                    12 种疾病
│   ├── adr.csv                         16 个不良反应
│   ├── conditions.csv / foods.csv      状态与食物
│   ├── drug_drug.csv                   27 对相互作用（6 绝对 + 21 高危）
│   ├── drug_disease.csv                39 条药物–疾病边（9 个 T 编号）
│   ├── drug_food.csv                   15 条食物相互作用
│   ├── renal_adjust.csv                32 条肾功能剂量规则
│   ├── treats.csv / alternatives.csv   治疗与替代关系
│   └── patients.csv                    8 例病例
├── 03_kg/
│   ├── schema.cypher                   节点/关系/约束/索引 + 5 个核心查询示例
│   ├── build_seed.py                   CSV → Cypher 生成器
│   └── seed.cypher                     生成结果（319 条语句）
├── 04_eval/
│   ├── build_eval.py                   评测集生成器（数据即代码）
│   ├── eval_set.jsonl                  41 道题
│   └── eval_guide.md                   评测方法、指标定义、预期分数
└── 05_qa/
    └── validate.py                     三方一致性校验（文档/CSV/评测集）
```

---

## 五步流程

前四步是**准备数据与图谱**，不产生任何可运行的程序；第五步才开始写代码。

```bash
# 第 1 步：校验资料自洽（不通过就不要往下走）
python 05_qa/validate.py
# 预期：通过 55 / 失败 0

# 第 2 步：建图
neo4j-client -f 03_kg/schema.cypher
neo4j-client -f 03_kg/seed.cypher

# 第 3 步：自检（应分别返回 31、12、6、9、7、6）
# MATCH (d:Drug) RETURN count(d);
# MATCH (s:Disease) RETURN count(s);
# MATCH ()-[r:INTERACTS_WITH {level:'absolute'}]->() RETURN count(r)/2;
# MATCH ()-[r:CONTRAINDICATED_IN {level:'absolute'}]->() RETURN count(DISTINCT r.t_id);
# MATCH (:Drug)-[:INTERACTS_WITH_FOOD]->(:Food {id:'F1'}) RETURN count(*);
# MATCH ()-[r:INTERACTS_WITH_FOOD]->(:Food {id:'F1'}) RETURN count(DISTINCT r.grapefruit_group);

# 第 4 步：跑评测（需自己接上 LLM）
python 04_eval/build_eval.py
python 05_qa/validate.py     # 再跑一次，确认生成的题没写坏

# 第 5 步：程序（已生成，无需重跑；如需重建按此顺序）
#   1) P5.1 数据层     → data_layer.py
#   2) P5.2 推理层     → reasoning.py（规则引擎）
#   3) P6   检索生成   → llm_client / retriever / answer（GraphRAG 内核）
#   4) P5.3 呈现层     → 侧栏 + 主区 app.py（含 AI 问答页）
#   5) P5.4 验收       → verify.py

# 第 6 步：启用 AI
cp .env.example .env          # 填入 LLM_API_KEY / LLM_MODEL
python llm_client.py          # 应输出 enabled: True
python answer.py              # usage 里 calls 应 > 0
streamlit run app.py          # 主区「智能问答」视图提问
```

> 做完第 6 步，系统才第一次真的调用模型。
> 在此之前它只是「知识图谱 + 规则判定」，不能称为 GraphRAG。

---

## 三个核心设计决策

### 1. 先锁骨架，再生成文字

直接把"请写一份 1 万字的老年用药指南"发给 DeepSeek，会得到一份**正确但没用**的文档：禁忌都写在同一段里，没有跨章节跳跃，全局聚合题无从出起。

所以 P1 提示词里硬编码了完整骨架——12 种病、31 种药、6 对绝对禁忌、9 条疾病禁忌、14 项全局计数。模型只负责填文字，不负责编事实。

**结果**：`validate.py` 能自动核对，不符就重跑。这是这套资料能迭代的前提。

### 2. G 类题占 36.6%，这是刻意的

普通 RAG 的失效点不是"找不到"，是"找不全"。问"西柚汁涉及几类几种药"，答案散在表 6-1 的 7 个行里，Top-5 最多召回 3–4 行，模型会据此报一个"看起来合理"的数字。

**它不会说"我不知道"，它会数一遍召回到的片段然后编一个数。** 这是最危险的失效模式——错得很有说服力。

如果 G 类只占 10%，普通 RAG 能拿 75 分；提到 36.6%，掉到 55 分。**这个差距才是建图谱的理由。**

### 3. 每条边都带页码

`(布洛芬)-[:CONTRAINDICATED_IN {page: 26}]->(慢性肾脏病)`

临床场景下，"某处说过"等于没说。医生要看第 12 页那张表。所以图谱的每条边、文档的每个页边界（`〔P.N〕`）、评测的每道题，都绑定同一个页码体系。三者对不上，整套资料就废了。

---

## 资料里埋了什么

### 6 对绝对禁忌
```
X1 辛伐他汀 × 克拉霉素   → 横纹肌溶解（CYP3A4）
X2 胺碘酮 × 左氧氟沙星   → 尖端扭转型室速（QT 叠加）
X3 氨茶碱 × 克拉霉素     → 茶碱中毒（CYP1A2）
X4 华法林 × 双氯芬酸     → 消化道大出血
X5 地高辛 × 克拉霉素     → 致死性心律失常（P-糖蛋白）
X6 利伐沙班 × 克拉霉素   → 大出血
```
克拉霉素独占 4 对，用了三种不同机制。这是 G03 那题的答案，也是最容易被漏答的题。

### 9 条药物–疾病绝对禁忌
布洛芬/双氯芬酸/二甲双胍/螺内酯 → CKD G4；格列本脲 → ≥75 岁；美托洛尔 → 哮喘；
复方氨酚烷胺（伪麻黄碱）→ 未控制高血压或冠心病；阿司匹林 → 活动性溃疡/AERD；
利伐沙班 → CrCl<15。

### 14 项全局计数
西柚汁 6 类 7 种｜CKD G4 禁用 5 种｜克拉霉素禁忌 4 种｜绝对禁忌 6 对｜疾病禁忌 9 条｜
QT 延长 4 种｜高钾风险 4 种｜肾功能调整 8 种｜≥75 岁避免 6 种｜12 病 31 药｜
G4 减量 3 种｜替代 8 条｜双重冲突 3 种｜TDM 3 种。

每一项都同时写在文档附录、CSV 底稿和 `eval_set.jsonl` 的 gold_answer 里，由 `validate.py` 保证一致。

### 8 个跨科室病例
C1 呼吸科+心内科+自购感冒药 → 室速｜C2 骨科开 NSAID → 急性肾损伤｜C3 消化科开 PPI → 支架血栓｜
C4 呼吸科开克拉霉素 → INR 8.2｜C5 心内科随访 → 血钾 6.4｜C6 精神科代开安定 → 跌倒｜
C7 自购感冒药 → 血压 195/110｜C8 骨科钙片 → 抗生素失效。

每例都标注了开方科室。**冲突的根源不是水平问题，是没人持有完整清单。**

---

## 一个容易踩的坑

第 7 章表 7-1 里，CKD G4 期的处理有三种方向：

- 二甲双胍、格列本脲、螺内酯、布洛芬、双氯芬酸 → **禁用**（5 种）
- 利伐沙班、地高辛 → **减量**（2 种）
- 呋塞米 → **加量**（1 种）

"肾功能差就减量"是错的直觉。呋塞米在肾功能下降时利尿效果减弱，**需要加量**。

G08 和 G11 就是冲着这个直觉陷阱出的。答错的人通常不是不知道，是没看图。

---

## 真实查询层（P7.1–P7.4，可选）

P5/P6 的规则报告仍走 CSV；P7.1 提供同一套数据的 Neo4j Cypher 查询层。
智能问答已通过 `qa_service.py` 统一入口，页面与 41 题评测不再各走一条链路。

```bash
# 前置：Neo4j 5.11+，已导入 03_kg/schema.cypher 与 03_kg/seed.cypher
# 复制 .env.example 为 .env，填 NEO4J_URI / NEO4J_USER / NEO4J_PASSWORD
python kg_client.py
```

预期：节点/边计数与 `02_data` 一致；`drug_pair(M23,M26)=X3`；
`convergence(M23,M22)=心律失常`；西柚汁 7 种 6 类。

> `03_kg/build_seed.py` 已修正 ADR 目标标签，`WORSENS/CAUSES` 边现为 14/7。

### P7.2 向量与混合检索

```bash
# 前置：P7.1 通过；配置 EMBED_PROVIDER / EMBED_MODEL / EMBED_DIM
python embed_index.py
```

预期：49 页 → 130 块（300/60；450/80 在 2.8 万字语料上只有 98 块），
维度 512，Neo4j 向量索引 `chunk_emb` 写入 130 条，recall@8 = 1.00；
重复 build 数量不变。Neo4j 不可用时降级 `chunks.npz`。

`hybrid(question, kg, idx)` 图优先、向量补充；实体命中段落 `score += 0.05`。

### P7.3 模型双后端

```bash
# .env: LLM_PROVIDER=openai|ollama，LLM_BASE_URL / LLM_MODEL / LLM_API_KEY
python providers.py
```

同一道题切换后端只改 `.env`；`cross_check()` 检查两个后端的纯文本、围栏剥离
与 json_mode 解析结构。本机已配置 DeepSeek key，真实 `openai:deepseek-chat`
已跑通 chat / json_mode / `answer.py`；Ollama 未安装，双后端结构一致性用本地
mock 服务验证。

### P7.4 41 题跑批

```bash
python run_eval.py --system graph_only --limit 5   # 不花模型钱
python run_eval.py --system graphrag
python run_eval.py --system vector_only
# 结果：04_eval/results_{system}.jsonl、results.jsonl
# 报告：04_eval/report.md
```

本轮真实跑批（DeepSeek chat 答题 + DeepSeek chat 裁判）：

| 指标 | 结果 |
|---|---|
| 完成度 | 41/41 + 41/41 |
| graphrag 总分 | **91.5%** |
| vector_only 总分 | **81.7%** |
| G 类差距 | **+26.7pp**（93.3% vs 66.7%） |
| M 方向错误 | **0** |
| 引用准确率 | ≥95%，达标 |
| 裁判失败 / 幻觉标记 | 0 / 0 |

> 裁判与答题同属 DeepSeek（不同调用），存在同源偏袒风险；报告已列为局限。
> G 类剩余 2 道 1 分（G12 替代条件、G15 病例机制），不影响 G ≥80% 与差距 ≥25pp。

### 统一问答入口（UI = 评测）

`qa_service.py` 是页面和 `run_eval.py` 共用的唯一问答入口：

```text
app.py ─────────┐
                ├→ QAService.ask()
run_eval.py ────┘
                     ├→ Pipeline("graphrag")   # Neo4j + 向量
                     └→ answer.ask()            # Neo4j 不可用时回退 CSV
```

- 正常情况下，两边都走 `Pipeline("graphrag")`。
- Neo4j 不可用时，两边一起回退 CSV，并在结果里写入
  `backend=legacy_fallback`；页面会显示「后端 CSV 回退」。
- 回退后的评测报告会把 `graphrag后端=P7` 门禁标为 FAIL，
  不会把 CSV 结果包装成 P7 分数。
- 需要强制验证 P7 链路时使用：

```bash
python run_eval.py --system graphrag --no-fallback
```

---

## 一键启动（Docker Compose）

前置：Docker Desktop / Docker Engine + Compose v2。

```bash
cp .env.example .env
# 至少填写 NEO4J_PASSWORD；需要 AI 再填 LLM_API_KEY
docker compose up --build
```

启动后：

- 应用：http://localhost:8501
- Neo4j Browser：http://localhost:7474

启动脚本会自动完成：

```text
等待 Neo4j 健康
→ 导入 schema.cypher / seed.cypher
→ 构建 130 个文本块与向量索引
→ 启动 Streamlit
```

相关文件：

- `neo4j_data` volume：保存图数据库
- `./models`：HuggingFace 缓存或本地 bge 模型
- `./04_eval`：`feedback.jsonl`、评测结果持久化到宿主机

嵌入模型有两种用法：

1. 联网下载：默认使用 `BAAI/bge-small-zh-v1.5`；
   国内网络可设置 `HF_ENDPOINT=https://hf-mirror.com`。
2. 本地模型：把模型放到 `models/bge-small-zh-v1.5/`，
   启动脚本会自动把它设为 `EMBED_MODEL_PATH`；
   也可在 `.env` 设置 `DOCKER_EMBED_MODEL_PATH=/models/bge-small-zh-v1.5`。

注意事项：

- `.env` 里的 `NEO4J_PASSWORD` 必须非空，否则 Compose 会拒绝启动。
- 如果本机已有 Neo4j 占用 7687，请先停掉，或改 `NEO4J_BOLT_PORT`。
- 首次启动要下载依赖/模型并建向量，可能几分钟。
- 只重置图数据：`docker compose down -v`（会删除 Neo4j volume）。
- 跳过向量重建：`SKIP_EMBED_BUILD=1 docker compose up`。

---

## 反馈闭环

智能问答的回答下方有「👍 有用 / 👎 有问题」，点击后写入：

```text
04_eval/feedback.jsonl
```

该文件与 `feedback_review.jsonl` 已被 `.gitignore` 排除，不会把用户反馈提交到仓库。

定期筛选：

```bash
python feedback.py --stats          # 看 up/down 数量
python feedback.py --list-down      # 看待审查问题
python feedback.py --export-review  # 导出 04_eval/feedback_review.jsonl
```

`feedback_review.jsonl` 只是**待审查队列**，不会自动伪造标准答案。人工补上
`gold_answer`、`key_points`、`trap` 后，再加入 `04_eval/eval_set.jsonl`，
最后跑一次回归：

```bash
python run_eval.py --system graphrag --no-cache
```

这样反馈才会真正进入评测集，而不是只停留在点赞记录。

---

## 验收

```text
数据层 31 药 / 12 病 / 27 相互作用 / 32 条肾功能规则
推理层 8 例病例 · 36 项断言全通过
呈现层 侧栏 + 主区工作台 · 报告七节 · 每条结论带页码
```

---

## 资料性质声明

指南全文为**虚构教学材料**，药物相互作用基于真实药理学机制，但条目编号、页码、病例、患者信息全部为构造。
**不得用于任何真实临床决策。**
