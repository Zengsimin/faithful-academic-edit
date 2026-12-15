# 学术润色与保真审校

这套 Skill 对指定稿件执行句内小范围润色并记录原文依据。Python 脚本定位提议改动，保护可识别的科研字面及部分语义标记，再生成完整稿件与对照日志。版本 1.0，Python 3.8+，仅使用标准库。复制本目录到 Agent 的 Skill 路径即可使用。Bohrium 安装路径为 `/skills/weekly-skill`。

## 自编示例

从当前目录运行：

```bash
python3 scripts/edit.py prepare examples/original.md source.json --case-id example
python3 scripts/edit.py apply source.json examples/edits.json audit.json polished.md --glossary examples/glossary.json
```

例子展示英文主谓一致、术语统一及限定语保护。原句中的 `indicates` 可改为 `indicate`，数值和引用保留；删除 `may` 的提议进入 `held`。示例报告应显示 2 处已应用改动和 1 处待核。正式运行用自己的底稿、风格规则和提议改动。

## 数据格式

| 文件 | 约定 |
|---|---|
| `source.json` | `case_id` 和有序 `segments`。段字段为 `id`、`source`、`locator`、`separator_after`、`locked`。段保留原文和原始分隔符。手工构造时 `separator_after` 可填 `\n\n`；必须精确保存格式时从实际底稿抽取。 |
| `edits.json` | `case_id` 和 `edits` 数组。每项含 `segment`、原文 `before`、修订 `after`、`type` 和 `reason`。原文片段在段内重复时给 `start`，表示原始段落中从 0 开始的 Unicode 字符偏移。空字符串可以作为删除的改文，原文匹配串不能为空。 |
| `type` | `grammar`、`syntax`、`terminology`、`register`、`clarity`、`punctuation`、`format`、`spelling`。 |
| `glossary.json` | 可选 `terms` 数组，每项含 `preferred` 和字符串数组 `variants`。按原稿语言定稿，加上希望检查的大小写、单复数和拼写变体。脚本只提示待复核形式。同一变体若对应多个术语，拆分语境后分别使用词表。 |
| `audit.json` | `changes` 逐条给源坐标、原文、改文、类型、理由；`held` 保留待复核提议；`terminology_review` 列出残余变体；`segments` 保存每段对照；`polished_text` 为还原后的完整稿。 |

实际风格表可按章节记录目标体裁、语言变体（如英式/美式）、人称、术语、缩写、语态、图表引称和引文约束。任务只授权润色时，遇到事实不一致保持原文，给出独立待确认项。若允许纯空白排版调整，可在 `edits.json` 根设置 `"permit_literal_whitespace":true`，仅在 `format` 改动中忽略常见数值、图表引称和数字引用内部的空白，保留内容及顺序。

## 复核范围

- 工具按顺序检查数字、常见单位、编号、方括号引用、部分作者年份引文、LaTeX、数学定界符、部分裸符号、行内代码和链接。典型的否定、限制、推断、因果、比较方向等提示受规则覆盖。正文包含数字格式转换、罕见单位或括号层叠时，人工检查并按案例说明。
- 数字仍需要逐项对回同一人群、时间、比较组及单位。“没有发现显著差异”与“证明无效”表达不同。规则无法证明限定语、学术语义、图表归属或译法完全等价。
- 当含有连段 Markdown 代码围栏时，涉及围栏的段落会整体锁定。保留代码、公式环境、参考文献和不在授权范围内的段。复杂稿件保留原始文件、稳定的段号和可复核映射。表格、二进制附件和文献管理字段从实际载体回读。
- 无可读材料、规格冲突或原始定位无法确认时，报告实际覆盖范围。可编辑交付与复核记录由案例原始契约决定。
