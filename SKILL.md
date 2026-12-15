---
name: faithful-academic-edit
description: Polish academic prose with minimal, traceable edits while preserving scientific claims, hedges, measurements, citations, formulae and reference targets. Use for manuscript copyediting, bilingual academic prose, term consistency, journal style, or sentence-level revision logs.
---

# 学术润色与保真审校

完成案例指定范围的全稿润色和逐句修改说明。保持作者主张、证据范围和专业内容，文体遵守实际任务约束。

## 1. 锁定交付、术语和事实

- 先看 `/input/case.json`、任务说明、实际稿件、事实底稿、作者词表及期刊要求。记录原始 `case_id`、目标语言、读者、文体、指定段落和原始 `output_contract` 的字段、类型及文件路径。在 `/app/work` 保留原始稿件，正式稿件及 `result.json` 写入 `/app/output`。
- 识别引言、方法、结果、讨论、图注和表注的功能。数据、单位、公式、引文、图表编号及缩写先按底稿核对。发现冲突时保留原值并记录出处、问题和待作者决定处。没有给出期刊风格时沿用稿件已有拼写、语域和术语。
- 读现有 glossary 与 style guide。对同一概念确定全称、缩写、首现和后文形态，对多义词或实验组名保留区分。案例要求双语时逐条列两种语言的写法、缩写和首次出现处，按需要分别保留段落 ID。专业术语无法判断时记入确认清单。

## 2. 分两遍润色

1. 第一遍处理语法、句法、单复数、搭配、冠词介词、错拼、平行结构和标点。长句可按语义切分，同时保持限定作用的对象、前后指代及作者组织论证的方式。
2. 第二遍校准术语、语域和逻辑。摘要与讨论保留作者的不确定性，方法保持实际操作及时间顺序，结果准确描述比较对象与量纲。基金申请、学位论文、审稿回复和期刊论文遵照指定用途。英文优先清楚描述谁做了什么，避免直译腔和堆叠名词。中文优先修正搭配和并列逻辑，保留必要专业术语。中英对照的两边保留同等强度、口径和范围。
3. 每个改动附原文精确片段、改文、位置、类型和具体理由。只改需要提高正确性或可读性的地方。谨慎处理 `may`、`only`、`at least`、`unless`、可能性、否定、因果、无显著差异、百分数及百分点。禁止用“证明”代替原文的“提示”，也不能把相关写成因果。学术结论如有事实错误，先记录待确认项，依据案例授权决定是否修改。

## 3. 应用补丁，生成改稿和审校记录

- 对 UTF-8 纯文本、Markdown 或 LaTeX 片段运行 `python3 /skills/weekly-skill/scripts/edit.py prepare original.md source.json --case-id CASE_ID`。原稿若按章节或字段提供，直接按 [使用指南](README.md) 写 `source.json`，保留源段 ID 和顺序。对含不可编辑内容的段设置 `locked`。润色范围之外的段原样保留。版式复杂的 PDF 或 Office 先提取并定位授权的文字，回写到要求的原格式或可编辑工件。
- 为每个段落建立已确认的补丁，原文重复时用该段原始字符偏移。运行 `python3 /skills/weekly-skill/scripts/edit.py apply source.json edits.json audit.json polished.md --glossary glossary.json`，无实际术语表时省略该参数。工具用原始坐标应用非重叠改动，并拦截数值、引用、公式、部分限定语变化等风险。长稿分节处理，并对完整最终稿回扫术语。在截止时间前先保存已核验的可用段落。
- 审核 `held` 和 `terminology_review`。改写成保持底稿的最小补丁后重跑。若案例明确允许修改排版空白，可按指南配置。原文歧义、限定范围和指代归属由编辑逐句回读。必要时将需要作者许可的改动另列，原稿保留在改后全文。
- 按原始契约交付 `result.json` 和要求的可编辑稿件，保留实际 `case_id`。如需逐句报告，把同一句的补丁归到一个原句及改后句，标明原位置和具体理由，并说明未改或未完成的范围。按约定提供术语表、变更日志、待核验列表和文件引用。对 Office 工件按要求生成真实渲染预览。交付前确认完整性、引用、数据、否定、比较条件、学术语气和文件链接。
