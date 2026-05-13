# Myopia Multimodal Paper Library

这是一个面向“近视检测与多模态医学检测”的个人论文阅读库。核心目标不是收集越多越好，而是把论文按相关性分层，持续沉淀出可复用的研究地图。

## 收集范围

当前采用四层筛选：

- A 层：近视检测、多模态近视诊断、高度近视/病理性近视、眼底/OCT/眼轴等多源信息融合。
- B 层：眼科多模态检测，包括眼底、OCT、OCTA、视网膜疾病、青光眼、糖网、AMD 等。
- C 层：医学多模态检测，包括影像、病理、临床文本、报告、检查指标的联合诊断。
- D 层：通用多模态检测方法，包括 vision-language、image-text、cross-modal fusion、foundation model、grounding 等。

A 层最重要；B/C/D 层用于补充方法、评估范式和可迁移技术，不能直接当作近视检测结论。

## 数据源

- `scripts/fetch_arxiv.py`：抓取 arXiv 上的计算机视觉、医学影像和多模态方法论文。
- `scripts/fetch_pubmed.py`：抓取 PubMed 上的近视、眼科和医学多模态检测论文。

两个脚本都会根据 `config/watchlist.json` 生成 `inbox/` 候选清单，不会自动写入长期知识库。

## 目录结构

```text
.
├── AGENTS.md
├── config/
│   └── watchlist.json        # 研究方向、关键词、PubMed/arXiv 查询
├── data/                     # 已见论文 ID 与 JSONL 元数据
├── inbox/                    # 每日/隔日候选论文清单
├── library/
│   ├── index.md
│   ├── log.md
│   ├── papers/               # 精读论文笔记
│   ├── sources/              # 来源登记页，连接原始资料和长期笔记
│   ├── concepts/             # 概念、方法、数据集、指标
│   ├── questions/            # 长期研究问题、阶段性答案和证据缺口
│   └── synthesis/            # 分层综述与阶段性判断
├── raw/
│   ├── pdfs/
│   ├── assets/
│   ├── fulltext/
│   └── notes/
├── scripts/
│   ├── fetch_arxiv.py
│   └── fetch_pubmed.py
└── templates/
    ├── paper-note.md
    ├── question-note.md
    ├── source-note.md
    └── synthesis-note.md
```

## 快速使用

生成昨天的候选论文：

```powershell
python .\scripts\fetch_arxiv.py --yesterday --include-seen
python .\scripts\fetch_pubmed.py --yesterday --include-seen
```

查看：

```text
inbox/YYYY-MM-DD-arxiv.md
inbox/YYYY-MM-DD-pubmed.md
```

然后可以让 Codex 处理候选清单：

```text
请根据 AGENTS.md，阅读最新的 arXiv 和 PubMed inbox，按 A/B/C/D 层筛选，列出最值得精读的 5 篇，并说明哪些只适合作为方法参考。
```

## 原始资料层

项目采用两层来源管理：

- `raw/` 保存原始或最小加工资料，例如 PDF、全文抓取、图表和手工摘录。这里的文件应视为不可变证据。
- `library/sources/` 保存来源登记页，记录原始链接、raw 文件位置、抓取状态和对应的长期论文笔记。

长期解读、判断和综合结论只写入 `library/`，不要直接改写 `raw/` 中的原始资料。

## 长期问题层

`library/questions/` 用于沉淀高价值研究问题。每个问题页应包含：

- 当前短答案。
- 为什么这个问题重要。
- 当前证据。
- 证据缺口。
- 下一步阅读目标。

当日常问答中出现可长期复用的问题时，应回写到 `library/questions/`，而不是只停留在聊天记录里。

## 推荐节奏

- 每天 09:00：自动更新前一天的 `inbox/`，并通过 Gmail 发送中文摘要提醒。
- 每 2-3 天：从 A/B 层里选 2-5 篇做精读笔记。
- 每周：更新 `library/synthesis/`，记录近视检测方向是否有真正新增工作，以及可迁移的多模态方法。

## 每日邮件提醒

Codex 自动化任务 `Daily myopia paper email update` 会每天 09:00 运行，并将摘要发送到已配置的 Gmail 地址。

邮件主题格式：

```text
[论文更新] 近视多模态论文日报 - YYYY-MM-DD
```

邮件正文会包含当天目标日期、A/B/C/D 分层统计、最值得阅读的论文、建议动作，以及本地 `inbox/` 文件路径。

## 配置建议

编辑 `config/watchlist.json`：

- 如果 A 层结果太少，把 `lookback_days` 从 7 调到 14 或 30。
- 如果 C/D 层噪声太多，提高 `min_score`。
- 如果 PubMed 请求较频繁，在 `ncbi_email` 中填写你的邮箱，便于符合 NCBI 自动化工具建议。

## 手动重跑指定日期

```powershell
python .\scripts\fetch_arxiv.py --date 2026-05-12 --include-seen
python .\scripts\fetch_pubmed.py --date 2026-05-12 --include-seen
```

## Wiki 健康检查

运行：

```powershell
$env:PYTHONDONTWRITEBYTECODE='1'
python .\scripts\lint_wiki.py
```

当前 lint 会检查：

- 论文笔记是否缺 source page、层级、数据模态、局限等关键字段。
- source page 是否缺来源字段、是否链接回论文笔记。
- `library/index.md` 是否遗漏论文、来源、概念或综述页。
- 概念页是否孤立。
- source page 是否还没有本地 PDF 或全文归档。

`ERROR` 代表结构需要修复；`WARN` 通常代表需要人工补充或后续归档。
