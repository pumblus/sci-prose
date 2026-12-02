# Nature-Family Summary Paragraph Guide

Load this reference **only** when drafting or reviewing a summary paragraph for *Nature*, *Nature Methods*, *Nature Biomedical Engineering*, *Nature Machine Intelligence*, or when `--venue nature` is active. Standard CS/IEEE/Elsevier abstracts follow different rules (no citations, explicit metric deltas at close).

## 1. Active Parameters (Defaults for Nature Family)

- **Length**: `~200` words target (`300` words ceiling only when Move 7 is present).
- **Citations**: Permitted and expected in Nature summary paragraphs.
- **Numbers & acronyms**: **Essentiality filter** — retain a number or acronym *only* if the magnitude itself is the core discovery or the acronym is universally recognized across disciplines. Strip sample sizes ($N$), grid dimensions, hyperparameter values, $p$-values, and field-internal acronyms from Moves 1–3.
- **Math symbols**: Zero equations or algebraic notation.

## 2. The Seven Rhetorical Moves

Every sentence in the summary paragraph must map to one move, in order:

| Move | Role | Budget | Audience & Verification Test |
| :---: | :--- | :---: | :--- |
| **1** | **Field introduction** | `1–2` sents | Comprehensible to a scientist in *any* discipline; establishes broad context. |
| **2** | **Detailed background** | `2–3` sents | Comprehensible to scientists in related disciplines; narrows to the mechanism. |
| **3** | **Problem statement** | `1` sent | States the specific gap, bottleneck, or unresolved question (`However, ...`). |
| **4** | **Main result** | `1` sent | **Must** open with an explicit result marker (`"Here we show..."`, `"We found..."`, `"We demonstrate..."`). |
| **5** | **Result vs. prior belief** | `2–3` sents | Explains what the result reveals relative to prior assumptions or how it works conceptually. |
| **6** | **General context** | `1–2` sents | Places the finding back into the immediate field's frame. |
| **7** | **Broader perspective** *(optional)* | `2–3` sents | Accessible to any scientist; states what the work enables without overclaiming. |

## 3. Abstract-Specific Voice & Cadence Adjustments

- **Cut throat-clearing**: Delete meta-openers announcing the act of writing (*"In this paper we present..."*, *"This study investigates..."*). State the finding directly in Move 4.
- **Preserve background passives (Moves 1–2)**: Field-level background statements (*"Mitotic spindles are assembled by motor proteins"*) naturally use passive voice to keep the biological/physical object in focus. Shift to first-person active at Move 4 (`"Here we show..."`) and stay active through Move 7.
- **Uniform declarative rhythm**: Skip the paragraph sentence-length variation check on summary paragraphs; compressed declarative sentences under a hard word budget are expected.

## 4. Move-Tagged Audit Output (Review Mode)

When reviewing an abstract in Review Mode, render the move map first before listing findings:

```text
[1 Field intro]      <Sentence 1>
[2 Background]       <Sentences 2–3>
[3 Problem]          <Sentence 4>
[4 Result ✓]         <Sentence 5 — ✓ only if explicit "Here we show" marker is present>
[5 vs prior belief]  <Sentences 6–7>
[6 General context]  <Sentence 8>
[7 Broader]          <Sentence 9>

Moves present: 1 2 3 4 5 6 7 (in order) | Word count: XXX (target 200)
```

- **Severity**: Missing required move (especially Move 4) = `CRITICAL`; moves out of sequence, word ceiling exceeded, or non-essential numbers/acronyms in Moves 1–3 = `MAJOR`; sentence budget off by 1 = `MINOR`. Flag undefined jargon in Moves 1–2 as untagged **Accessibility notes**.
