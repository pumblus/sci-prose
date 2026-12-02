---
name: sci-prose
version: 1.0.0
description: >
  Draft, rewrite, review, and pre-flight lint LaTeX scientific manuscripts and
  rebuttals for CV, ML, medical imaging (CVPR, ICCV, ECCV, NeurIPS, ICML, ICLR,
  MICCAI, MedIA, IEEE TMI/TPAMI) and Nature-family summary paragraphs. Use when
  polishing academic prose, removing AI clichés, tightening nominalizations or
  parenthesis bloat, auditing clarity, or validating LaTeX stylometrics and
  compilation.
license: MIT
compatibility: antigravity claude-code codex opencode
allowed-tools: [Read, Write, Edit, Grep, Glob, Bash]
---

# sci-prose

Write and edit peer-reviewed prose anchored to authentic published cadence (**_live-water_**) and verified empirical assets (**_source-truth_**). Preserve 100% of verified numbers, equations, statistical tests, and citation keys.

## Context Pointers

Load only the reference matching the active task:

- **Conference/journal papers or rebuttals** — read [`references/cv_med_corpus_live_water.md`](references/cv_med_corpus_live_water.md) for stylometric baselines, domain verb replacements, and verbatim published exemplars by section.
- **Nature-family summary paragraphs** (*Nature, Nature Methods, Nature BME, Nature Machine Intelligence*) — read [`references/nature_summary_paragraph.md`](references/nature_summary_paragraph.md) for the 7-move summary architecture, sentence budgets, and essentiality filter.
- **Project guardrails** — if `.sci-prose.json` (or legacy `.academic-lint.json`) exists in the manuscript or workspace root, read it for project-locked internal bans, custom acronyms, and zero-math zones.

## Modes

- **Rewrite mode (default)**: Audit and edit the target text (or draft from scratch), then pass the linter gate.
- **Review mode** (when asked to *review*, *critique*, *score*, or *walk through* without editing files):
  - **Report**: Group repeated issues once (count + 2 concrete before/after edits + remaining line numbers). Show `CRITICAL` (misleading number, renamed technical term, missing required abstract result move) and `MAJOR` (buried predicate `>12w`, heavy nominalization, dangling modifier, AI cliché cluster, missing gap) in full with a one-sentence rationale. Collapse `MINOR` items into one-line `location: original -> revision` entries. Place substantive author-data questions under untagged `Content notes`.
  - **Interactive**: Walk paragraph by paragraph (`original -> revised -> key changes`) and pause for confirmation.

## Process

1. **Lock register & load _live-water_**:
   - Inspect `main.tex` / preamble (or ask/infer venue) to lock citation grammar:
     - **Author-Year (`cas-dc` *MedIA, ICML, ICLR*)**: `\citet{...}` as grammatical subject/object, `\citep{...}` as parenthetical support; Roman `e.g.,` / `i.e.,` in Elsevier `cas-dc`.
     - **Numeric `[1, 2]` (*CVPR, ICCV, ECCV, IEEEtran, MICCAI*)**: `\cite{...}` as support; pair named subjects with citations (*"Wang et al.~\cite{a} show..."* or *"prior work~\cite{a}..."*).
   - Read the matching context pointer above and review 2–3 verbatim exemplars for the target section (plus 2–3 sentences from a local neighbor paper if available) to calibrate syntactic rhythm.
   - *Done when*: citation mode is locked and verbatim human exemplars for the target section are in context.

2. **Verify _source-truth_**:
   - Rank authority strictly: `Raw JSON/CSV Logs & Source Code & Original PDFs > Notes/Blueprints > Memory`.
   - Recompute deltas (`pp` or `%`) from unrounded logs on matching splits; align equations, loss weights, and fallback order with code; cross-check `\ref{tab:...}` and `\ref{fig:...}` against finalized floats; trace cited numbers to primary sources.
   - Extract defined terms, group names, and module labels from `Methods` to enforce the **_banana rule_** across all sections.
   - *Done when*: every number, symbol, baseline mechanism, and locked term in scope is verified against primary artifacts.

3. **Apply craft**:
   - Draft or revise using the **Craft Reference** below and the lexical tables in [`references/cv_med_corpus_live_water.md`](references/cv_med_corpus_live_water.md).
   - *Done when*: every paragraph satisfies storyline tension, phenomenon-led voice, parenthesis restraint, and terminological consistency.

4. **Pass the _green linter_ gate**:
   - Run `scripts/lint_manuscript.py` located alongside this `SKILL.md`:
     ```bash
     # LaTeX manuscript (follows \input / \include automatically)
     python3 <skill-dir>/scripts/lint_manuscript.py --tex <path/to/main.tex> [--bib <refs.bib>] [--section "<Section>"] [--venue auto|media|author-year|numeric|nature] [--compile]
     # Plain text / Markdown excerpt (or --stdin)
     python3 <skill-dir>/scripts/lint_manuscript.py --text <path/to/draft.md> [--venue auto|nature]
     ```
   - Resolve all `FAIL` items and revise paragraphs triggering cadence, parenthesis-density, or micro-syntax `WARN` items.
   - *Done when*: `lint_manuscript.py` exits with `0 FAIL` and all actionable `WARN` items in the edited scope are resolved.

5. **Triage external reviews** (when merging reviewer or coauthor feedback):
   - Accept verified math, code, metric, and layout fixes.
   - Reject defensive micro-disclaimers, parenthetical number dumps that duplicate tables, and requests to inline code-level numerical hygiene (`1e-8`, clamps) into `Method` equations.
   - *Done when*: valid technical fixes are merged without inflating parenthesis or inline math density.

---

## Craft Reference

### 1. _Evolutionary tension_ (`Abstract`, `Introduction`, `Related Work`)
- **Generational ladder**: Group prior work by evolutionary stages (*manual configuration $\to$ partial automation $\to$ monolithic search*), showing how each solved its predecessor's bottleneck while exposing a deeper assumption. Name at most 2–3 directly contrasted works per paragraph; group secondary citations by mechanism (`\cite{a,b,c}`).
- **Contrasting extremes**: Expose the gap by contrasting two concrete operational extremes within the same stream (*empty background slice vs. organ-dense slice*; *static frame vs. abrupt occlusion*) to crystallize 1–2 structural dilemmas.
- **Conceptual shift first**: Open the proposal paragraph with the representational or paradigm shift in one plain sentence (*"Instead of enforcing X, we formulate Y..."*) before naming modules.
- **Assumption-breakdown closure (`Related Work`)**: End each subsection with 1–2 crisp sentences naming the shared hidden assumption and why it fails under the target regime.

### 2. _Canonical abstraction_ (`Methodology`)
- **Operator + _zero-symbol intuition_**: Pair every display equation immediately with a symbol-free physical, visual, or anatomical intuition sentence (*"Intuitively, Eq. (4) attenuates..."*).
- **Prose boundary summaries**: State domain safeguards and limiting cases in plain prose; keep code-level `if-else` branches, numerical floors (`1e-8`), and tensor clamps in code (`<= 12.0` inline `$...$` spans per 100 prose words).

### 3. _Finding-first_ & _visual-prose division_ (`Experiments`, `Discussion`)
- **Qualitative topic lead**: Open every analysis paragraph with a crisp qualitative finding (`<= 15–18` words), followed by the primary quantitative delta in sentence 2.
- **Table/text division of labor**: Prose states the **pattern, primary delta, and causal mechanism**; tables carry per-column detail. Keep non-citation parentheses `<= 0.60`/sentence (`>= 45%` of `Sec. 4–5` sentences parenthesis-free) and captions `<= 65w` (2–3 lines).
- **Three-step trade-off diagnosis**: Frame limitations directly: **(i) exact numeric gap or cost $\to$ (ii) physical/statistical cause $\to$ (iii) intentional design trade-off**.

### 4. _Phenomenon-led prose_ & micro-syntax
- **Varied subjects (`<= 1` `"We"` opener per paragraph)**: Reserve `"We ..."` for primary design choices. Lead remaining active sentences with **phenomena**, **operators/modules**, **ablation actions**, or **empirical pointers** (*"As shown in Table 2, ..."*). Keep natural passive voice (`10%–16%`) for invariant procedures (*"Intensities are clipped to..."*).
- **Active domain verbs**: Replace nominalizations (`perform an analysis of`, `achieve a reduction in`) with direct verbs (`analyze`, `reduce`, `align`, `mitigate`, `decouple`).
- **_Unburied predicate_ (`<= 12` words)**: Keep grammatical subjects within 12 words of their main verb; move long protocol qualifiers to the end or a separate sentence.
- **Concrete referents & finite clauses**: Follow sentence-initial `This` / `These` with an explicit noun (*"This distribution shift motivates..."*). End sentences on concrete nouns or metrics; write finite causal clauses (*"..., which halves memory overhead"*) or a short follow-up sentence instead of trailing `-ing` commentary or em-dashes.

### 5. _Banana rule_ & claim calibration
- **_Banana rule_ (zero synonym drift)**: Use the exact same label for each module, cohort, domain split, and metric across `Abstract`, `Methods`, `Experiments`, tables, and captions.
- **Dual acronym definition**: Define every non-universal acronym independently at first use in both `Abstract` and main text; drop custom acronyms used fewer than 3 times.
- **Evidence-calibrated claims**: Pair comparative verbs (*outperforms, reduces, halves*) with exact deltas and float pointers; attach statistical tests ($p$ or 95% CI) to *"significantly"*; report non-significant gaps ($p \ge 0.05$) as *"no statistically significant difference is detected"*.
