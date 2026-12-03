# 科研文献 PDF 解析 10 大高频失效模式与防线（FAILURE_MODES_10）

| # | 失效模式 | 典型报错 / 扣分现象 | 本 Skill 确定性防线 |
|---|---|---|---|
| 1 | **双栏跨栏行内交错混拼** | `pdftotext -layout` 把左栏第 3 行与右栏第 3 行拼在同一句 | `parse_layout.py` 递归 XY-cut + 跨栏元素（标题/大图）切分，严格先左栏后右栏 |
| 2 | **重复页眉页脚/页码混入正文** | 每页顶部会议名或底部页码打断跨页句子 | `detect_running_headers_footers` 按数字掩码跨页频次自动剥离并保留至 `headers_footers` |
| 3 | **arXiv 侧边竖排时间戳泄露** | `arXiv:2401.xxxxx [cs.CL]` 被读成正文首段或插入段落中间 | 识别左右 9% 边缘窄高竖排框（`h > 2.5*w`），抽取前即隔离 |
| 4 | **首页 `Preprint:` 横幅误判为论文标题** | 把 `"Published as a conference paper at ICLR..."` 当成 `title` | `FRONT_BANNER_RE` 拦截常见出版横幅，结合字号与位置准确提取真标题 |
| 5 | **行尾连字符断词未合并** | `"inter-\nleaving"` 被拆成两个词导致检索/问答失效 | `join_lines_smart` 修复英文连字符断词并无缝拼接 CJK 字符 |
| 6 | **`colspan`/`rowspan` 合并表头塌缩与错行** | 子表头 `"Operations"` 掉入 `rows[0]`；两个 `"EN-DE"` 列混在一起或合并成 1 列 | `_find_spanning_cell_keys` + `_reconstruct_merged_headers` 拆分原子列并展开 `"Parent / Child"` |
| 7 | **表下题注（Bottom-captioned）或跨页续表漏检** | 题注在表下方导致整张表漏抽；`Table 1 (continued)` 失去关联 | 向下扫描无果自动向上回扫表体；`continuation_of` 跨页关联并提取 `table_footnotes` |
| 8 | **注意力热力图/绘图网格误判为表格** | 附录可视化矩阵被 `pdfplumber` 切成 40 列空表 | 过滤无题注且高列数/高空置率/短字符密度的伪网格 |
| 9 | **正文 `"Figure 1 shows..."` 与年份 `"(2024)."` 误分类** | 正文句子被错误归入 `figure_captions` 或 `equations` | `CAPTION_PROSE_VERB_RE` 与 `YEAR_END_RE` 显式排除正文叙述与年份尾注 |
| 10 | **缺 CMap 乱码/扫描页靠猜补齐或前缀拼接幻觉** | 复制 `(cid:N)` 或仅保留前缀真实、后缀编造实验数据 | `pdf_health.json` 触发 OCR/PNG 复核；`validate_result.py` 全引文正则化校验与非阻断告警 |
