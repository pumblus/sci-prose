# sci-prose

[![License: MIT](https://img.shields.io/badge/license-MIT-2f8f57?style=flat-square)](LICENSE)
![Python](https://img.shields.io/badge/python-3.9%2B%20stdlib%20only-1c1a15?style=flat-square)
![Scope](https://img.shields.io/badge/scope-CV%20%C2%B7%20ML%20%C2%B7%20Medical%20Imaging%20%C2%B7%20Nature-1c1a15?style=flat-square)

An agent skill and zero-dependency LaTeX pre-flight linter for peer-reviewed **CV, ML, and medical imaging manuscripts** (*CVPR, ICCV, ECCV, NeurIPS, ICML, ICLR, MICCAI, MedIA, IEEE TMI/TPAMI*) and ***Nature*-family summary paragraphs**.

## Why `sci-prose`

1. **Live-Water Corpus (Zero AI Self-Feeding)**: [`references/cv_med_corpus_live_water.md`](references/cv_med_corpus_live_water.md) anchors style to empirical baselines from 27 published papers ($N = 14,257+$ sentences), corpus-frequency domain verbs, and verbatim human exemplars, with zero fill-in-the-blank templates.
2. **Source-Truth Invariance**: Audits every number, delta, equation, and citation key against primary logs/code; enforces zero synonym drift (*banana rule*) and dual abstract/body acronym discipline.
3. **Deterministic Pre-Flight Linter**: [`scripts/lint_manuscript.py`](scripts/lint_manuscript.py) (pure Python stdlib) expands multi-file `\input` LaTeX trees, auto-detects venue citation rules, checks cadence/parenthesis/math density, validates `.bib` keys and table order, and optionally verifies `latexmk` compilation and PDF footer clearance. Also runs on plain text or Markdown (`--text` / `--stdin`).

## Before / After

Typical LLM result paragraphs stuff parenthetical tuples into every sentence and duplicate the table:

> **Before** *(2 sentences, 6 non-citation parentheses, buried causal mechanism)*  
> Across the continuous multi-center stream (Table 3, Fig. 4), our method seamlessly maintains high segmentation accuracy (81.4% vs. 81.6% under episodic reset, a negligible drift of -0.2 pp), underscoring its superiority over buffer-based baselines (74.2%, -3.1 pp). In contrast, on the low-contrast site (Site D, the fourth domain), Method A (due to cross-site feature mixing) drops by 6.4 pp (68.1% to 61.7%), falling below unadapted inference (63.0%).

> **After** *(3 sentences, 1 parenthesis, qualitative lead + causal subject)*  
> Multi-center streams remain stable without periodic resets. As shown in Table 3 and Fig. 4, our method stays within 0.2 pp of its episodic-reset baseline across all four sites. In contrast, cross-site feature mixing in Method A reduces Site D accuracy by 6.4 pp, dropping it below unadapted inference (63.0%).

## Install

Clone anywhere (e.g., `~/Projects/sci-prose`) and link into your workspace or global skills folder:

```bash
git clone https://github.com/pumblus/sci-prose ~/Projects/sci-prose

# Project-local (Antigravity / Claude Code / Codex / OpenCode)
ln -s ~/Projects/sci-prose /path/to/paper-workspace/.agents/skills/sci-prose

# Or global
ln -s ~/Projects/sci-prose ~/.agents/skills/sci-prose
```

## Linter Quickstart

```bash
# Auto-detect venue from LaTeX preamble and audit full manuscript (follows \input / \include)
python3 scripts/lint_manuscript.py --tex main.tex --bib refs.bib

# Audit one section and verify latexmk logs + PDF footer clearance
python3 scripts/lint_manuscript.py --tex main.tex --section "Experiments" --compile

# Explicit venue register (auto | media | author-year | numeric | nature)
python3 scripts/lint_manuscript.py --tex main.tex --venue nature

# Plain text / Markdown draft (prose, cadence, AI-cliché, and micro-syntax checks)
python3 scripts/lint_manuscript.py --text draft.md
pbpaste | python3 scripts/lint_manuscript.py --stdin --venue nature
```

### Supported Venue Profiles

| `--venue` | Auto-detected from | Citation grammar | Special checks |
| :--- | :--- | :--- | :--- |
| `numeric` | `cvpr`/`iccv`/`eccv`, `IEEEtran`, `llncs`, `natbib[numbers]` | `\cite{...}` | Flags cite-as-noun (`In \cite{a}`), booktabs, float captions |
| `author-year` | `natbib[authoryear]`, `icml*`, `iclr*_conference` | `\citet` / `\citep` | Flags stray `[1]` cites, double parens `(\citep{...})`, cite-as-noun |
| `media` | `\documentclass{cas-dc}` | `\citet` / `\citep` | All `author-year` checks + `cas-dc` `table*` width/option rules |
| `nature` | explicit `--venue nature` | numeric / superscript | Strict zero-math in abstract, 300w ceiling, Move-4 result marker |

### Optional Project Config (`.sci-prose.json`)

Place `.sci-prose.json` (also reads `.academic-lint.json`) in your manuscript or workspace root to lock project-specific guardrails:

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

## Repository Layout

```text
sci-prose/
├── SKILL.md                        # Agent skill instructions and craft reference
├── references/
│   ├── cv_med_corpus_live_water.md # Empirical stylometrics, domain verbs, verbatim exemplars
│   └── nature_summary_paragraph.md # Nature 7-move summary paragraph guide
├── scripts/
│   └── lint_manuscript.py          # Zero-dependency LaTeX & plain-text pre-flight linter
└── tests/
    └── test_lint.py                # Standard-library unittest suite
```

## Testing

```bash
python3 -m unittest discover -s tests -v
```

## Scope & Ethics

`sci-prose` improves clarity, factual grounding, and LaTeX hygiene in author-owned drafts. It is **not** designed to evade AI detectors, fabricate data, or bypass venue disclosure policies.

## Acknowledgments

Inspired by [AIScientists-Dev/academic-humanizer](https://github.com/AIScientists-Dev/academic-humanizer) (MIT), [blader/humanizer](https://github.com/blader/humanizer) (MIT), and [koaeraser/ARMS](https://github.com/koaeraser/ARMS). All empirical stylometric tables, verbatim corpus excerpts, and the deterministic linter in `sci-prose` were authored independently.
