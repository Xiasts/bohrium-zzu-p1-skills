# 科研长难句重构、去机翻腔与否定范围守恒规则（SYNTAX_AND_NEGATION_RULES）

> 目标：在保证 100% 事实与逻辑守恒的前提下，消除“英文语序硬译腔”，产出符合中文/英文顶刊审稿标准的凝练学术译文。

---

## 一、英文长难句拆解重排四步法（De-Stiffening Pipeline）

面对包含多重定语从句（`which/that`）、介词短语连缀或分词状语的学术长句，严禁按词序从左到右直译，严格按以下四步重排：
1. **切主干（主语 + 谓语 + 宾语）**：先抽离核心科学命题（谁对什么做了什么 / 得到了什么）；
2. **提条件与目的状语前置**：将 `Under ... conditions`、`When ...`、`Without ...`、`In order to ...` 依中文自然逻辑前置到句首或分句开头；
3. **拆长定语为并列短分句**：超过 12 个实词的后置修饰定语从句，拆成独立的“该……具有……”或“其……”短句，避免出现“的……的……的”堆叠；
4. **代词实体回填**：英语中的 `this`、`which`、`it`、`they` 若跨越较长距离，中文里适度回填具体指代实体（如“该方法”、“上述误差”），消除歧义。

| 机械直译腔（应避免） | 凝练学术中文（推荐） |
|---|---|
| *通过利用图神经网络框架的方法，在没有人工描述符的情况下，预测吸附能的均方根误差被降低到了 0.14 eV。* | *在不依赖人工描述符的条件下，该图神经网络框架将吸附能预测的均方根误差（RMSE）降至 0.14 eV。* |
| *被训练在非晶硅上的该模型，其展示了比传统方法高 28.4% 的性能，当温度是 300 K 时。* | *在 300 K 下基于非晶硅训练后，该模型的性能较传统方法提升 28.4%。* |
| *这是一个被广泛用于解决传统 DFT 流程不能扩展到 10000 种合金的问题的代理模型。* | *传统 DFT 流程无法扩展至 10000 种合金，而该代理模型有效解决了这一瓶颈。* |

---

## 二、否定词、条件与范围限定词守恒表（零反转红线）

英文科研文献中的否定与限定词往往决定结论真伪，翻译时**必须 100% 显式兑现**，绝不可吞字或反向表达：

| 英文触发词（`NEG_EN_RE`） | 必须对应的中文逻辑表达 | 典型错译陷阱（严禁） |
|---|---|---|
| `not` / `do not` / `fail to` | 不 / 并未 / 未能 / 无法 | 漏掉否定词，把 `fail to converge` 译成“趋于收敛” |
| `without` | 在没有……的情况下 / 不依赖 / 无需 | 把 `without surrogate screening` 译成“通过代理筛选” |
| `no` / `neither ... nor` | 无 / 没有 / 既不……也不…… | 把 `neither accurate nor fast` 译成“不够准确但较快” |
| `unless` / `except` | 除非……否则…… / 除……外 | 忽略例外边界，导致结论绝对化 |
| `only` / `solely` / `exclusively` | 仅 / 只 / 唯一 / 单纯 | 漏掉 `only`，把“仅需原子坐标”泛化成“需要原子坐标（暗示还需其他特征）” |
| `lack` / `omit` / `absence of` | 缺乏 / 省略 / 缺失 | 把 `when X are omitted` 错译为“当考虑 X 时” |
| `at least` / `at most` / `below` / `exceed` | 至少 / 至多 / 低于（以下） / 超过 | 把 `below 0.15 eV` 模糊译成“约 0.15 eV” |

---

## 三、被动语态与名物化转换准则
- **实验步骤中的无主语被动句**（`Samples were heated at 550 K`）：中文勿滥用“样本被加热在 550 K”，可译为“将样本在 550 K 下加热”或“样本在 550 K 条件下接受热处理”；
- **抽象名词短语还原动词**（`achieves a reduction in error`）：优先动词化译为“降低了误差”，避免臃肿的“实现了误差中的一个降低”。

---

## 四、复杂条件从句与因果链拆解示范（5 类高频句式）

1. **多重状语前置型**：*“Under ambient pressure, when trained solely on raw coordinates without descriptor engineering, the model converges within 50 epochs.”*
   - 推荐译法：*“在常压条件下，当仅利用原始坐标（而不进行特征工程）训练时，该模型在 50 个轮次内即可收敛。”*
2. **让步转折对比型**：*“While transformer baselines improve accuracy on clean benchmarks [3], they incur prohibitive memory overhead on long sequences.”*
   - 推荐译法：*“尽管 Transformer 基线在干净基准上提升了准确率 [3]，但其在长序列上会带来过高的显存开销。”*
3. **条件否定边界型**：*“Unless normalized by layer depth, gradients fail to propagate beyond 12 layers.”*
   - 推荐译法：*“除非按层深度进行归一化，否则梯度无法传播至 12 层以外。”*
4. **实验限定作用域型**：*“Results hold only for single-seed runs and do not establish cross-seed robustness.”*
   - 推荐译法：*“上述结果仅适用于单一种子运行，并不足以确立跨种子的鲁棒性。”*
5. **非限制性定语补充型**：*“The solver outputs exact eigenvalues, which eliminates iterative drift [4].”*
   - 推荐译法：*“该求解器直接输出精确特征值，从而消除了迭代漂移 [4]。”*

---

## 五、中译英（`zh-CN -> en-US`）语序与连词升级对照

| 中文原句结构 | 直译病句（避免） | 规范英文学术表达（推荐） |
|---|---|---|
| “虽然准确率高，但是速度慢。” | *Although accuracy is high, but speed is slow.*（错用 `although...but`） | *Although the model achieves high accuracy, it incurs high inference latency.* |
| “我们发现这个问题在表 1 中。” | *We find this problem in Table 1.* | *As summarized in Table 1, this bottleneck persists across all splits.* |
| “实验结果表明该方法有效。” | *The experiment result shows this method is effective.* | *Experimental results demonstrate the effectiveness of the proposed approach.* |
| “不考虑噪声的话会出错。” | *Not considering noise will make mistakes.* | *Omitting noise modeling degrades prediction reliability.* |
