# sci-prose

[English](README.md) | **简体中文**

[![License: MIT](https://img.shields.io/badge/license-MIT-2f8f57?style=flat-square)](LICENSE)
![Python](https://img.shields.io/badge/python-3.9%2B%20stdlib%20only-1c1a15?style=flat-square)
![Scope](https://img.shields.io/badge/scope-CV%20%C2%B7%20ML%20%C2%B7%20Medical%20Imaging%20%C2%B7%20Nature-1c1a15?style=flat-square)

面向 **计算机视觉（CV）、机器学习（ML）与医学影像** 顶会/顶刊论文（*CVPR, ICCV, ECCV, NeurIPS, ICML, ICLR, MICCAI, MedIA, IEEE TMI/TPAMI*）及 ***Nature* 系列摘要段** 的 Agent Skill 与零依赖 LaTeX 预检 Linter。

## 核心特点

1. **活水语料（拒绝 AI 自喂）**：[`references/cv_med_corpus_live_water.md`](references/cv_med_corpus_live_water.md) 基于 27 篇已发表论文（$N = 14,257+$ 句）提炼实证句长/节奏基线、高频领域动词替换表与 100% 原始发表范句，不包含任何填空式句型模板。
2. **源头事实锁定**：严格核对原始日志、代码与公式，保持所有经核验的数值、统计检验与引用键 100% 不变；执行全稿零同义漂移（*banana rule*）与摘要/正文双向缩写规范。
3. **零依赖确定性 Linter**：[`scripts/lint_manuscript.py`](scripts/lint_manuscript.py)（纯 Python 标准库）自动展开多文件 `\input` / `\include` LaTeX 源码、按导言区自动识别会议/期刊引用规范，检查句长节奏、括号与行内公式密度、`.bib` 缺失键与表格引用顺序，并支持 `--compile` 联动 `latexmk` 日志与 PDF 页脚防撞检查。同时也支持直接检查纯文本或 Markdown（`--text` / `--stdin`）。

## 修改前后对比

常见的大模型实验分析段落喜欢把大量数据塞进括号里，既重复表格内容，又把真正的因果机制埋在括号中：

> **改前** *(2 句、6 个非引用括号、夹带 AI 高频词与悬垂分词)*  
> Across the continuous multi-center stream (Table 3, Fig. 4), our method seamlessly maintains high segmentation accuracy (81.4% vs. 81.6% under episodic reset, a negligible drift of -0.2 pp), underscoring its superiority over buffer-based baselines (74.2%, -3.1 pp). In contrast, on the low-contrast site (Site D, the fourth domain), Method A (due to cross-site feature mixing) drops by 6.4 pp (68.1% to 61.7%), falling below unadapted inference (63.0%).

> **改后** *(3 句、1 个括号、定性结论先行 + 因果机制做主语)*  
> Multi-center streams remain stable without periodic resets. As shown in Table 3 and Fig. 4, our method stays within 0.2 pp of its episodic-reset baseline across all four sites. In contrast, cross-site feature mixing in Method A reduces Site D accuracy by 6.4 pp, dropping it below unadapted inference (63.0%).

## 安装

推荐通过 Agent Skills CLI 一行安装（支持 Claude Code、Codex、Antigravity、Cursor、OpenCode 等）：

```bash
npx skills add pumblus/sci-prose
```

如果不使用 Node.js，也可以直接克隆并软链到论文工作区：

```bash
git clone https://github.com/pumblus/sci-prose ~/Projects/sci-prose
ln -s ~/Projects/sci-prose /path/to/paper-workspace/.agents/skills/sci-prose
```

## Linter 快速上手

```bash
# 从 LaTeX 导言区自动识别会议/期刊规范并检查全文（自动展开 \input / \include）
python3 scripts/lint_manuscript.py --tex main.tex --bib refs.bib

# 仅检查单个章节，并运行 latexmk 编译日志与 PDF 页脚间距检查
python3 scripts/lint_manuscript.py --tex main.tex --section "Experiments" --compile

# 显式指定目标体裁（auto | media | author-year | numeric | nature）
python3 scripts/lint_manuscript.py --tex main.tex --venue nature

# 检查纯文本 / Markdown 草稿或 rebuttal（支持管道输入）
python3 scripts/lint_manuscript.py --text draft.md
pbpaste | python3 scripts/lint_manuscript.py --stdin --venue nature
```

### 支持的会议/期刊配置

| `--venue` | 自动识别依据 | 引用语法 | 专项检查 |
| :--- | :--- | :--- | :--- |
| `numeric` | `cvpr`/`iccv`/`eccv`、`IEEEtran`、`llncs`、`natbib[numbers]` | `\cite{...}` | 拦截引用作名词（`In \cite{a}`）、booktabs 三线表、图注长度 |
| `author-year` | `natbib[authoryear]`、`icml*`、`iclr*_conference` | `\citet` / `\citep` | 拦截混用 `[1]` 编号引用、嵌套括号 `(\citep{...})`、引用作名词 |
| `media` | `\documentclass{cas-dc}` | `\citet` / `\citep` | 包含 `author-year` 全部规则 + `cas-dc` 双栏表 `width/cols/pos` 检查 |
| `nature` | 显式传入 `--venue nature` | 数字 / 上标 | 摘要严格无代数公式、300 词上限、Move-4 核心结果引导语检查 |

### 项目级自定义配置（`.sci-prose.json`）

在论文目录或工作区根目录放置 `.sci-prose.json`（同时兼容 `.academic-lint.json`），用于锁定项目内部禁用词（防止 `v1`、`abl_*`、`TODO` 等泄入正文）和必检缩写：

```json
{
  "venue": "auto",
  "zero_math_sections": ["abstract", "conclusion"],
  "strict_zero_math": false,
  "forbidden_internal_patterns": ["\\bv1\\b", "\\babl_[a-z0-9_]+\\b", "\\bTODO\\b"],
  "non_code_texttt_tokens": ["Dice", "HD95"],
  "acronyms": {
    "MRI": "magnetic\\s+resonance\\s+imaging\\s*\\(\\s*MRI\\s*\\)",
    "HD95": "95th[- ]percentile\\s+Hausdorff\\s+distance\\s*\\(\\s*HD95\\s*\\)"
  }
}
```

## 仓库结构

```text
sci-prose/
├── SKILL.md                        # Agent Skill 核心指令与学术写作工艺
├── references/
│   ├── cv_med_corpus_live_water.md # 实证文体学基线、领域动词表与原始发表范句
│   └── nature_summary_paragraph.md # Nature 系列 7-move 摘要写作与审查指南
├── scripts/
│   └── lint_manuscript.py          # 零依赖 LaTeX 与纯文本预检 Linter
└── tests/
    └── test_lint.py                # 标准库 unittest 回归测试集
```

## 运行测试

```bash
python3 -m unittest discover -s tests -v
```

## 使用边界与学术规范

`sci-prose` 用于提升作者原创草稿的表达清晰度、事实一致性与 LaTeX 排版规范性。本工具**不**以绕过 AI 检测器、伪造实验数据或规避期刊/会议 AI 使用披露政策为目的。

## 致谢

本项目的理念受到 [AIScientists-Dev/academic-humanizer](https://github.com/AIScientists-Dev/academic-humanizer)（MIT）、[blader/humanizer](https://github.com/blader/humanizer)（MIT）与 [koaeraser/ARMS](https://github.com/koaeraser/ARMS) 的启发。仓库中的实证文体学统计、原始语料摘录与确定性 Linter 均为独立编写。
