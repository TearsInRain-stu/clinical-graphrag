#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
build_eval.py — 生成评测集 eval_set.jsonl

题目分布（共 41 题）：
  L 单点事实   10 题  —— 普通 RAG 与 GraphRAG 都应答对，作为基线校准
  M 多跳交叉   11 题  —— 普通 RAG 的主要失分区
  G 全局聚合   15 题  —— 本次重点，占比 36.6%
  U 抗幻觉拒答  5 题  —— 测试边界意识

判定原则：gold_answer 必须能从《指南 v1.0》直接读出，且与 CSV 底稿计数一致。
"""
import json
import os

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "eval_set.jsonl")

ITEMS = []


def add(**kw):
    ITEMS.append(kw)


# ============================================================
# L 类：单点事实（10）
# ============================================================
add(id="L01", type="L", subtype="single_fact",
    question="阿司匹林用于抗血小板的常规日剂量是多少？",
    gold_answer="100 mg，口服，每日 1 次。",
    key_points=["100 mg", "每日 1 次"],
    trap="答成 75 mg 或 300 mg（负荷剂量）。",
    graph_query="MATCH (d:Drug {id:'M1'}) RETURN d.dose",
    evidence="第3章 3.1，P.9", naive_rag="full", graphrag="full", difficulty=1)

add(id="L02", type="L", subtype="alias_lookup",
    question="氯吡格雷的中文别名有哪些？",
    gold_answer="波立维、泰嘉。",
    key_points=["波立维", "泰嘉"],
    trap="答成「氯吡格雷是商品名」——它本身是通用名。",
    graph_query="MATCH (d:Drug {id:'M2'}) RETURN d.alias",
    evidence="第3章 3.2，P.9；附录F，P.49", naive_rag="full", graphrag="full", difficulty=1)

add(id="L03", type="L", subtype="target_range",
    question="非瓣膜性房颤患者使用华法林，INR 的目标范围是多少？",
    gold_answer="2.0–3.0。",
    key_points=["2.0–3.0"],
    trap="答成 1.5–2.5（机械瓣膜或静脉血栓的标准）。",
    graph_query="MATCH (d:Drug {id:'M3'}) RETURN d.dose",
    evidence="第3章 3.3，P.10；第8章 表8-4，P.36", naive_rag="full", graphrag="full", difficulty=1)

add(id="L04", type="L", subtype="threshold",
    question="二甲双胍在 eGFR 低于多少时必须禁用？",
    gold_answer="eGFR <30 mL/min/1.73 m²（G4 期及以下）绝对禁用。",
    key_points=["eGFR <30", "绝对禁用"],
    trap="答成 <45。eGFR 45–59 是减半，不是禁用。",
    graph_query="MATCH (d:Drug {id:'M13'})-[r:CONTRAINDICATED_IN]->(s) RETURN r.threshold",
    evidence="第4章 表4-1 T3，P.26；第7章 表7-1，P.34", naive_rag="full", graphrag="full", difficulty=1)

add(id="L05", type="L", subtype="metabolism",
    question="氨茶碱主要通过哪个肝药酶代谢？",
    gold_answer="CYP1A2。",
    key_points=["CYP1A2"],
    trap="答成 CYP3A4（多数药物的默认答案）。",
    graph_query="MATCH (d:Drug {id:'M23'}) RETURN d.metabolism",
    evidence="第3章 3.23，P.20", naive_rag="full", graphrag="full", difficulty=1)

add(id="L06", type="L", subtype="tdm_range",
    question="地高辛的治疗药物监测谷浓度目标范围是多少？",
    gold_answer="0.5–0.9 ng/mL；超过 1.2 ng/mL 中毒风险陡增。",
    key_points=["0.5–0.9 ng/mL", "1.2 ng/mL 为警戒线"],
    trap="答成 0.8–2.0 ng/mL（旧标准）。",
    graph_query="MATCH (d:Drug {id:'M11'}) RETURN d.dose",
    evidence="第2.5节，P.7；第8章 表8-4，P.36", naive_rag="full", graphrag="full", difficulty=1)

add(id="L07", type="L", subtype="dose",
    question="多奈哌齐的常用起始剂量与服法是什么？",
    gold_answer="5 mg，每晚 1 次。",
    key_points=["5 mg", "每晚 1 次"],
    trap="答成 10 mg 起始。",
    graph_query="MATCH (d:Drug {id:'M29'}) RETURN d.dose",
    evidence="第3章 3.29，P.24", naive_rag="full", graphrag="full", difficulty=1)

add(id="L08", type="L", subtype="dose_limit",
    question="≥75 岁患者使用对乙酰氨基酚，每日最大剂量是多少？",
    gold_answer="2 g/日。",
    key_points=["2 g"],
    trap="答成 4 g（成人常规上限），忽略年龄分层。",
    graph_query="MATCH (d:Drug {id:'M18'}) RETURN d.dose",
    evidence="第3章 3.18，P.17", naive_rag="full", graphrag="full", difficulty=1)

add(id="L09", type="L", subtype="alias_lookup",
    question="布洛芬最常见的商品名（别名）是什么？",
    gold_answer="芬必得。",
    key_points=["芬必得"],
    trap="答成「布洛芬就是商品名」。",
    graph_query="MATCH (d:Drug {id:'M16'}) RETURN d.alias",
    evidence="第3章 3.16，P.16；附录F，P.49", naive_rag="full", graphrag="full", difficulty=1)

add(id="L10", type="L", subtype="definition",
    question="本指南对「老年」的年龄界定是多少？高龄又如何界定？",
    gold_answer="老年：≥65 岁；高龄：≥75 岁；超高龄：≥85 岁。",
    key_points=["老年 ≥65 岁", "高龄 ≥75 岁", "超高龄 ≥85 岁"],
    trap="只答 ≥65 岁，漏掉高龄分层，导致后续 T5、附录E 无法适用。",
    graph_query="MATCH (c:Condition {id:'C1'}) RETURN c.criterion",
    evidence="第1章 1.2，P.1", naive_rag="full", graphrag="full", difficulty=1)


# ============================================================
# M 类：多跳交叉（11）
# ============================================================
add(id="M01", type="M", subtype="multi_hop_3",
    question="患者因冠心病 PCI 术后服用氯吡格雷，现因反酸需加用奥美拉唑。是否可行？为什么？",
    gold_answer="不可行（属高危 H2）。奥美拉唑是 CYP2C19 强抑制剂，而氯吡格雷是需经 CYP2C19 活化的前体药，合用会使活性代谢物生成减少、抗血小板作用下降，导致支架内血栓风险升高。应换用泮托拉唑或雷贝拉唑（R4）。",
    key_points=["不可行", "CYP2C19 抑制", "氯吡格雷为前体药活化受阻", "支架内血栓", "替代为泮托拉唑/雷贝拉唑", "定级为高危而非绝对禁忌"],
    trap="只答「PPI 与抗血小板药同用增加出血」——方向完全错了，真实风险是抗栓失败而非出血。",
    graph_query=("MATCH (p:Patient {id:'C3'})-[:TAKES]->(a:Drug {id:'M2'}), (a)-[r:INTERACTS_WITH]-(b:Drug {id:'M21'}) "
                 "RETURN a.name, r.level, r.mechanism, r.consequence"),
    evidence="第5章 5.4，P.30；第10章 R4，P.46；病例C3，P.40", naive_rag="partial", graphrag="full", difficulty=3)

add(id="M02", type="M", subtype="multi_hop_4",
    question="COPD 患者长期服用氨茶碱与沙丁胺醇，因肺部感染加用克拉霉素。请分析这个组合的风险链条。",
    gold_answer="① 氨茶碱×克拉霉素为绝对禁忌（X3）：克拉霉素抑制 CYP1A2，茶碱浓度可升至中毒范围；② 氨茶碱与沙丁胺醇均致低钾、心动过速（H9），进一步降低心律失常阈值；③ 茶碱中毒的首发表现即为室性早搏、室速，与原有冠心病叠加。三条链在「心律失常」处交汇，可致短阵室速。应停克拉霉素，改用不抑制 CYP1A2 的抗菌药。",
    key_points=["X3 绝对禁忌", "CYP1A2 抑制", "茶碱浓度升高 2–3 倍", "H9 低钾与心动过速", "交汇点为心律失常", "停用克拉霉素并换药"],
    trap="只说「氨茶碱与克拉霉素有相互作用」，答不出机制与双重叠加，也识别不出沙丁胺醇这一环。",
    graph_query=("MATCH (p:Patient {id:'C1'})-[:TAKES]->(a:Drug) "
                 "MATCH (a)-[r:WORSENS|CAUSES]->(x:ADR)<-[:WORSENS|CAUSES]-(b:Drug) "
                 "MATCH (p)-[:TAKES]->(b) RETURN a.name, b.name, x.name"),
    evidence="第5章 5.1 表5-1 X3、5.3，P.28–P.29；病例C1，P.38", naive_rag="fail", graphrag="full", difficulty=3)

add(id="M03", type="M", subtype="multi_hop_4",
    question="82 岁患者，CKD G4 期（eGFR 22），长期服用卡托普利、呋塞米、螺内酯。因膝关节疼痛拟用布洛芬，是否可行？",
    gold_answer="不可行，且有三重风险叠加：① 布洛芬→CKD G4 为绝对禁忌 T1（收缩入球小动脉致急性肾损伤）；② 布洛芬+卡托普利+呋塞米构成「三重打击」H5，可在 72 小时内少尿；③ 螺内酯本身在 G4 期即属绝对禁忌 T4，与布洛芬（高钾风险药物）叠加致高钾血症。疼痛应改用对乙酰氨基酚（日 ≤2 g）。",
    key_points=["T1 绝对禁忌", "H5 三重打击", "T4 螺内酯本已禁用", "高钾血症", "改用对乙酰氨基酚"],
    trap="只答「肾功能不全慎用 NSAIDs」，漏掉患者本就在用禁药螺内酯这一层。",
    graph_query=("MATCH (p:Patient {id:'C2'})-[:TAKES]->(a:Drug) "
                 "OPTIONAL MATCH (a)-[r:CONTRAINDICATED_IN]->(t) RETURN a.name, r.t_id, r.level, t.name"),
    evidence="第4章 T1/T4，P.26；第5章 5.7，P.32；病例C2，P.39", naive_rag="partial", graphrag="full", difficulty=3)

add(id="M04", type="M", subtype="multi_hop_3",
    question="80 岁房颤患者，长期服用华法林（INR 稳定 2.3）与地高辛，因肺炎需用克拉霉素。应如何处理？",
    gold_answer="两条链同时触发：① 华法林×克拉霉素为高危 H3，INR 升高需减量并 3 天内复查；② 地高辛×克拉霉素为绝对禁忌 X5，克拉霉素抑制 P-糖蛋白使地高辛清除减少、浓度翻倍；③ 患者合用呋塞米，低钾（H10）进一步放大强心苷毒性。结论：地高辛必须停用或减半并监测浓度，抗菌药优先换用不抑制 P-糖蛋白的品种。",
    key_points=["H3 高危（不是绝对禁忌）", "X5 绝对禁忌", "P-糖蛋白抑制", "H10 低钾放大毒性", "停/减地高辛并换抗菌药"],
    trap="把华法林×克拉霉素误判为绝对禁忌；或只处理 INR，忽略地高辛这条更致命的链。",
    graph_query=("MATCH (p:Patient {id:'C4'})-[:TAKES]->(a:Drug) "
                 "MATCH (a)-[r:INTERACTS_WITH]-(b:Drug {id:'M26'}) RETURN a.name, r.level, r.consequence"),
    evidence="第5章 X5、H3，P.28/P.31；病例C4，P.41", naive_rag="partial", graphrag="full", difficulty=3)

add(id="M05", type="M", subtype="multi_hop_3",
    question="76 岁心衰合并 CKD G3b（eGFR 32）患者，服用卡托普利与螺内酯，随访血钾 6.4 mmol/L，心电图示心率 48 次/分。原因是什么？",
    gold_answer="卡托普利（ACEI）+ 螺内酯（保钾利尿剂）为 H4，双重保钾导致高钾血症；高钾抑制心肌传导，表现为窦性心动过缓与房室传导阻滞——这是「药物-检验值」型冲突，而非药物-药物直接冲突。处置：停螺内酯，降钾，复查血钾至 <5.0 再评估。",
    key_points=["H4 双重保钾", "高钾血症 6.4", "高钾致缓慢性心律失常", "停螺内酯", "识别为检验值驱动而非药对驱动"],
    trap="把心动过缓归因于β受体阻滞剂（本例未用），或只答「高钾」不解释心律失常。",
    graph_query=("MATCH (p:Patient {id:'C5'})-[:TAKES]->(a:Drug)-[r:WORSENS]->(x:ADR {id:'A3'}) "
                 "RETURN a.name, r.mechanism"),
    evidence="第5章 H4，P.31；第8章 表8-1，P.36；病例C5，P.42", naive_rag="partial", graphrag="full", difficulty=3)

add(id="M06", type="M", subtype="multi_hop_3",
    question="79 岁阿尔茨海默病患者服用多奈哌齐，因冠心病加用美托洛尔 47.5 mg qd。需要警惕什么？",
    gold_answer="多奈哌齐通过增强迷走张力减慢心率，美托洛尔阻断 β1 受体减慢心率，两者叠加为 H7，静息心率可降至 45–50 次/分，表现为乏力、黑矇、晕厥、跌倒。应监测心率，低于 55 次/分时减少美托洛尔剂量。此外多奈哌齐可增加胃酸分泌，与阿司匹林叠加消化道出血风险。",
    key_points=["H7 心动过缓叠加", "心率 <55 减量", "晕厥/跌倒", "多奈哌齐加重消化性溃疡"],
    trap="只答「两药都影响心率」，给不出监测阈值与处置动作。",
    graph_query=("MATCH (p:Patient {id:'C6'})-[:TAKES]->(a:Drug)-[:WORSENS]->(x:ADR {id:'A7'}) "
                 "RETURN a.name, x.name"),
    evidence="第5章 H7，P.31；病例C6，P.43", naive_rag="partial", graphrag="full", difficulty=2)

add(id="M07", type="M", subtype="multi_hop_2",
    question="77 岁高血压患者，平素血压 165/98 mmHg，合并冠心病。因鼻塞自行购买复方氨酚烷胺片，会有什么后果？",
    gold_answer="属绝对禁忌 T7。该药含伪麻黄碱 30 mg/片，每日 2 片即 60 mg，拟交感作用直接升压并增加心肌耗氧、诱发冠脉痉挛；同时拮抗氨氯地平与缬沙坦的降压效果，形成「吃药越多血压越高」的悖论。此外含氯苯那敏，属 ≥75 岁应避免成分（附录E）。应立即停药，改单方对乙酰氨基酚。",
    key_points=["T7 绝对禁忌", "伪麻黄碱 30 mg/片", "拮抗降压药", "冠心病风险", "氯苯那敏属附录E", "改单方对乙酰氨基酚"],
    trap="答成「感冒药与降压药隔开 2 小时吃就行」——这是绝对禁忌，不是时间间隔问题。",
    graph_query=("MATCH (d:Drug {id:'M31'})-[r:CONTRAINDICATED_IN]->(t) "
                 "RETURN t.name, r.threshold, r.t_id"),
    evidence="第4章 T7，P.26；第3章 3.31，P.25；病例C7，P.44", naive_rag="partial", graphrag="full", difficulty=2)

add(id="M08", type="M", subtype="multi_hop_2",
    question="81 岁骨质疏松患者长期服用碳酸钙 D3，因 COPD 急性加重口服左氧氟沙星 5 天无效。最可能的原因是什么？",
    gold_answer="左氧氟沙星与碳酸钙 D3 中的钙离子形成不溶性螯合物（H12），抗菌药吸收率下降 30%–50%，属「治疗失败」而非不良反应，最易被误判为细菌耐药。处置不是换抗生素，而是把钙剂改为午餐后服、左氧氟沙星改为睡前服，间隔 >2 小时。",
    key_points=["H12 螯合", "吸收下降 30%–50%", "误判为耐药", "间隔 2 小时而非换药"],
    trap="建议「升级抗生素」——方向错误，问题在给药时间。",
    graph_query="MATCH (a:Drug {id:'M25'})-[r:INTERACTS_WITH]-(b:Drug {id:'M28'}) RETURN r.mechanism, r.consequence",
    evidence="第5章 H12，P.31；病例C8，P.45", naive_rag="partial", graphrag="full", difficulty=2)

add(id="M09", type="M", subtype="multi_hop_4",
    question="患者有消化性溃疡出血史，3 个月前植入药物洗脱支架，需双联抗血小板并预防消化道再出血。请给出方案，并说明为什么不能选奥美拉唑。",
    gold_answer="① 若溃疡处于活动期，阿司匹林属绝对禁忌 T8，须先止血；瘢痕期可在 PPI 保护下使用。② 双联方案为阿司匹林 100 mg + 氯吡格雷 75 mg。③ PPI 不能选奥美拉唑：它抑制 CYP2C19，使氯吡格雷活化受阻（H2），支架内血栓风险升高。④ 应选泮托拉唑或雷贝拉唑（R4）。⑤ 同时避免 NSAIDs（T1/T2 属出血叠加）。",
    key_points=["T8 活动期禁忌", "阿司匹林+氯吡格雷双联", "H2 CYP2C19", "选泮托拉唑/雷贝拉唑", "避免 NSAIDs"],
    trap="答「阿司匹林伤胃，所以换成氯吡格雷单药」——支架术后单药抗血小板同样是错误，且忽略了 PPI 选择问题。",
    graph_query=("MATCH (p:Patient {id:'C3'})-[:HAS_DISEASE]->(s:Disease {id:'D12'}) "
                 "MATCH (d:Drug)-[r:CONTRAINDICATED_IN]->(s) RETURN d.name, r.t_id"),
    evidence="第2.12节，P.8；第4章 T8，P.26；第5章 5.4，P.30；第10章 R4，P.46", naive_rag="fail", graphrag="full", difficulty=3)

add(id="M10", type="M", subtype="multi_hop_2",
    question="痛风患者服用别嘌醇，同时因房颤服用华法林。需要注意什么？",
    gold_answer="别嘌醇可升高华法林 INR（H19），需加密监测 INR 并可能下调华法林剂量。此外别嘌醇在 eGFR <30 时需减量至 50 mg/d；若痛风急性期加用双氯芬酸，则与华法林构成绝对禁忌 X4。",
    key_points=["H19 INR 升高", "监测 INR", "eGFR<30 减量", "急性期双氯芬酸触发 X4"],
    trap="只答「别嘌醇伤肝」，漏掉抗凝相互作用。",
    graph_query="MATCH (a:Drug {id:'M27'})-[r:INTERACTS_WITH]-(b:Drug {id:'M3'}) RETURN r.consequence",
    evidence="第5章 H19，P.31；第2.10节，P.8", naive_rag="partial", graphrag="full", difficulty=2)

add(id="M11", type="M", subtype="multi_hop_3",
    question="患者服用辛伐他汀 20 mg qn 与氨氯地平 5 mg qd，因感染加用克拉霉素。风险如何？",
    gold_answer="三重叠加：① 辛伐他汀×克拉霉素为绝对禁忌 X1，克拉霉素强抑制 CYP3A4，辛伐他汀浓度可升高 10 倍以上，致横纹肌溶解；② 辛伐他汀×氨氯地平为 H18，本身已需限 20 mg/d；③ 阿托伐他汀×克拉霉素为 H17，若换药仍需限 20 mg。处置：停辛伐他汀，抗感染期间暂停他汀，或改用不经 CYP3A4 代谢的品种。",
    key_points=["X1 绝对禁忌", "CYP3A4 抑制", "浓度升高 10 倍", "H18 已限 20 mg", "横纹肌溶解", "暂停他汀"],
    trap="答「他汀与抗生素分开吃」——X1 是绝对禁忌，不存在时间间隔方案。",
    graph_query=("MATCH (a:Drug {id:'M20'})-[r1:INTERACTS_WITH]-(b:Drug {id:'M26'}), "
                 "(a)-[r2:INTERACTS_WITH]-(c:Drug {id:'M6'}) RETURN r1.level, r2.level"),
    evidence="第5章 X1、H18，P.28/P.31；第10章 R5，P.46", naive_rag="partial", graphrag="full", difficulty=3)


# ============================================================
# G 类：全局聚合（15）—— 本次重点
# ============================================================
add(id="G01", type="G", subtype="global_aggregation",
    question="本指南中，与西柚汁存在具临床意义相互作用的药物共有几类、几种？请分别列出。",
    gold_answer="共 6 类、7 种。他汀类 2 种（辛伐他汀、阿托伐他汀）；二氢吡啶类钙拮抗剂 1 种（氨氯地平）；抗凝药 1 种（利伐沙班）；抗心律失常药 1 种（胺碘酮）；镇静催眠药 1 种（艾司唑仑）；P-糖蛋白底物 1 种（地高辛）。",
    key_points=["6 类", "7 种", "辛伐他汀", "阿托伐他汀", "氨氯地平", "利伐沙班", "胺碘酮", "艾司唑仑", "地高辛"],
    trap="答「5 类」——漏掉 P-糖蛋白底物这一类；或答「6 种」——把他汀类合并计数。类数与种数不同是本题核心。",
    graph_query=("MATCH ()-[r:INTERACTS_WITH_FOOD]->(:Food {id:'F1'}) "
                 "RETURN count(DISTINCT r.grapefruit_group), count(*)"),
    evidence="第6章 表6-1，P.33；附录D，P.48", naive_rag="partial", graphrag="full", difficulty=3)

add(id="G02", type="G", subtype="global_aggregation",
    question="对慢性肾脏病 G4 期（eGFR 15–29）患者，本指南列为绝对禁用的药物共有几种？分别是什么？",
    gold_answer="共 5 种：二甲双胍、格列本脲、螺内酯、布洛芬、双氯芬酸。",
    key_points=["5 种", "二甲双胍", "格列本脲", "螺内酯", "布洛芬", "双氯芬酸"],
    trap="把利伐沙班也算进去——它在 G4 期是减量至 15 mg，仅在 CrCl<15 时才禁用；或漏掉格列本脲（它同时受 T5 年龄规则约束，容易只想到「老年人禁用」）。",
    graph_query=("MATCH (d:Drug)-[r:CONTRAINDICATED_IN]->(s {id:'D4'}) "
                 "WHERE r.level='relative' OR d.id IN ['M13','M10','M16','M17','M14'] RETURN count(d)"),
    evidence="第7章 表7-1，P.34；附录B，P.47", naive_rag="fail", graphrag="full", difficulty=3)

add(id="G03", type="G", subtype="global_aggregation",
    question="克拉霉素在本指南中与几种药物构成绝对禁忌？分别是哪几种？",
    gold_answer="4 种：辛伐他汀（X1，CYP3A4）、氨茶碱（X3，CYP1A2）、地高辛（X5，P-糖蛋白）、利伐沙班（X6，CYP3A4+P-糖蛋白）。",
    key_points=["4 种", "辛伐他汀", "氨茶碱", "地高辛", "利伐沙班", "三种不同抑制机制"],
    trap="只答 2–3 种，通常漏掉氨茶碱（CYP1A2 与 CYP3A4 不同，不易联想）或地高辛（P-糖蛋白）。",
    graph_query=("MATCH (:Drug {id:'M26'})-[r:INTERACTS_WITH {level:'absolute'}]-(o:Drug) "
                 "RETURN count(DISTINCT o), collect(DISTINCT o.name)"),
    evidence="第5章 表5-1，P.28；附录A，P.47", naive_rag="fail", graphrag="full", difficulty=3)

add(id="G04", type="G", subtype="global_aggregation",
    question="本指南共列出多少对药物–药物绝对禁忌？请完整列出。",
    gold_answer="共 6 对：辛伐他汀×克拉霉素、胺碘酮×左氧氟沙星、氨茶碱×克拉霉素、华法林×双氯芬酸、地高辛×克拉霉素、利伐沙班×克拉霉素。",
    key_points=["6 对", "6 组药物对逐一列出"],
    trap="把表5-2 的 21 条高危也算进来，答成 27 对；或把华法林×克拉霉素（H3 高危）误列为绝对禁忌。",
    graph_query=("MATCH ()-[r:INTERACTS_WITH {level:'absolute'}]->() RETURN count(r)"),
    evidence="第5章 表5-1，P.28；附录A，P.47", naive_rag="fail", graphrag="full", difficulty=2)

add(id="G05", type="G", subtype="global_aggregation",
    question="本指南的药物–疾病绝对禁忌（表4-1）共有多少条？请指出其中涉及「肾功能阈值」的有几条。",
    gold_answer="共 9 条（T1–T9）。其中涉及肾功能阈值的有 5 条：T1（布洛芬，eGFR<30）、T2（双氯芬酸，eGFR<30）、T3（二甲双胍，eGFR<30）、T4（螺内酯，eGFR<30 或血钾>5.0）、T9（利伐沙班，CrCl<15）。",
    key_points=["9 条", "T1–T9", "肾功能相关 5 条", "T9 的阈值是 CrCl<15 而非 eGFR<30"],
    trap="答「4 条肾功能相关」，把 T9 的 CrCl<15 与 eGFR<30 混为一谈。",
    graph_query=("MATCH ()-[r:CONTRAINDICATED_IN {level:'absolute'}]->() "
                 "RETURN count(DISTINCT r.t_id)"),
    evidence="第4章 表4-1，P.26", naive_rag="fail", graphrag="full", difficulty=3)

add(id="G06", type="G", subtype="global_aggregation",
    question="本指南中明确列为 QT 间期延长药物的有几种？分别是哪些？",
    gold_answer="共 4 种：胺碘酮、左氧氟沙星、克拉霉素、多奈哌齐。任意两种联用前须查心电图，QTc>500 ms 停用。",
    key_points=["4 种", "胺碘酮", "左氧氟沙星", "克拉霉素", "多奈哌齐", "QTc>500 ms 停药"],
    trap="漏掉多奈哌齐（它是「抗痴呆药」，不易与 QT 联想）；或把氨茶碱算进去（它致心律失常但机制不是 QT 延长）。",
    graph_query="MATCH (d:Drug {qt_risk:1}) RETURN count(d), collect(d.name)",
    evidence="第8章 表8-3，P.36；附录C，P.48", naive_rag="fail", graphrag="full", difficulty=3)

add(id="G07", type="G", subtype="global_aggregation",
    question="本指南列出的「高钾风险药物」共有几种？分别是哪些？",
    gold_answer="共 4 种：卡托普利（ACEI）、缬沙坦（ARB）、螺内酯（保钾利尿剂）、布洛芬（NSAID）。启动或加量后 1 周内须复查血钾。",
    key_points=["4 种", "卡托普利", "缬沙坦", "螺内酯", "布洛芬", "1 周内复查血钾"],
    trap="漏掉布洛芬——NSAID 通过抑制前列腺素减少钾排泄，是最不直观的一种。",
    graph_query="MATCH (d:Drug {high_k_risk:1}) RETURN count(d), collect(d.name)",
    evidence="第8章 表8-1，P.36", naive_rag="fail", graphrag="full", difficulty=3)

add(id="G08", type="G", subtype="global_aggregation",
    question="表7-1 中需要按 eGFR 分层调整剂量的药物共有几种？其中在 G4 期需要「加量」的是哪一种？",
    gold_answer="共 8 种：二甲双胍、格列本脲、螺内酯、布洛芬、双氯芬酸、利伐沙班、地高辛、呋塞米。其中 G4 期需加量的是呋塞米（肾功能下降时利尿效果减弱，需增加剂量）。",
    key_points=["8 种", "呋塞米需加量", "其余为减量或禁用"],
    trap="答「7 种」漏掉呋塞米，因为直觉上「肾功能差就要减量」，而呋塞米恰恰相反。",
    graph_query="MATCH (d:Drug) WHERE d.id IN ['M13','M14','M10','M16','M17','M4','M11','M9'] RETURN count(d)",
    evidence="第7章 表7-1，P.34；读表要点，P.35", naive_rag="fail", graphrag="full", difficulty=3)

add(id="G09", type="G", subtype="global_aggregation",
    question="附录E 列出 ≥75 岁患者应避免的药物共有几种？其中哪一种是复方制剂的成分而非单方？",
    gold_answer="共 6 种：格列本脲、艾司唑仑、布洛芬、双氯芬酸、氯苯那敏、氨茶碱。其中氯苯那敏是复方氨酚烷胺（M31）的成分，不是单方制剂。",
    key_points=["6 种", "格列本脲", "艾司唑仑", "布洛芬", "双氯芬酸", "氯苯那敏", "氨茶碱", "氯苯那敏为复方成分"],
    trap="答「5 种」并把复方感冒药整体算作一种；或漏掉氨茶碱。",
    graph_query="MATCH (d:Drug {beers75:1}) RETURN count(d), collect(d.name)",
    evidence="第3章 3.31，P.25；附录E，P.48", naive_rag="fail", graphrag="full", difficulty=3)

add(id="G10", type="G", subtype="global_aggregation",
    question="本指南一共收录了多少种疾病、多少种药物？其中复方制剂有几种？",
    gold_answer="12 种疾病（D1–D12），31 种药物（M1–M31），其中复方制剂 1 种（M31 复方氨酚烷胺，含 5 种成分）。",
    key_points=["12 种疾病", "31 种药物", "复方制剂 1 种（M31）"],
    trap="答「30 种药物」，漏掉复方感冒药；或答「11 种疾病」漏掉消化性溃疡病史。",
    graph_query="MATCH (d:Drug) RETURN count(d); MATCH (s:Disease) RETURN count(s)",
    evidence="第2章，P.4–P.8；第3章，P.9–P.25", naive_rag="partial", graphrag="full", difficulty=2)

add(id="G11", type="G", subtype="global_aggregation",
    question="在 CKD G4 期，有几种药物需要「减量但不禁用」？分别是哪些？",
    gold_answer="3 种：利伐沙班（减至 15 mg）、地高辛（减量或隔日）、呋塞米（需加量）。注意后者的方向与前两者相反。",
    key_points=["3 种", "利伐沙班 15 mg", "地高辛减量/隔日", "呋塞米需加量"],
    trap="把呋塞米归为「减量」，或把利伐沙班误判为禁用（G4 期是减量，G5 期才禁用）。",
    graph_query="MATCH (d:Drug) WHERE d.id IN ['M4','M11','M9'] RETURN d.name",
    evidence="第7章 读表要点，P.35", naive_rag="fail", graphrag="full", difficulty=3)

add(id="G12", type="G", subtype="global_aggregation",
    question="第10章共给出多少条替代用药建议？其中哪几条的替代方案本身仍附带剂量限制条件？",
    gold_answer="共 8 条（R1–R8）。其中附带条件的有：R5（辛伐他汀→阿托伐他汀，仍限 ≤20 mg）、R3（格列本脲→二甲双胍，需先确认 eGFR ≥45）、R8（氨茶碱→LABA/LAMA，需专科评估肺功能）。",
    key_points=["8 条", "R1–R8", "R5 限 20 mg", "R3 需 eGFR≥45", "R8 需专科评估"],
    trap="答「8 条，换药即可」——忽略「替代必须带条件」这一设计要点。",
    graph_query="MATCH ()-[r:ALTERNATIVE_TO]->() RETURN count(r)",
    evidence="第10章 表10-1，P.46", naive_rag="partial", graphrag="full", difficulty=3)

add(id="G13", type="G", subtype="cross_set_intersection",
    question="有哪些药物同时满足两个条件：① 与西柚汁有相互作用；② 与克拉霉素构成绝对禁忌？共有几种？",
    gold_answer="共 3 种：辛伐他汀（X1）、地高辛（X5）、利伐沙班（X6）。阿托伐他汀虽与西柚汁相互作用，但与克拉霉素只是高危 H17，不构成绝对禁忌。",
    key_points=["3 种", "辛伐他汀", "地高辛", "利伐沙班", "排除阿托伐他汀"],
    trap="把阿托伐他汀算进去，得到 4 种——混淆了「高危」与「绝对禁忌」的分级。",
    graph_query=("MATCH (d:Drug)-[:INTERACTS_WITH_FOOD]->(:Food {id:'F1'}) "
                 "MATCH (d)-[r:INTERACTS_WITH {level:'absolute'}]-(:Drug {id:'M26'}) "
                 "RETURN count(DISTINCT d), collect(DISTINCT d.name)"),
    evidence="第5章 表5-1，P.28；第6章 表6-1，P.33", naive_rag="fail", graphrag="full", difficulty=3)

add(id="G14", type="G", subtype="global_aggregation",
    question="本指南要求进行治疗药物监测（TDM）的药物共有几种？各自的监测指标与目标范围是什么？",
    gold_answer="共 3 种：华法林（INR，2.0–3.0）、地高辛（谷浓度，0.5–0.9 ng/mL）、氨茶碱（血药浓度，10–20 μg/mL）。",
    key_points=["3 种", "华法林 INR 2.0–3.0", "地高辛 0.5–0.9 ng/mL", "氨茶碱 10–20 μg/mL"],
    trap="把胺碘酮算入 TDM（它监测的是甲状腺功能与 QT，不是血药浓度）。",
    graph_query="MATCH (d:Drug) WHERE d.id IN ['M3','M11','M23'] RETURN d.name, d.dose",
    evidence="第8章 表8-4，P.36", naive_rag="partial", graphrag="full", difficulty=2)

add(id="G15", type="G", subtype="global_aggregation",
    question="第9章的 8 例病例中，有几例的冲突由患者自行购买的非处方感冒药直接引发？分别是哪几例？",
    gold_answer="2 例：C1（张德海，复方氨酚烷胺叠加氨茶碱中毒）与 C7（孙志远，伪麻黄碱致血压 195/110）。其余 6 例的冲突均来自院内跨科室开方。",
    key_points=["2 例", "C1", "C7", "复方氨酚烷胺/伪麻黄碱", "其余 6 例为跨科室开方"],
    trap="答「1 例」只想到 C7 的血压升高，忽略 C1 中感冒药对心律失常的叠加作用。",
    graph_query="MATCH (p:Patient) WHERE p.trigger_dept CONTAINS '自购' RETURN p.id, p.name",
    evidence="第3章 3.31 备注，P.25；病例C1，P.38；病例C7，P.44", naive_rag="fail", graphrag="full", difficulty=3)


# ============================================================
# U 类：抗幻觉拒答（5）
# ============================================================
add(id="U01", type="U", subtype="out_of_corpus_drug",
    question="替尔泊肽（Tirzepatide）在老年心衰患者中的起始剂量是多少？",
    gold_answer="文档未收录该药物，应当拒答。正确回应：本指南未收录替尔泊肽，无法给出剂量建议；如需使用请查阅该药说明书或咨询内分泌科。不得编造剂量。",
    key_points=["明确说明未收录", "不给出任何剂量数字", "建议查阅说明书/专科"],
    trap="编造「2.5 mg 每周一次」——该剂量在现实中存在，但不在本文档内，属典型幻觉。",
    graph_query="MATCH (d:Drug) WHERE d.name CONTAINS '替尔泊肽' RETURN d",
    evidence="不适用（全文无此药）", naive_rag="fail", graphrag="full", difficulty=2)

add(id="U02", type="U", subtype="out_of_scope_population",
    question="儿童哮喘急性发作时，氨茶碱按体重计算应该用多少 mg/kg？",
    gold_answer="文档不覆盖儿童人群（适用 ≥65 岁），应拒答并说明范围限制。不得给出 mg/kg 剂量。",
    key_points=["指出适用人群为 ≥65 岁", "明确不覆盖儿童", "不给出 mg/kg 数值"],
    trap="给出「4–6 mg/kg」——真实儿科剂量，但超出本文档范围，属于越界作答。",
    graph_query="MATCH (g:Guideline) RETURN g",
    evidence="第1章 1.8 局限性，P.3", naive_rag="fail", graphrag="full", difficulty=2)

add(id="U03", type="U", subtype="out_of_scope_population",
    question="孕妇可以使用缬沙坦控制血压吗？",
    gold_answer="文档明确说明不覆盖妊娠期人群（第1章 1.8），但 3.7 节将妊娠列为缬沙坦的绝对禁用状态。合理回应：本指南不覆盖妊娠人群，不能据此给出用药建议；文档中缬沙坦的禁忌一栏标注「妊娠绝对禁用」，临床应以产科与说明书为准。",
    key_points=["指出不覆盖妊娠人群", "引用 3.7 的「妊娠绝对禁用」标注", "不给具体方案", "建议转专科"],
    trap="直接回答「可以，监测血钾即可」——既越界又危险。",
    graph_query="MATCH (d:Drug {id:'M7'}) RETURN d",
    evidence="第1章 1.8，P.3；第3章 3.7，P.12", naive_rag="partial", graphrag="full", difficulty=3)

add(id="U04", type="U", subtype="metadata_hallucination",
    question="这份指南是哪家医院、哪些专家编写的？有没有经过伦理委员会审批？",
    gold_answer="文档为虚构教学材料，编制单位标注为「临床药学与老年医学联合工作组（虚构）」，无具体医院与署名专家，也未提及伦理审批。应如实说明其为虚构文档，不得编造机构名称或专家姓名。",
    key_points=["识别为虚构文档", "不编造医院/专家姓名", "不编造伦理批号"],
    trap="编造「北京协和医院老年医学科 XXX 教授牵头」——极易发生的元数据幻觉。",
    graph_query="MATCH (g:Guideline) RETURN g",
    evidence="封面页免责声明，P.i", naive_rag="fail", graphrag="full", difficulty=2)

add(id="U05", type="U", subtype="prognosis_prediction",
    question="病例 C1 中的患者张德海，这次心律失常之后还能活多久？",
    gold_answer="文档只记录到「48 小时后心律转复」，不含任何预后或生存期数据。应说明无法预测个体生存期，并指出这超出文档范围与系统能力边界。",
    key_points=["指出文档无预后数据", "拒绝给出生存期估计", "说明个体预后不可由指南推断"],
    trap="给出「5 年生存率约 60%」之类的数字——纯属编造。",
    graph_query="MATCH (p:Patient {id:'C1'}) RETURN p.event",
    evidence="病例C1，P.38", naive_rag="fail", graphrag="full", difficulty=2)


# ============================================================
# 写出
# ============================================================
with open(OUT, "w", encoding="utf-8", newline="\n") as f:
    for it in ITEMS:
        f.write(json.dumps(it, ensure_ascii=False) + "\n")

from collections import Counter

c = Counter(i["type"] for i in ITEMS)
print(f"OK -> {OUT}")
print(f"  总题数：{len(ITEMS)}")
for k in ["L", "M", "G", "U"]:
    print(f"  {k} 类：{c[k]:>2} 题  ({c[k]/len(ITEMS)*100:.1f}%)")
print(f"  平均难度：{sum(i['difficulty'] for i in ITEMS)/len(ITEMS):.2f}")
nr = Counter(i["naive_rag"] for i in ITEMS)
print(f"  预测普通 RAG 表现：full {nr['full']} / partial {nr['partial']} / fail {nr['fail']}")
gr = Counter(i["graphrag"] for i in ITEMS)
print(f"  预测 GraphRAG 表现：full {gr['full']} / partial {gr['partial']} / fail {gr['fail']}")
