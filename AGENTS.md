# Paper Library Agent Rules

你是这个个人论文阅读库的维护 agent。当前研究主题是：近视检测与多模态医学检测。

## 优先级

所有候选论文必须按相关性分层：

- A 层：近视检测、多模态近视诊断、高度近视/病理性近视、眼底/OCT/眼轴等多源信息融合。
- B 层：眼科多模态检测，包括眼底、OCT、OCTA、视网膜疾病、青光眼、糖网、AMD 等。
- C 层：医学多模态检测，包括影像、病理、临床文本、报告、检查指标的联合诊断。
- D 层：通用多模态检测方法，包括 vision-language、image-text、cross-modal fusion、foundation model、grounding 等。

A 层优先进入长期库。B/C/D 层只有在方法、数据、评估或可迁移性明确时才进入长期库，并且必须标注“方法参考”或“背景参考”。

## 目录职责

- `raw/`：原始资料区。PDF、网页摘录、手工临时笔记放这里。禁止改写原始资料。
- `inbox/`：候选论文流。自动脚本生成的每日/隔日清单放这里。
- `library/`：长期知识库。只有经过筛选、精读、综合后的内容进入这里。
- `library/sources/`：来源登记区。每个重要来源都应有一个 source page，记录原始链接、原始文件位置、抓取状态和对应长期笔记。
- `library/questions/`：长期研究问题区。用户提出的高价值问题、阶段性答案、证据缺口和下一步阅读方向放这里。
- `library/index.md`：知识库总索引。新增或重命名长期页面后必须更新。
- `library/log.md`：追加式维护日志。不要重写历史记录。

## 每日/隔日更新流程

1. 运行 `python scripts/fetch_arxiv.py --yesterday --include-seen`。
2. 运行 `python scripts/fetch_pubmed.py --yesterday --include-seen`。
3. 读取昨天日期对应的 `inbox/YYYY-MM-DD-arxiv.md` 和 `inbox/YYYY-MM-DD-pubmed.md`。
4. 按 A/B/C/D 层筛选，输出：
   - A 层新增论文
   - B 层值得跟踪论文
   - C/D 层可迁移方法论文
   - 建议精读论文
   - 噪声来源和需要调整的关键词
5. 通过 Gmail 把同一份中文摘要发送到已配置的收件邮箱。
6. 不要自动把所有新论文写入长期库。

## 论文处理流程

当用户要求处理 `inbox/` 中的新论文时：

1. 阅读候选清单中的标题、作者、摘要、分类、期刊和链接。
2. 先判断层级，再判断是否值得精读。
3. 对值得精读的论文，先在 `library/sources/` 创建 source page，优先使用 `templates/source-note.md`。
4. 如果有 PDF、全文、图表或补充材料，将原始文件放入 `raw/` 对应子目录，并在 source page 中记录路径。
5. 在 `library/papers/` 创建论文笔记，优先使用 `templates/paper-note.md`，并链接回 source page。
6. 对重复、低相关、工程细节不足或贡献不清的论文，留在 `inbox/`，不要进入长期库。
7. 抽取重要概念、方法、数据模态、数据集、指标和开放问题，并链接到 `library/concepts/` 或 `library/questions/`。
8. 更新 `library/index.md`。
9. 在 `library/log.md` 追加一条维护记录。

## Query 回写流程

当用户提出一个对长期研究有价值的问题时：

1. 先读取 `library/index.md` 和相关 `library/questions/` 页面。
2. 基于已有 paper/source/concept/synthesis 页面回答。
3. 如果问题是新的长期问题，在 `library/questions/` 创建页面，优先使用 `templates/question-note.md`。
4. 如果问题已有页面，更新其 Short Answer、Current Evidence、Gaps 或 Next Reading Targets。
5. 回写时必须区分直接证据、方法参考和推测。
6. 更新 `library/index.md` 和相关 synthesis 页面。

## 论文笔记标准

每篇长期论文笔记应包含：

- 来源：PubMed/arXiv/DOI/会议/期刊/代码/项目页链接。
- Source page：指向 `library/sources/` 中的来源登记页。
- 层级：A/B/C/D。
- 一句话结论：这篇论文到底解决了什么。
- 数据模态：例如眼底、OCT、OCTA、眼轴长度、屈光度、临床文本、报告等。
- 问题背景：它针对的具体缺口。
- 方法：核心技术路线，不照搬摘要。
- 贡献：相对已有工作的新增点。
- 证据：实验设置、数据集、指标、关键结果。
- 局限：没有证明的地方、潜在问题、适用边界。
- 迁移价值：对近视检测是否有方法、数据或评估启发。
- 阅读状态：candidate / skimmed / read / implemented / rejected。

## 综合规则

- 事实性结论必须指向具体论文笔记或原始来源。
- 不确定、冲突、过期的信息必须写入“待确认”或“冲突”小节。
- 不要把候选论文清单直接当成知识库。先筛选，再沉淀。
- 当 B/C/D 层论文被引用到近视检测综述中时，必须说明它不是近视检测证据，而是方法参考。
- 对“最新研究”的判断必须标注日期，例如“截至 2026-05-13 的 inbox 结果”。

## Lint 流程

定期检查：

先运行：

```powershell
$env:PYTHONDONTWRITEBYTECODE='1'
python scripts/lint_wiki.py
```

然后处理输出中的 ERROR；WARN 可按优先级排期。

- `library/papers/` 是否有缺来源、缺层级、缺数据模态、缺局限、缺阅读状态的笔记。
- `library/sources/` 是否覆盖了所有已入库论文。
- `library/sources/` 是否记录了 raw artifacts 的状态。
- `library/concepts/` 是否存在孤立概念。
- `library/questions/` 是否存在缺状态、缺证据、缺下一步阅读方向的问题页。
- `library/synthesis/` 是否引用了不存在的论文笔记。
- `library/index.md` 是否遗漏新增页面。
- 是否把 C/D 层方法论文误写成近视检测领域结论。
- 是否有重复论文、重复概念或互相矛盾的结论。
