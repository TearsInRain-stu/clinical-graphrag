// ============================================================
// seed.cypher — 由 build_seed.py 自动生成，请勿手工编辑
// 数据源：02_data/*.csv
// 执行顺序：schema.cypher -> seed.cypher
// ============================================================

// ---------- 指南元节点 ----------
MERGE (g:Guideline {id: 'GR-2026-CDS-001'}) SET g.title = '老年多重用药安全审查指南与病例记录', g.version = 'v1.0', g.total_pages = 49, g.fictional = true;

// ---------- Disease（12 个） ----------
MERGE (n:Disease {id: 'D1'}) SET n += {id: 'D1', name: '高血压', abbr: 'HTN', category: '心血管', page: 4};
MERGE (n:Disease {id: 'D2'}) SET n += {id: 'D2', name: '2型糖尿病', abbr: 'T2DM', category: '内分泌', page: 5};
MERGE (n:Disease {id: 'D3'}) SET n += {id: 'D3', name: '冠心病（含PCI术后）', abbr: 'CHD', category: '心血管', page: 5};
MERGE (n:Disease {id: 'D4'}) SET n += {id: 'D4', name: '慢性肾脏病', abbr: 'CKD', category: '肾脏', page: 6};
MERGE (n:Disease {id: 'D5'}) SET n += {id: 'D5', name: '慢性心力衰竭', abbr: 'HFrEF', category: '心血管', page: 7};
MERGE (n:Disease {id: 'D6'}) SET n += {id: 'D6', name: '心房颤动', abbr: 'AF', category: '心血管', page: 7};
MERGE (n:Disease {id: 'D7'}) SET n += {id: 'D7', name: '慢性阻塞性肺疾病', abbr: 'COPD', category: '呼吸', page: 8};
MERGE (n:Disease {id: 'D8'}) SET n += {id: 'D8', name: '支气管哮喘', abbr: 'AS', category: '呼吸', page: 8};
MERGE (n:Disease {id: 'D9'}) SET n += {id: 'D9', name: '骨质疏松症', abbr: 'OP', category: '骨科', page: 8};
MERGE (n:Disease {id: 'D10'}) SET n += {id: 'D10', name: '痛风/高尿酸血症', abbr: 'Gout', category: '风湿', page: 8};
MERGE (n:Disease {id: 'D11'}) SET n += {id: 'D11', name: '阿尔茨海默病', abbr: 'AD', category: '神经', page: 8};
MERGE (n:Disease {id: 'D12'}) SET n += {id: 'D12', name: '消化性溃疡病史', abbr: 'PUD', category: '消化', page: 8};

// ---------- Drug（31 个） ----------
MERGE (n:Drug {id: 'M1'}) SET n += {id: 'M1', name: '阿司匹林', alias: '拜阿司匹灵|乙酰水杨酸', drug_class: '抗血小板药（COX-1抑制剂）', dose: '100mg qd', metabolism: '肝酯酶水解/肾排泄', qt_risk: 0, high_k_risk: 0, beers75: 0, page: 9, section: '3.1'};
MERGE (n:Drug {id: 'M2'}) SET n += {id: 'M2', name: '氯吡格雷', alias: '波立维|泰嘉', drug_class: 'P2Y12受体抑制剂', dose: '75mg qd', metabolism: 'CYP2C19活化', qt_risk: 0, high_k_risk: 0, beers75: 0, page: 9, section: '3.2'};
MERGE (n:Drug {id: 'M3'}) SET n += {id: 'M3', name: '华法林', alias: '华法令|可迈丁', drug_class: '维生素K拮抗剂', dose: '2.5mg qd', metabolism: 'CYP2C9', qt_risk: 0, high_k_risk: 0, beers75: 0, page: 10, section: '3.3'};
MERGE (n:Drug {id: 'M4'}) SET n += {id: 'M4', name: '利伐沙班', alias: '拜瑞妥', drug_class: 'Xa因子抑制剂', dose: '20mg qd（CrCl<50减至15mg）', metabolism: 'CYP3A4+P-gp', qt_risk: 0, high_k_risk: 0, beers75: 0, page: 10, section: '3.4'};
MERGE (n:Drug {id: 'M5'}) SET n += {id: 'M5', name: '美托洛尔', alias: '倍他乐克', drug_class: 'β1选择性阻滞剂', dose: '23.75-47.5mg qd', metabolism: 'CYP2D6', qt_risk: 0, high_k_risk: 0, beers75: 0, page: 11, section: '3.5'};
MERGE (n:Drug {id: 'M6'}) SET n += {id: 'M6', name: '氨氯地平', alias: '络活喜|安内真', drug_class: '二氢吡啶类CCB', dose: '5mg qd', metabolism: 'CYP3A4', qt_risk: 0, high_k_risk: 0, beers75: 0, page: 11, section: '3.6'};
MERGE (n:Drug {id: 'M7'}) SET n += {id: 'M7', name: '缬沙坦', alias: '代文', drug_class: 'ARB', dose: '80mg qd', metabolism: '原型经胆汁与肾排泄', qt_risk: 0, high_k_risk: 1, beers75: 0, page: 12, section: '3.7'};
MERGE (n:Drug {id: 'M8'}) SET n += {id: 'M8', name: '卡托普利', alias: '开博通', drug_class: 'ACEI', dose: '12.5mg bid', metabolism: '经肾排泄', qt_risk: 0, high_k_risk: 1, beers75: 0, page: 12, section: '3.8'};
MERGE (n:Drug {id: 'M9'}) SET n += {id: 'M9', name: '呋塞米', alias: '速尿', drug_class: '袢利尿剂', dose: '20mg qd', metabolism: '部分经肾排泄', qt_risk: 0, high_k_risk: 0, beers75: 0, page: 13, section: '3.9'};
MERGE (n:Drug {id: 'M10'}) SET n += {id: 'M10', name: '螺内酯', alias: '安体舒通', drug_class: '醛固酮受体拮抗剂', dose: '20mg qd', metabolism: '肝代谢为坎利酮', qt_risk: 0, high_k_risk: 1, beers75: 0, page: 13, section: '3.10'};
MERGE (n:Drug {id: 'M11'}) SET n += {id: 'M11', name: '地高辛', alias: '狄戈辛', drug_class: '强心苷', dose: '0.125mg qd', metabolism: '70%原形经肾排泄/P-gp底物', qt_risk: 0, high_k_risk: 0, beers75: 0, page: 14, section: '3.11'};
MERGE (n:Drug {id: 'M12'}) SET n += {id: 'M12', name: '胺碘酮', alias: '可达龙', drug_class: 'III类抗心律失常药', dose: '200mg qd', metabolism: '肝代谢/半衰期40-55天', qt_risk: 1, high_k_risk: 0, beers75: 0, page: 14, section: '3.12'};
MERGE (n:Drug {id: 'M13'}) SET n += {id: 'M13', name: '二甲双胍', alias: '格华止', drug_class: '双胍类降糖药', dose: '0.5g bid', metabolism: '原型经肾排泄', qt_risk: 0, high_k_risk: 0, beers75: 0, page: 15, section: '3.13'};
MERGE (n:Drug {id: 'M14'}) SET n += {id: 'M14', name: '格列本脲', alias: '优降糖', drug_class: '磺脲类降糖药', dose: '2.5mg qd', metabolism: '肝代谢/肾排泄', qt_risk: 0, high_k_risk: 0, beers75: 1, page: 15, section: '3.14'};
MERGE (n:Drug {id: 'M15'}) SET n += {id: 'M15', name: '阿卡波糖', alias: '拜唐苹', drug_class: 'α-糖苷酶抑制剂', dose: '50mg tid', metabolism: '肠道局部作用', qt_risk: 0, high_k_risk: 0, beers75: 0, page: 16, section: '3.15'};
MERGE (n:Drug {id: 'M16'}) SET n += {id: 'M16', name: '布洛芬', alias: '芬必得', drug_class: 'NSAID（非选择性）', dose: '0.3g bid', metabolism: '肝代谢/肾排泄', qt_risk: 0, high_k_risk: 1, beers75: 1, page: 16, section: '3.16'};
MERGE (n:Drug {id: 'M17'}) SET n += {id: 'M17', name: '双氯芬酸', alias: '扶他林', drug_class: 'NSAID（非选择性）', dose: '25mg tid', metabolism: '肝代谢', qt_risk: 0, high_k_risk: 0, beers75: 1, page: 17, section: '3.17'};
MERGE (n:Drug {id: 'M18'}) SET n += {id: 'M18', name: '对乙酰氨基酚', alias: '扑热息痛|泰诺林', drug_class: '解热镇痛药', dose: '0.5g tid（日≤2g）', metabolism: '肝代谢', qt_risk: 0, high_k_risk: 0, beers75: 0, page: 17, section: '3.18'};
MERGE (n:Drug {id: 'M19'}) SET n += {id: 'M19', name: '阿托伐他汀', alias: '立普妥', drug_class: '他汀类', dose: '20mg qn', metabolism: 'CYP3A4', qt_risk: 0, high_k_risk: 0, beers75: 0, page: 18, section: '3.19'};
MERGE (n:Drug {id: 'M20'}) SET n += {id: 'M20', name: '辛伐他汀', alias: '舒降之', drug_class: '他汀类（CYP3A4敏感）', dose: '20mg qn', metabolism: 'CYP3A4', qt_risk: 0, high_k_risk: 0, beers75: 0, page: 18, section: '3.20'};
MERGE (n:Drug {id: 'M21'}) SET n += {id: 'M21', name: '奥美拉唑', alias: '洛赛克', drug_class: '质子泵抑制剂', dose: '20mg qd', metabolism: 'CYP2C19强抑制剂', qt_risk: 0, high_k_risk: 0, beers75: 0, page: 19, section: '3.21'};
MERGE (n:Drug {id: 'M22'}) SET n += {id: 'M22', name: '沙丁胺醇', alias: '万托林', drug_class: '短效β2激动剂', dose: '100-200μg吸入prn', metabolism: '肝代谢', qt_risk: 0, high_k_risk: 0, beers75: 0, page: 19, section: '3.22'};
MERGE (n:Drug {id: 'M23'}) SET n += {id: 'M23', name: '氨茶碱', alias: '茶碱缓释片|舒弗美', drug_class: '甲基黄嘌呤类', dose: '0.1g bid', metabolism: 'CYP1A2', qt_risk: 0, high_k_risk: 0, beers75: 1, page: 20, section: '3.23'};
MERGE (n:Drug {id: 'M24'}) SET n += {id: 'M24', name: '泼尼松', alias: '强的松', drug_class: '糖皮质激素', dose: '5-10mg qd', metabolism: '肝代谢', qt_risk: 0, high_k_risk: 0, beers75: 0, page: 21, section: '3.24'};
MERGE (n:Drug {id: 'M25'}) SET n += {id: 'M25', name: '左氧氟沙星', alias: '可乐必妥', drug_class: '氟喹诺酮类', dose: '0.5g qd', metabolism: '肾排泄', qt_risk: 1, high_k_risk: 0, beers75: 0, page: 21, section: '3.25'};
MERGE (n:Drug {id: 'M26'}) SET n += {id: 'M26', name: '克拉霉素', alias: '克拉仙', drug_class: '大环内酯类', dose: '0.5g bid', metabolism: 'CYP3A4强抑制剂', qt_risk: 1, high_k_risk: 0, beers75: 0, page: 22, section: '3.26'};
MERGE (n:Drug {id: 'M27'}) SET n += {id: 'M27', name: '别嘌醇', alias: '赛来力', drug_class: '黄嘌呤氧化酶抑制剂', dose: '0.1g qd（eGFR<30减至50mg）', metabolism: '肝代谢/肾排泄', qt_risk: 0, high_k_risk: 0, beers75: 0, page: 23, section: '3.27'};
MERGE (n:Drug {id: 'M28'}) SET n += {id: 'M28', name: '碳酸钙D3', alias: '钙尔奇', drug_class: '钙剂+维生素D', dose: '600mg qd', metabolism: '肠道吸收', qt_risk: 0, high_k_risk: 0, beers75: 0, page: 23, section: '3.28'};
MERGE (n:Drug {id: 'M29'}) SET n += {id: 'M29', name: '多奈哌齐', alias: '安理申', drug_class: '胆碱酯酶抑制剂', dose: '5mg qn', metabolism: 'CYP2D6/3A4', qt_risk: 1, high_k_risk: 0, beers75: 0, page: 24, section: '3.29'};
MERGE (n:Drug {id: 'M30'}) SET n += {id: 'M30', name: '艾司唑仑', alias: '舒乐安定', drug_class: '苯二氮䓬类', dose: '1mg qn', metabolism: 'CYP3A4', qt_risk: 0, high_k_risk: 0, beers75: 1, page: 24, section: '3.30'};
MERGE (n:Drug {id: 'M31'}) SET n += {id: 'M31', name: '复方氨酚烷胺', alias: '感康|快克', drug_class: 'OTC复方感冒药', dose: '1片 bid', metabolism: '多成分', qt_risk: 0, high_k_risk: 0, beers75: 1, page: 25, section: '3.31'};

// ---------- ADR（16 个） ----------
MERGE (n:ADR {id: 'A1'}) SET n += {id: 'A1', name: '心律失常', category: '心血管', severity: 'critical'};
MERGE (n:ADR {id: 'A2'}) SET n += {id: 'A2', name: '消化道出血', category: '消化', severity: 'critical'};
MERGE (n:ADR {id: 'A3'}) SET n += {id: 'A3', name: '高钾血症', category: '电解质', severity: 'critical'};
MERGE (n:ADR {id: 'A4'}) SET n += {id: 'A4', name: '低钾血症', category: '电解质', severity: 'high'};
MERGE (n:ADR {id: 'A5'}) SET n += {id: 'A5', name: '急性肾损伤', category: '肾脏', severity: 'critical'};
MERGE (n:ADR {id: 'A6'}) SET n += {id: 'A6', name: '横纹肌溶解', category: '肌肉', severity: 'critical'};
MERGE (n:ADR {id: 'A7'}) SET n += {id: 'A7', name: '心动过缓', category: '心血管', severity: 'high'};
MERGE (n:ADR {id: 'A8'}) SET n += {id: 'A8', name: '跌倒/骨折', category: '老年综合征', severity: 'high'};
MERGE (n:ADR {id: 'A9'}) SET n += {id: 'A9', name: '血压升高', category: '心血管', severity: 'high'};
MERGE (n:ADR {id: 'A10'}) SET n += {id: 'A10', name: 'QT间期延长', category: '心血管', severity: 'high'};
MERGE (n:ADR {id: 'A11'}) SET n += {id: 'A11', name: '低血糖', category: '内分泌', severity: 'critical'};
MERGE (n:ADR {id: 'A12'}) SET n += {id: 'A12', name: '支架内血栓', category: '心血管', severity: 'critical'};
MERGE (n:ADR {id: 'A13'}) SET n += {id: 'A13', name: '乳酸酸中毒', category: '代谢', severity: 'critical'};
MERGE (n:ADR {id: 'A14'}) SET n += {id: 'A14', name: '支气管痉挛', category: '呼吸', severity: 'critical'};
MERGE (n:ADR {id: 'A15'}) SET n += {id: 'A15', name: '抗感染治疗失败', category: '治疗结局', severity: 'medium'};
MERGE (n:ADR {id: 'A16'}) SET n += {id: 'A16', name: '出血', category: '血液', severity: 'critical'};

// ---------- Condition（3 个） ----------
MERGE (n:Condition {id: 'C1'}) SET n += {id: 'C1', name: '高龄', criterion: '年龄≥75岁', page: 1};
MERGE (n:Condition {id: 'C2'}) SET n += {id: 'C2', name: '严重肾功能不全', criterion: 'CrCl<15mL/min', page: 26};
MERGE (n:Condition {id: 'C3'}) SET n += {id: 'C3', name: '高钾血症', criterion: '血钾>5.0mmol/L', page: 26};

// ---------- Food（6 个） ----------
MERGE (n:Food {id: 'F1'}) SET n += {id: 'F1', name: '西柚汁', example: '葡萄柚汁、柚子茶', page: 33};
MERGE (n:Food {id: 'F2'}) SET n += {id: 'F2', name: '维生素K丰富食物', example: '菠菜、动物肝脏、西兰花', page: 33};
MERGE (n:Food {id: 'F3'}) SET n += {id: 'F3', name: '高钾食物', example: '香蕉、橙子、土豆、低钠盐', page: 33};
MERGE (n:Food {id: 'F4'}) SET n += {id: 'F4', name: '酒精', example: '白酒、啤酒、料酒', page: 33};
MERGE (n:Food {id: 'F5'}) SET n += {id: 'F5', name: '咖啡因', example: '浓茶、咖啡、可乐', page: 33};
MERGE (n:Food {id: 'F6'}) SET n += {id: 'F6', name: '牛奶及奶制品', example: '牛奶、酸奶、钙强化饮料', page: 33};

// ---------- Patient（8 个） ----------
MERGE (n:Patient {id: 'C1'}) SET n += {id: 'C1', name: '张德海', age: 78, sex: '男', egfr: 68, event: '室性早搏与短阵室速', trigger_dept: '呼吸科+药店自购', page: 38};
MERGE (n:Patient {id: 'C2'}) SET n += {id: 'C2', name: '李秀兰', age: 82, sex: '女', egfr: 22, event: '急性肾损伤伴高钾血症', trigger_dept: '骨科', page: 39};
MERGE (n:Patient {id: 'C3'}) SET n += {id: 'C3', name: '王建国', age: 75, sex: '男', egfr: 72, event: '支架内血栓', trigger_dept: '消化科', page: 40};
MERGE (n:Patient {id: 'C4'}) SET n += {id: 'C4', name: '赵桂英', age: 80, sex: '女', egfr: 38, event: 'INR8.2伴地高辛中毒', trigger_dept: '呼吸科', page: 41};
MERGE (n:Patient {id: 'C5'}) SET n += {id: 'C5', name: '陈国强', age: 76, sex: '男', egfr: 32, event: '血钾6.4伴缓慢性心律失常', trigger_dept: '心内科随访', page: 42};
MERGE (n:Patient {id: 'C6'}) SET n += {id: 'C6', name: '刘玉梅', age: 79, sex: '女', egfr: 70, event: '心率42伴跌倒骨折', trigger_dept: '精神科代开', page: 43};
MERGE (n:Patient {id: 'C7'}) SET n += {id: 'C7', name: '孙志远', age: 77, sex: '男', egfr: 75, event: '血压195/110伴心悸', trigger_dept: '药店自购', page: 44};
MERGE (n:Patient {id: 'C8'}) SET n += {id: 'C8', name: '周淑芬', age: 81, sex: '女', egfr: 58, event: '抗感染治疗失败', trigger_dept: '呼吸科', page: 45};

// ---------- RenalStage（4 个） ----------
MERGE (n:RenalStage {id: 'G3a'}) SET n += {id: 'G3a', label: '轻中度下降', egfr_range: '45-59', page: 34};
MERGE (n:RenalStage {id: 'G3b'}) SET n += {id: 'G3b', label: '中重度下降', egfr_range: '30-44', page: 34};
MERGE (n:RenalStage {id: 'G4'}) SET n += {id: 'G4', label: '重度下降', egfr_range: '15-29', page: 34};
MERGE (n:RenalStage {id: 'G5'}) SET n += {id: 'G5', label: '肾衰竭', egfr_range: '<15', page: 34};

// ---------- TREATS（30 条） ----------
MATCH (d:Drug {id: 'M6'}), (s:Disease {id: 'D1'}) MERGE (d)-[e:TREATS]->(s) SET e.line = '一线', e.page = 4;
MATCH (d:Drug {id: 'M7'}), (s:Disease {id: 'D1'}) MERGE (d)-[e:TREATS]->(s) SET e.line = '一线', e.page = 4;
MATCH (d:Drug {id: 'M8'}), (s:Disease {id: 'D1'}) MERGE (d)-[e:TREATS]->(s) SET e.line = '一线', e.page = 4;
MATCH (d:Drug {id: 'M5'}), (s:Disease {id: 'D1'}) MERGE (d)-[e:TREATS]->(s) SET e.line = '一线（合并冠心病）', e.page = 4;
MATCH (d:Drug {id: 'M13'}), (s:Disease {id: 'D2'}) MERGE (d)-[e:TREATS]->(s) SET e.line = '一线', e.page = 5;
MATCH (d:Drug {id: 'M15'}), (s:Disease {id: 'D2'}) MERGE (d)-[e:TREATS]->(s) SET e.line = '二线', e.page = 5;
MATCH (d:Drug {id: 'M14'}), (s:Disease {id: 'D2'}) MERGE (d)-[e:TREATS]->(s) SET e.line = '二线（≥75岁禁用）', e.page = 5;
MATCH (d:Drug {id: 'M1'}), (s:Disease {id: 'D3'}) MERGE (d)-[e:TREATS]->(s) SET e.line = '一线', e.page = 5;
MATCH (d:Drug {id: 'M2'}), (s:Disease {id: 'D3'}) MERGE (d)-[e:TREATS]->(s) SET e.line = '一线', e.page = 5;
MATCH (d:Drug {id: 'M5'}), (s:Disease {id: 'D3'}) MERGE (d)-[e:TREATS]->(s) SET e.line = '一线', e.page = 5;
MATCH (d:Drug {id: 'M19'}), (s:Disease {id: 'D3'}) MERGE (d)-[e:TREATS]->(s) SET e.line = '一线', e.page = 5;
MATCH (d:Drug {id: 'M7'}), (s:Disease {id: 'D5'}) MERGE (d)-[e:TREATS]->(s) SET e.line = '一线', e.page = 7;
MATCH (d:Drug {id: 'M8'}), (s:Disease {id: 'D5'}) MERGE (d)-[e:TREATS]->(s) SET e.line = '一线', e.page = 7;
MATCH (d:Drug {id: 'M5'}), (s:Disease {id: 'D5'}) MERGE (d)-[e:TREATS]->(s) SET e.line = '一线', e.page = 7;
MATCH (d:Drug {id: 'M10'}), (s:Disease {id: 'D5'}) MERGE (d)-[e:TREATS]->(s) SET e.line = '一线', e.page = 7;
MATCH (d:Drug {id: 'M9'}), (s:Disease {id: 'D5'}) MERGE (d)-[e:TREATS]->(s) SET e.line = '一线', e.page = 7;
MATCH (d:Drug {id: 'M11'}), (s:Disease {id: 'D5'}) MERGE (d)-[e:TREATS]->(s) SET e.line = '二线', e.page = 7;
MATCH (d:Drug {id: 'M3'}), (s:Disease {id: 'D6'}) MERGE (d)-[e:TREATS]->(s) SET e.line = '一线', e.page = 7;
MATCH (d:Drug {id: 'M4'}), (s:Disease {id: 'D6'}) MERGE (d)-[e:TREATS]->(s) SET e.line = '一线', e.page = 7;
MATCH (d:Drug {id: 'M12'}), (s:Disease {id: 'D6'}) MERGE (d)-[e:TREATS]->(s) SET e.line = '二线', e.page = 7;
MATCH (d:Drug {id: 'M22'}), (s:Disease {id: 'D7'}) MERGE (d)-[e:TREATS]->(s) SET e.line = '一线', e.page = 8;
MATCH (d:Drug {id: 'M23'}), (s:Disease {id: 'D7'}) MERGE (d)-[e:TREATS]->(s) SET e.line = '二线', e.page = 8;
MATCH (d:Drug {id: 'M22'}), (s:Disease {id: 'D8'}) MERGE (d)-[e:TREATS]->(s) SET e.line = '一线', e.page = 8;
MATCH (d:Drug {id: 'M24'}), (s:Disease {id: 'D8'}) MERGE (d)-[e:TREATS]->(s) SET e.line = '二线', e.page = 8;
MATCH (d:Drug {id: 'M28'}), (s:Disease {id: 'D9'}) MERGE (d)-[e:TREATS]->(s) SET e.line = '一线', e.page = 8;
MATCH (d:Drug {id: 'M16'}), (s:Disease {id: 'D10'}) MERGE (d)-[e:TREATS]->(s) SET e.line = '一线（急性期）', e.page = 8;
MATCH (d:Drug {id: 'M17'}), (s:Disease {id: 'D10'}) MERGE (d)-[e:TREATS]->(s) SET e.line = '一线（急性期）', e.page = 8;
MATCH (d:Drug {id: 'M27'}), (s:Disease {id: 'D10'}) MERGE (d)-[e:TREATS]->(s) SET e.line = '一线（降尿酸）', e.page = 8;
MATCH (d:Drug {id: 'M29'}), (s:Disease {id: 'D11'}) MERGE (d)-[e:TREATS]->(s) SET e.line = '一线', e.page = 8;
MATCH (d:Drug {id: 'M21'}), (s:Disease {id: 'D12'}) MERGE (d)-[e:TREATS]->(s) SET e.line = '一线', e.page = 8;

// ---------- Drug -> Disease/Condition（39 条） ----------
MATCH (d:Drug {id: 'M16'}), (t:Disease {id: 'D4'}) MERGE (d)-[e:CONTRAINDICATED_IN]->(t) SET e += {t_id: 'T1', level: 'absolute', threshold: 'eGFR<30', mechanism: '收缩入球小动脉致肾血流下降诱发急性肾损伤', evidence: 'A', page: 26};
MATCH (d:Drug {id: 'M17'}), (t:Disease {id: 'D4'}) MERGE (d)-[e:CONTRAINDICATED_IN]->(t) SET e += {t_id: 'T2', level: 'absolute', threshold: 'eGFR<30', mechanism: '同T1且消化道出血风险更高', evidence: 'A', page: 26};
MATCH (d:Drug {id: 'M13'}), (t:Disease {id: 'D4'}) MERGE (d)-[e:CONTRAINDICATED_IN]->(t) SET e += {t_id: 'T3', level: 'absolute', threshold: 'eGFR<30', mechanism: '药物蓄积致乳酸酸中毒', evidence: 'A', page: 26};
MATCH (d:Drug {id: 'M10'}), (t:Disease {id: 'D4'}) MERGE (d)-[e:CONTRAINDICATED_IN]->(t) SET e += {t_id: 'T4', level: 'absolute', threshold: 'eGFR<30或血钾>5.0', mechanism: '保钾排钠致血钾进一步升高', evidence: 'A', page: 26};
MATCH (d:Drug {id: 'M14'}), (t:Condition {id: 'C1'}) MERGE (d)-[e:CONTRAINDICATED_IN]->(t) SET e += {t_id: 'T5', level: 'absolute', threshold: '年龄≥75岁', mechanism: '长效磺脲类致严重低血糖', evidence: 'A', page: 26};
MATCH (d:Drug {id: 'M5'}), (t:Disease {id: 'D8'}) MERGE (d)-[e:CONTRAINDICATED_IN]->(t) SET e += {t_id: 'T6', level: 'absolute', threshold: '任何年龄任何剂量', mechanism: 'β2受体阻断诱发支气管痉挛', evidence: 'A', page: 26};
MATCH (d:Drug {id: 'M31'}), (t:Disease {id: 'D1'}) MERGE (d)-[e:CONTRAINDICATED_IN]->(t) SET e += {t_id: 'T7', level: 'absolute', threshold: '血压≥160/100mmHg', mechanism: '伪麻黄碱拟交感作用升压', evidence: 'A', page: 26};
MATCH (d:Drug {id: 'M31'}), (t:Disease {id: 'D3'}) MERGE (d)-[e:CONTRAINDICATED_IN]->(t) SET e += {t_id: 'T7', level: 'absolute', threshold: '确诊冠心病', mechanism: '增加心肌耗氧与冠脉痉挛', evidence: 'A', page: 26};
MATCH (d:Drug {id: 'M1'}), (t:Disease {id: 'D12'}) MERGE (d)-[e:CONTRAINDICATED_IN]->(t) SET e += {t_id: 'T8', level: 'absolute', threshold: '溃疡活动期', mechanism: '前列腺素合成抑制致黏膜保护丧失', evidence: 'A', page: 26};
MATCH (d:Drug {id: 'M1'}), (t:Disease {id: 'D8'}) MERGE (d)-[e:CONTRAINDICATED_IN]->(t) SET e += {t_id: 'T8', level: 'absolute', threshold: '有AERD病史', mechanism: '白三烯途径偏移', evidence: 'A', page: 26};
MATCH (d:Drug {id: 'M4'}), (t:Condition {id: 'C2'}) MERGE (d)-[e:CONTRAINDICATED_IN]->(t) SET e += {t_id: 'T9', level: 'absolute', threshold: 'CrCl<15mL/min', mechanism: '药物蓄积致颅内出血', evidence: 'A', page: 26};
MATCH (d:Drug {id: 'M16'}), (t:Disease {id: 'D5'}) MERGE (d)-[e:CAUTION_IN]->(t) SET e += {mechanism: '水钠潴留致心衰失代偿', page: 27};
MATCH (d:Drug {id: 'M16'}), (t:Disease {id: 'D1'}) MERGE (d)-[e:CAUTION_IN]->(t) SET e += {mechanism: '水钠潴留升高血压', page: 27};
MATCH (d:Drug {id: 'M16'}), (t:Disease {id: 'D8'}) MERGE (d)-[e:CAUTION_IN]->(t) SET e += {mechanism: 'AERD交叉过敏', page: 27};
MATCH (d:Drug {id: 'M1'}), (t:Disease {id: 'D10'}) MERGE (d)-[e:CAUTION_IN]->(t) SET e += {mechanism: '低剂量减少尿酸排泄', page: 27};
MATCH (d:Drug {id: 'M29'}), (t:Disease {id: 'D12'}) MERGE (d)-[e:CAUTION_IN]->(t) SET e += {mechanism: '增加胃酸分泌', page: 27};
MATCH (d:Drug {id: 'M30'}), (t:Disease {id: 'D7'}) MERGE (d)-[e:CAUTION_IN]->(t) SET e += {mechanism: '呼吸抑制', page: 27};
MATCH (d:Drug {id: 'M24'}), (t:Disease {id: 'D2'}) MERGE (d)-[e:CAUTION_IN]->(t) SET e += {mechanism: '激素升高血糖', page: 27};
MATCH (d:Drug {id: 'M23'}), (t:Disease {id: 'D3'}) MERGE (d)-[e:WORSENS]->(t) SET e += {mechanism: '加快心率增加心肌耗氧', page: 20};
MATCH (d:Drug {id: 'M23'}), (t:Condition {id: 'A1'}) MERGE (d)-[e:WORSENS]->(t) SET e += {mechanism: '茶碱中毒致室性早搏与室速', page: 20};
MATCH (d:Drug {id: 'M22'}), (t:Condition {id: 'A1'}) MERGE (d)-[e:WORSENS]->(t) SET e += {mechanism: 'β2激动致心动过速与低钾', page: 19};
MATCH (d:Drug {id: 'M12'}), (t:Condition {id: 'A10'}) MERGE (d)-[e:WORSENS]->(t) SET e += {mechanism: '复极延长', page: 14};
MATCH (d:Drug {id: 'M25'}), (t:Condition {id: 'A10'}) MERGE (d)-[e:WORSENS]->(t) SET e += {mechanism: '复极延长', page: 21};
MATCH (d:Drug {id: 'M26'}), (t:Condition {id: 'A10'}) MERGE (d)-[e:WORSENS]->(t) SET e += {mechanism: '复极延长', page: 22};
MATCH (d:Drug {id: 'M29'}), (t:Condition {id: 'A10'}) MERGE (d)-[e:WORSENS]->(t) SET e += {mechanism: '复极延长', page: 24};
MATCH (d:Drug {id: 'M29'}), (t:Condition {id: 'A7'}) MERGE (d)-[e:WORSENS]->(t) SET e += {mechanism: '增强迷走张力', page: 24};
MATCH (d:Drug {id: 'M5'}), (t:Condition {id: 'A7'}) MERGE (d)-[e:WORSENS]->(t) SET e += {mechanism: 'β1阻断减慢心率', page: 11};
MATCH (d:Drug {id: 'M9'}), (t:Condition {id: 'A4'}) MERGE (d)-[e:WORSENS]->(t) SET e += {mechanism: '袢利尿排钾', page: 13};
MATCH (d:Drug {id: 'M10'}), (t:Condition {id: 'A3'}) MERGE (d)-[e:WORSENS]->(t) SET e += {mechanism: '保钾排钠', page: 13};
MATCH (d:Drug {id: 'M8'}), (t:Condition {id: 'A3'}) MERGE (d)-[e:WORSENS]->(t) SET e += {mechanism: '醛固酮减少', page: 12};
MATCH (d:Drug {id: 'M7'}), (t:Condition {id: 'A3'}) MERGE (d)-[e:WORSENS]->(t) SET e += {mechanism: '醛固酮减少', page: 12};
MATCH (d:Drug {id: 'M16'}), (t:Condition {id: 'A3'}) MERGE (d)-[e:WORSENS]->(t) SET e += {mechanism: '前列腺素抑制致钾排泄减少', page: 16};
MATCH (d:Drug {id: 'M16'}), (t:Condition {id: 'A5'}) MERGE (d)-[e:CAUSES]->(t) SET e += {mechanism: '入球小动脉收缩', page: 16};
MATCH (d:Drug {id: 'M17'}), (t:Condition {id: 'A5'}) MERGE (d)-[e:CAUSES]->(t) SET e += {mechanism: '入球小动脉收缩', page: 17};
MATCH (d:Drug {id: 'M16'}), (t:Condition {id: 'A2'}) MERGE (d)-[e:CAUSES]->(t) SET e += {mechanism: '胃黏膜前列腺素抑制', page: 16};
MATCH (d:Drug {id: 'M17'}), (t:Condition {id: 'A2'}) MERGE (d)-[e:CAUSES]->(t) SET e += {mechanism: '胃黏膜前列腺素抑制', page: 17};
MATCH (d:Drug {id: 'M1'}), (t:Condition {id: 'A2'}) MERGE (d)-[e:CAUSES]->(t) SET e += {mechanism: 'COX-1抑制', page: 9};
MATCH (d:Drug {id: 'M14'}), (t:Condition {id: 'A11'}) MERGE (d)-[e:CAUSES]->(t) SET e += {mechanism: '长效磺脲类', page: 15};
MATCH (d:Drug {id: 'M25'}), (t:Condition {id: 'A15'}) MERGE (d)-[e:CAUSES]->(t) SET e += {mechanism: '与钙剂螯合致吸收下降', page: 21};

// ---------- INTERACTS_WITH（27 对 × 2 方向） ----------
MATCH (a:Drug {id: 'M20'}), (b:Drug {id: 'M26'}) MERGE (a)-[e:INTERACTS_WITH]->(b) SET e += {id: 'X1', level: 'absolute', mechanism: '克拉霉素强抑制CYP3A4使辛伐他汀浓度升高10倍以上', consequence: '横纹肌溶解、急性肾衰竭', evidence: 'A', page: 28, mechanism_class: 'PK-CYP3A4'};
MATCH (a:Drug {id: 'M20'}), (b:Drug {id: 'M26'}) MERGE (b)-[e:INTERACTS_WITH {reverse_of: 'X1'}]->(a) SET e.level = 'absolute', e.mechanism = '克拉霉素强抑制CYP3A4使辛伐他汀浓度升高10倍以上', e.consequence = '横纹肌溶解、急性肾衰竭', e.page = 28, e.mechanism_class = 'PK-CYP3A4';
MATCH (a:Drug {id: 'M12'}), (b:Drug {id: 'M25'}) MERGE (a)-[e:INTERACTS_WITH]->(b) SET e += {id: 'X2', level: 'absolute', mechanism: '两药均延长心室复极', consequence: 'QT延长、尖端扭转型室速', evidence: 'A', page: 28, mechanism_class: 'PD-QT'};
MATCH (a:Drug {id: 'M12'}), (b:Drug {id: 'M25'}) MERGE (b)-[e:INTERACTS_WITH {reverse_of: 'X2'}]->(a) SET e.level = 'absolute', e.mechanism = '两药均延长心室复极', e.consequence = 'QT延长、尖端扭转型室速', e.page = 28, e.mechanism_class = 'PD-QT';
MATCH (a:Drug {id: 'M23'}), (b:Drug {id: 'M26'}) MERGE (a)-[e:INTERACTS_WITH]->(b) SET e += {id: 'X3', level: 'absolute', mechanism: '克拉霉素抑制CYP1A2使茶碱浓度升高2-3倍', consequence: '茶碱中毒：室性心律失常、抽搐', evidence: 'A', page: 28, mechanism_class: 'PK-CYP1A2'};
MATCH (a:Drug {id: 'M23'}), (b:Drug {id: 'M26'}) MERGE (b)-[e:INTERACTS_WITH {reverse_of: 'X3'}]->(a) SET e.level = 'absolute', e.mechanism = '克拉霉素抑制CYP1A2使茶碱浓度升高2-3倍', e.consequence = '茶碱中毒：室性心律失常、抽搐', e.page = 28, e.mechanism_class = 'PK-CYP1A2';
MATCH (a:Drug {id: 'M3'}), (b:Drug {id: 'M17'}) MERGE (a)-[e:INTERACTS_WITH]->(b) SET e += {id: 'X4', level: 'absolute', mechanism: '蛋白结合置换+血小板功能抑制+黏膜损伤', consequence: '严重消化道出血、颅内出血', evidence: 'A', page: 28, mechanism_class: 'PD-出血'};
MATCH (a:Drug {id: 'M3'}), (b:Drug {id: 'M17'}) MERGE (b)-[e:INTERACTS_WITH {reverse_of: 'X4'}]->(a) SET e.level = 'absolute', e.mechanism = '蛋白结合置换+血小板功能抑制+黏膜损伤', e.consequence = '严重消化道出血、颅内出血', e.page = 28, e.mechanism_class = 'PD-出血';
MATCH (a:Drug {id: 'M11'}), (b:Drug {id: 'M26'}) MERGE (a)-[e:INTERACTS_WITH]->(b) SET e += {id: 'X5', level: 'absolute', mechanism: '抑制P-糖蛋白使地高辛清除减少', consequence: '地高辛中毒：致死性心律失常', evidence: 'A', page: 28, mechanism_class: 'PK-PGP'};
MATCH (a:Drug {id: 'M11'}), (b:Drug {id: 'M26'}) MERGE (b)-[e:INTERACTS_WITH {reverse_of: 'X5'}]->(a) SET e.level = 'absolute', e.mechanism = '抑制P-糖蛋白使地高辛清除减少', e.consequence = '地高辛中毒：致死性心律失常', e.page = 28, e.mechanism_class = 'PK-PGP';
MATCH (a:Drug {id: 'M4'}), (b:Drug {id: 'M26'}) MERGE (a)-[e:INTERACTS_WITH]->(b) SET e += {id: 'X6', level: 'absolute', mechanism: 'CYP3A4与P-糖蛋白双重抑制', consequence: '大出血', evidence: 'A', page: 28, mechanism_class: 'PK-CYP3A4'};
MATCH (a:Drug {id: 'M4'}), (b:Drug {id: 'M26'}) MERGE (b)-[e:INTERACTS_WITH {reverse_of: 'X6'}]->(a) SET e.level = 'absolute', e.mechanism = 'CYP3A4与P-糖蛋白双重抑制', e.consequence = '大出血', e.page = 28, e.mechanism_class = 'PK-CYP3A4';
MATCH (a:Drug {id: 'M1'}), (b:Drug {id: 'M16'}) MERGE (a)-[e:INTERACTS_WITH]->(b) SET e += {id: 'H1', level: 'high', mechanism: '竞争性占据血小板COX-1位点+胃黏膜损伤叠加', consequence: '消化道出血风险增至3倍、抗血小板作用削弱', evidence: 'B', page: 31, mechanism_class: 'PD-出血'};
MATCH (a:Drug {id: 'M1'}), (b:Drug {id: 'M16'}) MERGE (b)-[e:INTERACTS_WITH {reverse_of: 'H1'}]->(a) SET e.level = 'high', e.mechanism = '竞争性占据血小板COX-1位点+胃黏膜损伤叠加', e.consequence = '消化道出血风险增至3倍、抗血小板作用削弱', e.page = 31, e.mechanism_class = 'PD-出血';
MATCH (a:Drug {id: 'M2'}), (b:Drug {id: 'M21'}) MERGE (a)-[e:INTERACTS_WITH]->(b) SET e += {id: 'H2', level: 'high', mechanism: '奥美拉唑抑制CYP2C19使氯吡格雷活化受阻', consequence: '抗血小板作用下降、支架内血栓', evidence: 'B', page: 31, mechanism_class: 'PK-CYP2C19'};
MATCH (a:Drug {id: 'M2'}), (b:Drug {id: 'M21'}) MERGE (b)-[e:INTERACTS_WITH {reverse_of: 'H2'}]->(a) SET e.level = 'high', e.mechanism = '奥美拉唑抑制CYP2C19使氯吡格雷活化受阻', e.consequence = '抗血小板作用下降、支架内血栓', e.page = 31, e.mechanism_class = 'PK-CYP2C19';
MATCH (a:Drug {id: 'M3'}), (b:Drug {id: 'M26'}) MERGE (a)-[e:INTERACTS_WITH]->(b) SET e += {id: 'H3', level: 'high', mechanism: 'CYP3A4/2C9抑制', consequence: 'INR升高、出血', evidence: 'B', page: 31, mechanism_class: 'PK-CYP3A4'};
MATCH (a:Drug {id: 'M3'}), (b:Drug {id: 'M26'}) MERGE (b)-[e:INTERACTS_WITH {reverse_of: 'H3'}]->(a) SET e.level = 'high', e.mechanism = 'CYP3A4/2C9抑制', e.consequence = 'INR升高、出血', e.page = 31, e.mechanism_class = 'PK-CYP3A4';
MATCH (a:Drug {id: 'M8'}), (b:Drug {id: 'M10'}) MERGE (a)-[e:INTERACTS_WITH]->(b) SET e += {id: 'H4', level: 'high', mechanism: '双重保钾', consequence: '高钾血症', evidence: 'B', page: 31, mechanism_class: 'PD-血钾'};
MATCH (a:Drug {id: 'M8'}), (b:Drug {id: 'M10'}) MERGE (b)-[e:INTERACTS_WITH {reverse_of: 'H4'}]->(a) SET e.level = 'high', e.mechanism = '双重保钾', e.consequence = '高钾血症', e.page = 31, e.mechanism_class = 'PD-血钾';
MATCH (a:Drug {id: 'M8'}), (b:Drug {id: 'M16'}) MERGE (a)-[e:INTERACTS_WITH]->(b) SET e += {id: 'H5', level: 'high', mechanism: 'ACEI扩张出球小动脉+利尿减容+NSAID收缩入球小动脉', consequence: '急性肾损伤（三重打击）', evidence: 'B', page: 31, mechanism_class: 'PD-肾血流'};
MATCH (a:Drug {id: 'M8'}), (b:Drug {id: 'M16'}) MERGE (b)-[e:INTERACTS_WITH {reverse_of: 'H5'}]->(a) SET e.level = 'high', e.mechanism = 'ACEI扩张出球小动脉+利尿减容+NSAID收缩入球小动脉', e.consequence = '急性肾损伤（三重打击）', e.page = 31, e.mechanism_class = 'PD-肾血流';
MATCH (a:Drug {id: 'M7'}), (b:Drug {id: 'M10'}) MERGE (a)-[e:INTERACTS_WITH]->(b) SET e += {id: 'H6', level: 'high', mechanism: '双重保钾', consequence: '高钾血症', evidence: 'B', page: 31, mechanism_class: 'PD-血钾'};
MATCH (a:Drug {id: 'M7'}), (b:Drug {id: 'M10'}) MERGE (b)-[e:INTERACTS_WITH {reverse_of: 'H6'}]->(a) SET e.level = 'high', e.mechanism = '双重保钾', e.consequence = '高钾血症', e.page = 31, e.mechanism_class = 'PD-血钾';
MATCH (a:Drug {id: 'M5'}), (b:Drug {id: 'M29'}) MERGE (a)-[e:INTERACTS_WITH]->(b) SET e += {id: 'H7', level: 'high', mechanism: 'β1阻断+迷走张力增强', consequence: '心动过缓、晕厥', evidence: 'B', page: 31, mechanism_class: 'PD-心率'};
MATCH (a:Drug {id: 'M5'}), (b:Drug {id: 'M29'}) MERGE (b)-[e:INTERACTS_WITH {reverse_of: 'H7'}]->(a) SET e.level = 'high', e.mechanism = 'β1阻断+迷走张力增强', e.consequence = '心动过缓、晕厥', e.page = 31, e.mechanism_class = 'PD-心率';
MATCH (a:Drug {id: 'M5'}), (b:Drug {id: 'M22'}) MERGE (a)-[e:INTERACTS_WITH]->(b) SET e += {id: 'H8', level: 'high', mechanism: 'β2受体被阻断拮抗SABA作用', consequence: '支气管痉挛、SABA失效', evidence: 'B', page: 31, mechanism_class: 'PD-气道'};
MATCH (a:Drug {id: 'M5'}), (b:Drug {id: 'M22'}) MERGE (b)-[e:INTERACTS_WITH {reverse_of: 'H8'}]->(a) SET e.level = 'high', e.mechanism = 'β2受体被阻断拮抗SABA作用', e.consequence = '支气管痉挛、SABA失效', e.page = 31, e.mechanism_class = 'PD-气道';
MATCH (a:Drug {id: 'M23'}), (b:Drug {id: 'M22'}) MERGE (a)-[e:INTERACTS_WITH]->(b) SET e += {id: 'H9', level: 'high', mechanism: '低钾与心动过速效应叠加', consequence: '室性心律失常', evidence: 'B', page: 31, mechanism_class: 'PD-血钾'};
MATCH (a:Drug {id: 'M23'}), (b:Drug {id: 'M22'}) MERGE (b)-[e:INTERACTS_WITH {reverse_of: 'H9'}]->(a) SET e.level = 'high', e.mechanism = '低钾与心动过速效应叠加', e.consequence = '室性心律失常', e.page = 31, e.mechanism_class = 'PD-血钾';
MATCH (a:Drug {id: 'M9'}), (b:Drug {id: 'M11'}) MERGE (a)-[e:INTERACTS_WITH]->(b) SET e += {id: 'H10', level: 'high', mechanism: '利尿致低钾放大强心苷毒性', consequence: '地高辛中毒', evidence: 'B', page: 31, mechanism_class: 'PD-血钾'};
MATCH (a:Drug {id: 'M9'}), (b:Drug {id: 'M11'}) MERGE (b)-[e:INTERACTS_WITH {reverse_of: 'H10'}]->(a) SET e.level = 'high', e.mechanism = '利尿致低钾放大强心苷毒性', e.consequence = '地高辛中毒', e.page = 31, e.mechanism_class = 'PD-血钾';
MATCH (a:Drug {id: 'M9'}), (b:Drug {id: 'M23'}) MERGE (a)-[e:INTERACTS_WITH]->(b) SET e += {id: 'H11', level: 'high', mechanism: '利尿排钾叠加茶碱致心律失常', consequence: '低钾、心律失常', evidence: 'B', page: 31, mechanism_class: 'PD-血钾'};
MATCH (a:Drug {id: 'M9'}), (b:Drug {id: 'M23'}) MERGE (b)-[e:INTERACTS_WITH {reverse_of: 'H11'}]->(a) SET e.level = 'high', e.mechanism = '利尿排钾叠加茶碱致心律失常', e.consequence = '低钾、心律失常', e.page = 31, e.mechanism_class = 'PD-血钾';
MATCH (a:Drug {id: 'M25'}), (b:Drug {id: 'M28'}) MERGE (a)-[e:INTERACTS_WITH]->(b) SET e += {id: 'H12', level: 'high', mechanism: '钙离子与喹诺酮形成不溶性螯合物', consequence: '抗菌药吸收下降30%-50%、治疗失败', evidence: 'B', page: 31, mechanism_class: 'PK-螯合'};
MATCH (a:Drug {id: 'M25'}), (b:Drug {id: 'M28'}) MERGE (b)-[e:INTERACTS_WITH {reverse_of: 'H12'}]->(a) SET e.level = 'high', e.mechanism = '钙离子与喹诺酮形成不溶性螯合物', e.consequence = '抗菌药吸收下降30%-50%、治疗失败', e.page = 31, e.mechanism_class = 'PK-螯合';
MATCH (a:Drug {id: 'M25'}), (b:Drug {id: 'M3'}) MERGE (a)-[e:INTERACTS_WITH]->(b) SET e += {id: 'H13', level: 'high', mechanism: '抑制华法林代谢', consequence: 'INR升高', evidence: 'B', page: 31, mechanism_class: 'PK-CYP'};
MATCH (a:Drug {id: 'M25'}), (b:Drug {id: 'M3'}) MERGE (b)-[e:INTERACTS_WITH {reverse_of: 'H13'}]->(a) SET e.level = 'high', e.mechanism = '抑制华法林代谢', e.consequence = 'INR升高', e.page = 31, e.mechanism_class = 'PK-CYP';
MATCH (a:Drug {id: 'M21'}), (b:Drug {id: 'M30'}) MERGE (a)-[e:INTERACTS_WITH]->(b) SET e += {id: 'H14', level: 'high', mechanism: 'CYP3A4抑制致镇静延长', consequence: '过度镇静、跌倒', evidence: 'B', page: 31, mechanism_class: 'PK-CYP3A4'};
MATCH (a:Drug {id: 'M21'}), (b:Drug {id: 'M30'}) MERGE (b)-[e:INTERACTS_WITH {reverse_of: 'H14'}]->(a) SET e.level = 'high', e.mechanism = 'CYP3A4抑制致镇静延长', e.consequence = '过度镇静、跌倒', e.page = 31, e.mechanism_class = 'PK-CYP3A4';
MATCH (a:Drug {id: 'M24'}), (b:Drug {id: 'M16'}) MERGE (a)-[e:INTERACTS_WITH]->(b) SET e += {id: 'H15', level: 'high', mechanism: '胃黏膜保护双重削弱', consequence: '消化道溃疡与出血', evidence: 'B', page: 31, mechanism_class: 'PD-黏膜'};
MATCH (a:Drug {id: 'M24'}), (b:Drug {id: 'M16'}) MERGE (b)-[e:INTERACTS_WITH {reverse_of: 'H15'}]->(a) SET e.level = 'high', e.mechanism = '胃黏膜保护双重削弱', e.consequence = '消化道溃疡与出血', e.page = 31, e.mechanism_class = 'PD-黏膜';
MATCH (a:Drug {id: 'M24'}), (b:Drug {id: 'M14'}) MERGE (a)-[e:INTERACTS_WITH]->(b) SET e += {id: 'H16', level: 'high', mechanism: '激素升高血糖抵消降糖效果', consequence: '血糖失控', evidence: 'B', page: 31, mechanism_class: 'PD-血糖'};
MATCH (a:Drug {id: 'M24'}), (b:Drug {id: 'M14'}) MERGE (b)-[e:INTERACTS_WITH {reverse_of: 'H16'}]->(a) SET e.level = 'high', e.mechanism = '激素升高血糖抵消降糖效果', e.consequence = '血糖失控', e.page = 31, e.mechanism_class = 'PD-血糖';
MATCH (a:Drug {id: 'M19'}), (b:Drug {id: 'M26'}) MERGE (a)-[e:INTERACTS_WITH]->(b) SET e += {id: 'H17', level: 'high', mechanism: 'CYP3A4抑制', consequence: '肌病', evidence: 'B', page: 31, mechanism_class: 'PK-CYP3A4'};
MATCH (a:Drug {id: 'M19'}), (b:Drug {id: 'M26'}) MERGE (b)-[e:INTERACTS_WITH {reverse_of: 'H17'}]->(a) SET e.level = 'high', e.mechanism = 'CYP3A4抑制', e.consequence = '肌病', e.page = 31, e.mechanism_class = 'PK-CYP3A4';
MATCH (a:Drug {id: 'M20'}), (b:Drug {id: 'M6'}) MERGE (a)-[e:INTERACTS_WITH]->(b) SET e += {id: 'H18', level: 'high', mechanism: 'CYP3A4竞争', consequence: '肌病', evidence: 'B', page: 31, mechanism_class: 'PK-CYP3A4'};
MATCH (a:Drug {id: 'M20'}), (b:Drug {id: 'M6'}) MERGE (b)-[e:INTERACTS_WITH {reverse_of: 'H18'}]->(a) SET e.level = 'high', e.mechanism = 'CYP3A4竞争', e.consequence = '肌病', e.page = 31, e.mechanism_class = 'PK-CYP3A4';
MATCH (a:Drug {id: 'M27'}), (b:Drug {id: 'M3'}) MERGE (a)-[e:INTERACTS_WITH]->(b) SET e += {id: 'H19', level: 'high', mechanism: '抑制华法林代谢', consequence: 'INR升高', evidence: 'B', page: 31, mechanism_class: 'PK-CYP'};
MATCH (a:Drug {id: 'M27'}), (b:Drug {id: 'M3'}) MERGE (b)-[e:INTERACTS_WITH {reverse_of: 'H19'}]->(a) SET e.level = 'high', e.mechanism = '抑制华法林代谢', e.consequence = 'INR升高', e.page = 31, e.mechanism_class = 'PK-CYP';
MATCH (a:Drug {id: 'M16'}), (b:Drug {id: 'M4'}) MERGE (a)-[e:INTERACTS_WITH]->(b) SET e += {id: 'H20', level: 'high', mechanism: '血小板抑制+抗凝叠加', consequence: '出血', evidence: 'B', page: 31, mechanism_class: 'PD-出血'};
MATCH (a:Drug {id: 'M16'}), (b:Drug {id: 'M4'}) MERGE (b)-[e:INTERACTS_WITH {reverse_of: 'H20'}]->(a) SET e.level = 'high', e.mechanism = '血小板抑制+抗凝叠加', e.consequence = '出血', e.page = 31, e.mechanism_class = 'PD-出血';
MATCH (a:Drug {id: 'M1'}), (b:Drug {id: 'M3'}) MERGE (a)-[e:INTERACTS_WITH]->(b) SET e += {id: 'H21', level: 'high', mechanism: '抗血小板+抗凝叠加', consequence: '出血', evidence: 'B', page: 31, mechanism_class: 'PD-出血'};
MATCH (a:Drug {id: 'M1'}), (b:Drug {id: 'M3'}) MERGE (b)-[e:INTERACTS_WITH {reverse_of: 'H21'}]->(a) SET e.level = 'high', e.mechanism = '抗血小板+抗凝叠加', e.consequence = '出血', e.page = 31, e.mechanism_class = 'PD-出血';

// ---------- INTERACTS_WITH_FOOD（15 条） ----------
MATCH (d:Drug {id: 'M20'}), (f:Food {id: 'F1'}) MERGE (d)-[e:INTERACTS_WITH_FOOD]->(f) SET e += {level: 'high', mechanism: '肠道CYP3A4抑制', consequence: '肌病、横纹肌溶解', grapefruit_group: '他汀类', page: 33};
MATCH (d:Drug {id: 'M19'}), (f:Food {id: 'F1'}) MERGE (d)-[e:INTERACTS_WITH_FOOD]->(f) SET e += {level: 'high', mechanism: '肠道CYP3A4抑制', consequence: '肌病', grapefruit_group: '他汀类', page: 33};
MATCH (d:Drug {id: 'M6'}), (f:Food {id: 'F1'}) MERGE (d)-[e:INTERACTS_WITH_FOOD]->(f) SET e += {level: 'high', mechanism: '肠道CYP3A4抑制', consequence: '血压过低、反射性心动过速', grapefruit_group: '二氢吡啶类钙拮抗剂', page: 33};
MATCH (d:Drug {id: 'M4'}), (f:Food {id: 'F1'}) MERGE (d)-[e:INTERACTS_WITH_FOOD]->(f) SET e += {level: 'high', mechanism: 'CYP3A4与P-gp抑制', consequence: '出血', grapefruit_group: '抗凝药', page: 33};
MATCH (d:Drug {id: 'M12'}), (f:Food {id: 'F1'}) MERGE (d)-[e:INTERACTS_WITH_FOOD]->(f) SET e += {level: 'high', mechanism: 'CYP3A4抑制', consequence: 'QT延长加重', grapefruit_group: '抗心律失常药', page: 33};
MATCH (d:Drug {id: 'M30'}), (f:Food {id: 'F1'}) MERGE (d)-[e:INTERACTS_WITH_FOOD]->(f) SET e += {level: 'high', mechanism: 'CYP3A4抑制', consequence: '过度镇静、跌倒', grapefruit_group: '镇静催眠药', page: 33};
MATCH (d:Drug {id: 'M11'}), (f:Food {id: 'F1'}) MERGE (d)-[e:INTERACTS_WITH_FOOD]->(f) SET e += {level: 'high', mechanism: 'P-gp抑制', consequence: '地高辛中毒', grapefruit_group: 'P-糖蛋白底物', page: 33};
MATCH (d:Drug {id: 'M3'}), (f:Food {id: 'F2'}) MERGE (d)-[e:INTERACTS_WITH_FOOD]->(f) SET e += {level: 'high', mechanism: '维生素K拮抗被外源维生素K抵消', consequence: 'INR下降、抗凝失效', grapefruit_group: '', page: 33};
MATCH (d:Drug {id: 'M8'}), (f:Food {id: 'F3'}) MERGE (d)-[e:INTERACTS_WITH_FOOD]->(f) SET e += {level: 'high', mechanism: '保钾叠加膳食钾负荷', consequence: '高钾血症', grapefruit_group: '', page: 33};
MATCH (d:Drug {id: 'M7'}), (f:Food {id: 'F3'}) MERGE (d)-[e:INTERACTS_WITH_FOOD]->(f) SET e += {level: 'high', mechanism: '保钾叠加膳食钾负荷', consequence: '高钾血症', grapefruit_group: '', page: 33};
MATCH (d:Drug {id: 'M10'}), (f:Food {id: 'F3'}) MERGE (d)-[e:INTERACTS_WITH_FOOD]->(f) SET e += {level: 'high', mechanism: '保钾叠加膳食钾负荷', consequence: '高钾血症', grapefruit_group: '', page: 33};
MATCH (d:Drug {id: 'M18'}), (f:Food {id: 'F4'}) MERGE (d)-[e:INTERACTS_WITH_FOOD]->(f) SET e += {level: 'high', mechanism: '酒精诱导肝毒性', consequence: '肝损伤', grapefruit_group: '', page: 33};
MATCH (d:Drug {id: 'M30'}), (f:Food {id: 'F4'}) MERGE (d)-[e:INTERACTS_WITH_FOOD]->(f) SET e += {level: 'high', mechanism: '中枢抑制叠加', consequence: '呼吸抑制', grapefruit_group: '', page: 33};
MATCH (d:Drug {id: 'M23'}), (f:Food {id: 'F5'}) MERGE (d)-[e:INTERACTS_WITH_FOOD]->(f) SET e += {level: 'medium', mechanism: '甲基黄嘌呤叠加', consequence: '中枢兴奋、心律失常', grapefruit_group: '', page: 33};
MATCH (d:Drug {id: 'M25'}), (f:Food {id: 'F6'}) MERGE (d)-[e:INTERACTS_WITH_FOOD]->(f) SET e += {level: 'high', mechanism: '钙离子螯合', consequence: '吸收下降', grapefruit_group: '', page: 33};

// ---------- RENAL_ADJUST（32 条，表7-1 全量） ----------
MATCH (d:Drug {id: 'M13'}), (s:RenalStage {id: 'G3a'}) MERGE (d)-[e:RENAL_ADJUST]->(s) SET e += {action: 'half', instruction: '减半', page: 34};
MATCH (d:Drug {id: 'M13'}), (s:RenalStage {id: 'G3b'}) MERGE (d)-[e:RENAL_ADJUST]->(s) SET e += {action: 'half', instruction: '减半', page: 34};
MATCH (d:Drug {id: 'M13'}), (s:RenalStage {id: 'G4'}) MERGE (d)-[e:RENAL_ADJUST]->(s) SET e += {action: 'forbidden', instruction: '禁用', page: 34};
MATCH (d:Drug {id: 'M13'}), (s:RenalStage {id: 'G5'}) MERGE (d)-[e:RENAL_ADJUST]->(s) SET e += {action: 'forbidden', instruction: '禁用', page: 34};
MATCH (d:Drug {id: 'M14'}), (s:RenalStage {id: 'G3a'}) MERGE (d)-[e:RENAL_ADJUST]->(s) SET e += {action: 'reduce', instruction: '减量', page: 34};
MATCH (d:Drug {id: 'M14'}), (s:RenalStage {id: 'G3b'}) MERGE (d)-[e:RENAL_ADJUST]->(s) SET e += {action: 'forbidden', instruction: '禁用', page: 34};
MATCH (d:Drug {id: 'M14'}), (s:RenalStage {id: 'G4'}) MERGE (d)-[e:RENAL_ADJUST]->(s) SET e += {action: 'forbidden', instruction: '禁用', page: 34};
MATCH (d:Drug {id: 'M14'}), (s:RenalStage {id: 'G5'}) MERGE (d)-[e:RENAL_ADJUST]->(s) SET e += {action: 'forbidden', instruction: '禁用', page: 34};
MATCH (d:Drug {id: 'M10'}), (s:RenalStage {id: 'G3a'}) MERGE (d)-[e:RENAL_ADJUST]->(s) SET e += {action: 'caution', instruction: '慎用', page: 34};
MATCH (d:Drug {id: 'M10'}), (s:RenalStage {id: 'G3b'}) MERGE (d)-[e:RENAL_ADJUST]->(s) SET e += {action: 'caution', instruction: '慎用', page: 34};
MATCH (d:Drug {id: 'M10'}), (s:RenalStage {id: 'G4'}) MERGE (d)-[e:RENAL_ADJUST]->(s) SET e += {action: 'forbidden', instruction: '禁用', page: 34};
MATCH (d:Drug {id: 'M10'}), (s:RenalStage {id: 'G5'}) MERGE (d)-[e:RENAL_ADJUST]->(s) SET e += {action: 'forbidden', instruction: '禁用', page: 34};
MATCH (d:Drug {id: 'M16'}), (s:RenalStage {id: 'G3a'}) MERGE (d)-[e:RENAL_ADJUST]->(s) SET e += {action: 'caution', instruction: '慎用', page: 34};
MATCH (d:Drug {id: 'M16'}), (s:RenalStage {id: 'G3b'}) MERGE (d)-[e:RENAL_ADJUST]->(s) SET e += {action: 'avoid', instruction: '避免', page: 34};
MATCH (d:Drug {id: 'M16'}), (s:RenalStage {id: 'G4'}) MERGE (d)-[e:RENAL_ADJUST]->(s) SET e += {action: 'forbidden', instruction: '禁用', page: 34};
MATCH (d:Drug {id: 'M16'}), (s:RenalStage {id: 'G5'}) MERGE (d)-[e:RENAL_ADJUST]->(s) SET e += {action: 'forbidden', instruction: '禁用', page: 34};
MATCH (d:Drug {id: 'M17'}), (s:RenalStage {id: 'G3a'}) MERGE (d)-[e:RENAL_ADJUST]->(s) SET e += {action: 'caution', instruction: '慎用', page: 34};
MATCH (d:Drug {id: 'M17'}), (s:RenalStage {id: 'G3b'}) MERGE (d)-[e:RENAL_ADJUST]->(s) SET e += {action: 'avoid', instruction: '避免', page: 34};
MATCH (d:Drug {id: 'M17'}), (s:RenalStage {id: 'G4'}) MERGE (d)-[e:RENAL_ADJUST]->(s) SET e += {action: 'forbidden', instruction: '禁用', page: 34};
MATCH (d:Drug {id: 'M17'}), (s:RenalStage {id: 'G5'}) MERGE (d)-[e:RENAL_ADJUST]->(s) SET e += {action: 'forbidden', instruction: '禁用', page: 34};
MATCH (d:Drug {id: 'M4'}), (s:RenalStage {id: 'G3a'}) MERGE (d)-[e:RENAL_ADJUST]->(s) SET e += {action: 'normal', instruction: '常规', page: 34};
MATCH (d:Drug {id: 'M4'}), (s:RenalStage {id: 'G3b'}) MERGE (d)-[e:RENAL_ADJUST]->(s) SET e += {action: 'normal', instruction: '常规', page: 34};
MATCH (d:Drug {id: 'M4'}), (s:RenalStage {id: 'G4'}) MERGE (d)-[e:RENAL_ADJUST]->(s) SET e += {action: 'reduce', instruction: '减量至15mg', page: 34};
MATCH (d:Drug {id: 'M4'}), (s:RenalStage {id: 'G5'}) MERGE (d)-[e:RENAL_ADJUST]->(s) SET e += {action: 'forbidden', instruction: '禁用', page: 34};
MATCH (d:Drug {id: 'M11'}), (s:RenalStage {id: 'G3a'}) MERGE (d)-[e:RENAL_ADJUST]->(s) SET e += {action: 'normal', instruction: '常规', page: 34};
MATCH (d:Drug {id: 'M11'}), (s:RenalStage {id: 'G3b'}) MERGE (d)-[e:RENAL_ADJUST]->(s) SET e += {action: 'reduce', instruction: '减量', page: 34};
MATCH (d:Drug {id: 'M11'}), (s:RenalStage {id: 'G4'}) MERGE (d)-[e:RENAL_ADJUST]->(s) SET e += {action: 'reduce', instruction: '减量或隔日', page: 34};
MATCH (d:Drug {id: 'M11'}), (s:RenalStage {id: 'G5'}) MERGE (d)-[e:RENAL_ADJUST]->(s) SET e += {action: 'avoid', instruction: '避免', page: 34};
MATCH (d:Drug {id: 'M9'}), (s:RenalStage {id: 'G3a'}) MERGE (d)-[e:RENAL_ADJUST]->(s) SET e += {action: 'normal', instruction: '常规', page: 34};
MATCH (d:Drug {id: 'M9'}), (s:RenalStage {id: 'G3b'}) MERGE (d)-[e:RENAL_ADJUST]->(s) SET e += {action: 'normal', instruction: '常规', page: 34};
MATCH (d:Drug {id: 'M9'}), (s:RenalStage {id: 'G4'}) MERGE (d)-[e:RENAL_ADJUST]->(s) SET e += {action: 'increase', instruction: '加量', page: 34};
MATCH (d:Drug {id: 'M9'}), (s:RenalStage {id: 'G5'}) MERGE (d)-[e:RENAL_ADJUST]->(s) SET e += {action: 'increase', instruction: '加量', page: 34};

// ---------- ALTERNATIVE_TO（8 条） ----------
MATCH (a:Drug {id: 'M16'}), (b:Drug {id: 'M18'}) MERGE (a)-[e:ALTERNATIVE_TO]->(b) SET e += {id: 'R1', condition: 'CKD/≥75岁/消化道溃疡史', reason: 'NSAIDs肾损伤与消化道出血风险', page: 46};
MATCH (a:Drug {id: 'M17'}), (b:Drug {id: 'M18'}) MERGE (a)-[e:ALTERNATIVE_TO]->(b) SET e += {id: 'R2', condition: 'CKD/≥75岁', reason: '同上', page: 46};
MATCH (a:Drug {id: 'M14'}), (b:Drug {id: 'M13'}) MERGE (a)-[e:ALTERNATIVE_TO]->(b) SET e += {id: 'R3', condition: 'eGFR≥45的T2DM', reason: '避免长效磺脲类低血糖', page: 46};
MATCH (a:Drug {id: 'M20'}), (b:Drug {id: 'M19'}) MERGE (a)-[e:ALTERNATIVE_TO]->(b) SET e += {id: 'R5', condition: '需用克拉霉素者', reason: '仍须限制在20mg', page: 46};
MATCH (a:Drug {id: 'M31'}), (b:Drug {id: 'M18'}) MERGE (a)-[e:ALTERNATIVE_TO]->(b) SET e += {id: 'R7', condition: '高血压/冠心病/痴呆', reason: '避免伪麻黄碱与氯苯那敏', page: 46};

// ---------- Patient 关联（8 例） ----------
MATCH (p:Patient {id: 'C1'}), (s:Disease {id: 'D7'}) MERGE (p)-[:HAS_DISEASE]->(s);
MATCH (p:Patient {id: 'C1'}), (s:Disease {id: 'D1'}) MERGE (p)-[:HAS_DISEASE]->(s);
MATCH (p:Patient {id: 'C1'}), (s:Disease {id: 'D3'}) MERGE (p)-[:HAS_DISEASE]->(s);
MATCH (p:Patient {id: 'C1'}), (d:Drug {id: 'M23'}) MERGE (p)-[:TAKES]->(d);
MATCH (p:Patient {id: 'C1'}), (d:Drug {id: 'M22'}) MERGE (p)-[:TAKES]->(d);
MATCH (p:Patient {id: 'C1'}), (d:Drug {id: 'M5'}) MERGE (p)-[:TAKES]->(d);
MATCH (p:Patient {id: 'C1'}), (d:Drug {id: 'M1'}) MERGE (p)-[:TAKES]->(d);
MATCH (p:Patient {id: 'C1'}), (d:Drug {id: 'M6'}) MERGE (p)-[:TAKES]->(d);
MATCH (p:Patient {id: 'C1'}), (d:Drug {id: 'M26'}) MERGE (p)-[:TAKES {source: '外部处方/自购'}]->(d);
MATCH (p:Patient {id: 'C1'}), (d:Drug {id: 'M31'}) MERGE (p)-[:TAKES {source: '外部处方/自购'}]->(d);
MATCH (p:Patient {id: 'C2'}), (s:Disease {id: 'D4'}) MERGE (p)-[:HAS_DISEASE]->(s);
MATCH (p:Patient {id: 'C2'}), (s:Disease {id: 'D1'}) MERGE (p)-[:HAS_DISEASE]->(s);
MATCH (p:Patient {id: 'C2'}), (s:Disease {id: 'D5'}) MERGE (p)-[:HAS_DISEASE]->(s);
MATCH (p:Patient {id: 'C2'}), (d:Drug {id: 'M8'}) MERGE (p)-[:TAKES]->(d);
MATCH (p:Patient {id: 'C2'}), (d:Drug {id: 'M9'}) MERGE (p)-[:TAKES]->(d);
MATCH (p:Patient {id: 'C2'}), (d:Drug {id: 'M6'}) MERGE (p)-[:TAKES]->(d);
MATCH (p:Patient {id: 'C2'}), (d:Drug {id: 'M10'}) MERGE (p)-[:TAKES]->(d);
MATCH (p:Patient {id: 'C2'}), (d:Drug {id: 'M16'}) MERGE (p)-[:TAKES {source: '外部处方/自购'}]->(d);
MATCH (p:Patient {id: 'C3'}), (s:Disease {id: 'D3'}) MERGE (p)-[:HAS_DISEASE]->(s);
MATCH (p:Patient {id: 'C3'}), (s:Disease {id: 'D10'}) MERGE (p)-[:HAS_DISEASE]->(s);
MATCH (p:Patient {id: 'C3'}), (s:Disease {id: 'D1'}) MERGE (p)-[:HAS_DISEASE]->(s);
MATCH (p:Patient {id: 'C3'}), (d:Drug {id: 'M1'}) MERGE (p)-[:TAKES]->(d);
MATCH (p:Patient {id: 'C3'}), (d:Drug {id: 'M2'}) MERGE (p)-[:TAKES]->(d);
MATCH (p:Patient {id: 'C3'}), (d:Drug {id: 'M19'}) MERGE (p)-[:TAKES]->(d);
MATCH (p:Patient {id: 'C3'}), (d:Drug {id: 'M5'}) MERGE (p)-[:TAKES]->(d);
MATCH (p:Patient {id: 'C3'}), (d:Drug {id: 'M21'}) MERGE (p)-[:TAKES {source: '外部处方/自购'}]->(d);
MATCH (p:Patient {id: 'C4'}), (s:Disease {id: 'D6'}) MERGE (p)-[:HAS_DISEASE]->(s);
MATCH (p:Patient {id: 'C4'}), (s:Disease {id: 'D4'}) MERGE (p)-[:HAS_DISEASE]->(s);
MATCH (p:Patient {id: 'C4'}), (s:Disease {id: 'D1'}) MERGE (p)-[:HAS_DISEASE]->(s);
MATCH (p:Patient {id: 'C4'}), (d:Drug {id: 'M3'}) MERGE (p)-[:TAKES]->(d);
MATCH (p:Patient {id: 'C4'}), (d:Drug {id: 'M11'}) MERGE (p)-[:TAKES]->(d);
MATCH (p:Patient {id: 'C4'}), (d:Drug {id: 'M9'}) MERGE (p)-[:TAKES]->(d);
MATCH (p:Patient {id: 'C4'}), (d:Drug {id: 'M26'}) MERGE (p)-[:TAKES {source: '外部处方/自购'}]->(d);
MATCH (p:Patient {id: 'C5'}), (s:Disease {id: 'D5'}) MERGE (p)-[:HAS_DISEASE]->(s);
MATCH (p:Patient {id: 'C5'}), (s:Disease {id: 'D4'}) MERGE (p)-[:HAS_DISEASE]->(s);
MATCH (p:Patient {id: 'C5'}), (s:Disease {id: 'D2'}) MERGE (p)-[:HAS_DISEASE]->(s);
MATCH (p:Patient {id: 'C5'}), (d:Drug {id: 'M8'}) MERGE (p)-[:TAKES]->(d);
MATCH (p:Patient {id: 'C5'}), (d:Drug {id: 'M10'}) MERGE (p)-[:TAKES]->(d);
MATCH (p:Patient {id: 'C5'}), (d:Drug {id: 'M9'}) MERGE (p)-[:TAKES]->(d);
MATCH (p:Patient {id: 'C5'}), (d:Drug {id: 'M13'}) MERGE (p)-[:TAKES]->(d);
MATCH (p:Patient {id: 'C6'}), (s:Disease {id: 'D11'}) MERGE (p)-[:HAS_DISEASE]->(s);
MATCH (p:Patient {id: 'C6'}), (s:Disease {id: 'D1'}) MERGE (p)-[:HAS_DISEASE]->(s);
MATCH (p:Patient {id: 'C6'}), (s:Disease {id: 'D3'}) MERGE (p)-[:HAS_DISEASE]->(s);
MATCH (p:Patient {id: 'C6'}), (d:Drug {id: 'M29'}) MERGE (p)-[:TAKES]->(d);
MATCH (p:Patient {id: 'C6'}), (d:Drug {id: 'M5'}) MERGE (p)-[:TAKES]->(d);
MATCH (p:Patient {id: 'C6'}), (d:Drug {id: 'M1'}) MERGE (p)-[:TAKES]->(d);
MATCH (p:Patient {id: 'C6'}), (d:Drug {id: 'M30'}) MERGE (p)-[:TAKES]->(d);
MATCH (p:Patient {id: 'C6'}), (d:Drug {id: 'M30'}) MERGE (p)-[:TAKES {source: '外部处方/自购'}]->(d);
MATCH (p:Patient {id: 'C7'}), (s:Disease {id: 'D1'}) MERGE (p)-[:HAS_DISEASE]->(s);
MATCH (p:Patient {id: 'C7'}), (s:Disease {id: 'D2'}) MERGE (p)-[:HAS_DISEASE]->(s);
MATCH (p:Patient {id: 'C7'}), (d:Drug {id: 'M6'}) MERGE (p)-[:TAKES]->(d);
MATCH (p:Patient {id: 'C7'}), (d:Drug {id: 'M7'}) MERGE (p)-[:TAKES]->(d);
MATCH (p:Patient {id: 'C7'}), (d:Drug {id: 'M13'}) MERGE (p)-[:TAKES]->(d);
MATCH (p:Patient {id: 'C7'}), (d:Drug {id: 'M15'}) MERGE (p)-[:TAKES]->(d);
MATCH (p:Patient {id: 'C7'}), (d:Drug {id: 'M31'}) MERGE (p)-[:TAKES {source: '外部处方/自购'}]->(d);
MATCH (p:Patient {id: 'C8'}), (s:Disease {id: 'D9'}) MERGE (p)-[:HAS_DISEASE]->(s);
MATCH (p:Patient {id: 'C8'}), (s:Disease {id: 'D7'}) MERGE (p)-[:HAS_DISEASE]->(s);
MATCH (p:Patient {id: 'C8'}), (d:Drug {id: 'M28'}) MERGE (p)-[:TAKES]->(d);
MATCH (p:Patient {id: 'C8'}), (d:Drug {id: 'M22'}) MERGE (p)-[:TAKES]->(d);
MATCH (p:Patient {id: 'C8'}), (d:Drug {id: 'M23'}) MERGE (p)-[:TAKES]->(d);
MATCH (p:Patient {id: 'C8'}), (d:Drug {id: 'M25'}) MERGE (p)-[:TAKES {source: '外部处方/自购'}]->(d);

// ---------- 载入后自检（预期值见注释） ----------
// MATCH (d:Drug) RETURN count(d);                    // 31
// MATCH (s:Disease) RETURN count(s);                 // 12
// MATCH ()-[r:INTERACTS_WITH {level:'absolute'}]->() RETURN count(r)/2;  // 6
// MATCH ()-[r:CONTRAINDICATED_IN {level:'absolute'}]->() RETURN count(DISTINCT r.t_id); // 9
// MATCH (d:Drug)-[:INTERACTS_WITH_FOOD]->(:Food {id:'F1'}) RETURN count(d); // 7
// MATCH (d:Drug)-[:INTERACTS_WITH_FOOD]->(:Food {id:'F1'}) RETURN count(DISTINCT d.grapefruit_group);
//   ↑ grapefruit_group 存在边上而非节点上，正确写法：
// MATCH ()-[r:INTERACTS_WITH_FOOD]->(:Food {id:'F1'}) RETURN count(DISTINCT r.grapefruit_group); // 6
