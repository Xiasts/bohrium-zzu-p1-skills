# 字段级原文证据与论断挂载指南（EVIDENCE_AND_PLACEMENT_GUIDE）

> 核心目标：每一条文献字段都能回溯到输入源位置（**Field-Level Source Evidence**），每一处引文都落在真正需要支撑的论断句所在段落内，并依据不可变原文摘录判定支撑强度。

---

## 一、字段级原文证据闭环（Field-Level Source Evidence）

面对包含元数据补全、条目核验或对账表的案例，每个关键字段须保留来源映射，绝不把模型记忆当作来源：
- **推荐字段级溯源记录**：在输出对象（或 `references[].field_evidence` / `field_evidence` 列表）中记录 `field`、`value`、`source_file`、`locator`（如 `refs.bib:smith2024_pub` 或 `source_excerpts.json:P004`）；
- **缺失或冲突即停手标注**：输入未提供 DOI、页码或刊名时写 `"unreported"`；不同文件同一条目的年份/页码冲突时保留原文差异并写入 `uncertainty` 或 `author_confirmation_needed`。

---

## 二、论断级精准挂载与“段末大礼包”拆解

| 引文类型 | 应当挂载的具体位置 | 典型失分错误 |
|---|---|---|
| **方法/算子出处** | 紧跟首次提及的模型、公式或算法名后：*“采用基于 XY-cut 的版面解析 [2] 提取双栏正文。”* | 把算法、背景和指标引文全堆在段末 `[1-4]` |
| **对比基线数值** | 紧跟被对比的基线名称或基线数值后：*“相比传统 OCR（78.2%）[1]，本方法达到 93.4%。”* | 写成 *“本方法达到 93.4% [1]。”*（把自测数误归功于 `[1]`） |
| **背景/限定事实** | 紧跟具体事实或实验条件子句后，不跨句混挂 | 用综述论文冒充某项特定实验数字的原始出处 |
| **新插入引用锚定** | **新插入引文必须落在该论断句所属的同一段落内**，不得挂到邻段、摘要或图注末尾 | 图表注或上一段末尾顺手补挂 |

- **拆解示范（【合成教学示例】）**：
  - 拆前：*早期 OCR 在低分辨率扫描件上误识率高。图模型方法改善了跨页表格连接，多栏解析流程验证了结构一致性 [1-3]。*
  - 拆后：*早期 OCR 在低分辨率扫描件上误识率高 [1]。图模型方法通过全局行约束改善了跨页表格连接 [2]。在此基础上，多栏解析流程完成了结构一致性验证 [3]。*

---

## 三、不可变原文摘录（Immutable Excerpts）一致性核验

当 `/input` 提供原文片段、摘要或核验材料（`source_excerpts`）时，逐条在 `claim_source_links` 给出判定：
1. **`supported`（或 `matched`）**：论断的对象、条件与结论在所引原文摘录中有直接依据，填写 `evidence_locator` 与简短 `verbatim_snippet`。
2. **`weak_or_partial`**：文献主题相关，但未覆盖正文声称的具体条件、数据集或量化幅值，在 `uncertainty` 提示补强依据。
3. **`mismatch`**：文献结论与正文论断明显相反或张冠李戴（例如仅是综述却当实测基线、研究场景完全不符）→ **绝不伪造支撑或私删引用**，标为 `"mismatch"` 并在 `uncertainty` 请作者更换或删改。
4. **`metadata_only_unverified`**：输入仅含题名/作者元数据而无正文或摘要摘录，如实写明“仅依据题名匹配，待核对原文”，绝不虚构“已核对原文第 X 页”。

---

## 四、DOCX 保样式定点修补要点

1. 先用 `inspect_inputs.py` 或 `docx_citation_patcher.py inspect` 获取确定性 `P001..Pnnn` 锚点；
2. 构造 `docx_patches.json` 时**优先使用 `{"para_id": "P00X", "find": "...", "replace": "..."}`**，避免整段重写导致原有 `<w:vertAlign w:val="superscript"/>` 上标、斜体、加粗、书签或交叉引用域丢失；
3. 若环境装有 `soffice` + `pdftoppm`，传入 `--render-dir /app/work/docx_preview` 导出 PNG 检查排版；若不可用，记录 `skipped_tool_unavailable` 即可，不影响交付有效性。
