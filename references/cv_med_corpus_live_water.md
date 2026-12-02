# CV & Medical Imaging Empirical Stylometrics and Verbatim Live-Water Corpus

Compiled from **27 peer-reviewed papers** across top computer vision / machine learning conferences (*CVPR, ICCV, ICML, ICLR, NeurIPS, ACM MM*) and medical imaging journals (*Medical Image Analysis [MedIA], IEEE TMI, IJCV, Nature Methods*; $N = 14,257+$ prose sentences).

> **Anti-Overfitting Rule (Live Water Only)**: This file intentionally contains **zero** fill-in-the-blank `[...]` sentence templates and **zero** AI-written sample paragraphs. Use **Part 1** for quantitative cadence/verb calibration and **Part 2** to read authentic human sentences (Verbatim Exemplars) for syntactic rhythm before drafting.

---

## Part 1: Empirical Stylometric Baselines & Domain Lexical Table

### 1.1 Quantitative Cadence & Formatting Targets (Conferences & Journals)

| Stylometric Dimension | Published Human Baseline (*MedIA / TMI / CVPR / ICML*) | Typical Raw LLM Draft | Target Range for Drafts & Edits |
| :--- | :---: | :---: | :--- |
| **Mean sentence length** | `20.5–21.5` words | `31–44` words | **`18–23` words** paragraph average |
| **Short anchor sentences (`<= 15` words)** | `35%–38%` | `< 8%` | **`>= 25%` (at least 1–2 crisp `<= 15w` sentences per paragraph)** |
| **Long sentences (`> 32` words)** | `~15%` | `45%–65%` | **`<= 15%` (hard ceiling `36` words; zero consecutive `> 28w` sentences)** |
| **`"We ..."` sentence openers** | `4.0%–5.3%` | `30%–50%` | **`<= 1` `"We"` opener per paragraph** (lead with phenomena, modules, tables, or findings) |
| **Non-citation parenthesis density (`Sec. 4–5`)** | `0.38–0.53` parens/sentence (`21%–34%` of sents) | `1.5–2.5` parens/sentence (`> 75%` of sents) | **`<= 0.60` non-citation parens/sentence** (`>= 45%` of sentences in `Sec. 4–5` must be parenthesis-free) |
| **Passive voice rate (`is/are + V-ed`)** | `10%–15%` | `< 4%` or `> 35%` | **`10%–16%`** (use naturally for data preprocessing, normalization, and protocol invariants) |
| **Em-dashes (`—`) & fake-depth `-ing` tails** | Near zero (`< 2` per paper) | `2–4` per paragraph | **Write `0` em-dashes and `0` superficial tails (`..., highlighting / underscoring / paving...`); linter hard-fails clusters** |
| **Inline math density (`Sec. 3 Method`)** | `8–12` spans / 100w | `14–19` spans / 100w | **`<= 12.0` `$...$` spans per 100 prose words** (pair display equations with zero-symbol intuition sentences; keep `1e-8`/clamps in code) |

### 1.2 Zero-Occurrence AI Clichés & Smothered Verbs $\to$ Domain Verbs

- **Tier-1 Zero-Occurrence AI Bans (Hard FAIL)**: `delve`, `underscore`, `intricate`, `tapestry`, `testament`, `realm`, `meticulously`, `groundbreaking`, `boasts`, `paves the way`, `bridges the gap`, `of paramount importance`, `sheds light on`, `it is worth noting that`, `it should be emphasized that`.
- **Tier-2 Overused AI Verbs (WARN at 1–2 uses, FAIL at `>= 3`)**: `leverage` (prefer `use`, `exploit`, `condition on`), `showcase` (prefer `demonstrate`, `show`, `plot`), `pivotal`, `seamless / seamlessly`, `foster`.

| Rhetorical Function | Banned AIGC / Inflated Phrasing | Authentic CV & Medical Imaging Verbs (with Corpus Frequency) |
| :--- | :--- | :--- |
| **Feature & distribution alignment** | *seamlessly integrates, harmonizes, bridges the gap* | `aligns` (`87×`), `calibrates` (`29×`), `anchors` (`10×`), `aggregates`, `projects`, `conditions ... on` |
| **Error & artifact reduction** | *eradicates, completely eliminates, solves* | `mitigates` (`37×`), `alleviates` (`25×`), `suppresses` (`9×`), `curbs`, `attenuates`, `halves` |
| **Factor separation** | *delves into the intricate relationship between* | `disentangles ... from ...` (`25×`), `decouples`, `separates`, `isolates`, `insulates ... against` |
| **Failure & degradation diagnosis** | *catastrophically fails, completely breaks down* | `collapses` (`46×`), `degrades` (`25×`), `drifts`, `suffers from`, `amplifies noise`, `distorts` (`8×`) |
| **Invariance & stability** | *guarantees 100% safety, effortlessly maintains* | `preserves` (`26×`), `retains` (`23×`), `maintains`, `leaves ... unchanged`, `reverts to` |
| **Computational & memory cost** | *boasts low memory, suffers from huge overhead* | `incurs` (`4×`), `imposes` (`16×`), `requires`, `consumes`, `scales linearly with`, `discards` (`13×`) |
| **Quantitative comparison** | *proves universal superiority, overwhelmingly beats* | `outperforms` (`98×`), `surpasses` (`13×`), `exceeds` (`9×`), `trails` (`1×`), `matches ... within X%` |
| **Empirical & causal attribution** | *undeniably proves, confirms without doubt* | `validates` (`60×`), `corroborates`, `verifies`, `stems from` (`7×`), `arises from` (`14×`), `is attributed to` (`19×`) |
| **Logical transitions** | *Moreover, ... Furthermore, ... Additionally, ... Notably, ...* | Let sentence order carry continuity; for true turns use `However,` (`254×`), `In contrast,` (`71×`), `Specifically,` (`46×`), `Instead,` (`24×`), `To this end,` (`29×`) |
| **Smothered verbs (nominalizations)** | *performs an analysis of, conducts an assessment of, achieves a reduction in, makes an adjustment to, provides a description of* | `analyzes`, `assesses`, `evaluates`, `reduces`, `adjusts`, `describes`, `estimates`, `quantifies`, `compares` |
| **Dead-weight clutter** | *due to the fact that, in light of the fact that, on the basis of, in order to, there are several studies that show* | `because`, `since`, `based on`, `to`, `prior studies show` |

### 1.3 Conference vs. Journal Register Differences (Auto-Handled by Linter & Skill)

| Feature | CV / ML Conferences (*CVPR, ICCV, ECCV, NeurIPS, ICML, MICCAI*) | Medical & CV Journals (*MedIA `cas-dc`, IEEE TMI, TPAMI*) |
| :--- | :--- | :--- |
| **Citation syntax** | Numeric `\cite{...}` (`[1, 2]`) for IEEE/CVF/LNCS; Author-Year `\citet/\citep` for ICML/ICLR | Harvard Author-Year `\citet/\citep` for Elsevier *MedIA* (`cas-dc`); Numeric `[1]` for IEEE *TMI/TPAMI* |
| **Latin abbreviations** | Italicized `\textit{e.g.},` / `\textit{i.e.},` / `\textit{et al.}` (standard in CVPR/ICML templates) | Roman `e.g.,` / `i.e.,` / `et al.` in Elsevier *MedIA* |
| **Math in `Introduction`** | Light notation allowed for complexity ($O(N)$), tensor shapes, or core problem setup | Keep `Abstract`, `Intro`, and `Conclusion` free of heavy symbol definitions (strict zero-math when configured) |
| **Typographic emphasis** | Moderate use of `\textbf{Dilemma 1}`, `\paragraph{...}`, and concise bulleted contributions | Cleaner continuous prose; reserve `\textbf{}` for table maxima and section/paragraph headers |
| **Page budget & floats** | Strict 8–9 page body limit; compact captions (`<= 55w`), tight 1-paragraph `Related Work` subsections | 12–16 pages typical; dedicated `Discussion` section with subgroup, failure-case, and runtime analysis |

---

## Part 2: Verbatim Human Exemplars by Section (100% Authentic Published Sentences)

Read these authentic excerpts before drafting to internalize human sentence cadence, length variation, and argument flow. **Borrow only the rhythm and logical movement—never copy domain content.**

### 2.1 `Introduction`: Evolutionary Context, Concrete Dilemmas & Paradigm Shift

- **Tracing evolutionary progression instead of listing papers (`MaAS`, *ICML* 2025)**:
  > *"Early multi-agent systems, such as CAMEL, AutoGen, and MetaGPT, while delivering specialized capacity, often heavily rely on manual configurations, including prompt engineering, agent profiling, and inter-agent communication pipelines. More recently, the research community has shifted toward automating multi-agent system design. For instance, DsPy and EvoPrompting automate prompt optimization, GPTSwarm and G-Designer optimize inter-agent communication, and EvoAgent and AutoAgents self-evolve agent profiling. Nevertheless, they typically focus on automating specific aspects of the system. Subsequently, ADAS, AgentSquare, and AFlow broaden the design search space. These state-of-the-art (SOTA) methods optimize a single, complex (multi-)agent workflow for a given dataset via different search paradigms."*
  - *Why it works*: Groups 12+ papers into a 3-step historical ladder (*manual $\to$ partial automation $\to$ monolithic workflow search*) so the reader immediately sees the ceiling of the current paradigm.

- **Exposing the core bottleneck via concrete contrasting examples (`MaAS`, *ICML* 2025)**:
  > *"Although the paradigm of searching for a one-size-fits-all multi-agent system appears sufficient to optimize performance-related metrics such as accuracy and pass@k, its performance is largely constrained on resource-related metrics, such as token cost, LLM calls, and inference latency (**Dilemma 1**). However, this is far from an optimal solution: for example, in mathematical benchmarks, Ph.D.-level abstract algebra may indeed require complicated, token-heavy systems, while simple elementary-level arithmetic works well with a single zero-shot I/O. This paradigm becomes even more problematic when applied to benchmarks across multiple task domains (**Dilemma 2**): for instance, in the GAIA benchmark, there is no single system that is optimal for both file reading and web searching tasks, leaving practitioners with no alternative but to split the benchmark and optimize separately."*
  - *Why it works*: Uses concrete, everyday task contrasts (*Ph.D. algebra vs. elementary arithmetic*) to make the flaw of a "one-size-fits-all" assumption undeniable before proposing anything.

- **Pivoting from a static object to a conditional distribution (`MaAS`, *ICML* 2025)**:
  > *"To address this challenge, we shift away from the pursuit of a monolithic agentic system, instead optimizing the **agentic supernet**, a probabilistic and continuous distribution of agentic architectures."*

- **Framing operational and deployment constraints (`SicTTA`, *MedIA* 2026; `ADAPT`, *NeurIPS* 2025; `CriticalLookSegTTA`, *ACM MM* 2024)**:
  > - *"These constraints are particularly problematic in clinical environments, such as real-time diagnosis or surgical assistance, where the need for immediate processing of individual images renders large batch sizes impractical."* (`SicTTA`, *MedIA* 2026)
  > - *"In streaming scenarios, where test samples arrive sequentially and inference must be performed online, iterative optimization is prohibitively expensive."* (`ADAPT`, *NeurIPS* 2025)
  > - *"Unless otherwise specified, all experiments are conducted with a batch size (BS) of 1, mirroring real-world scenarios where the test samples often arrive one by one in an online manner."* (`CriticalLookSegTTA`, *ACM MM* 2024)

- **Pinpointing the trade-off or overlooked structure in prior baselines (`TTN`, *ICLR* 2023; `ADAPT`, *NeurIPS* 2025; `SFS`, *MedIA* 2024)**:
  > - *"We identify that CBN and TBN are in a trade-off relationship (Fig. 1), in the sense that one of each shows its strength when the other falls apart."* (`TTN`, *ICLR* 2023)
  > - *"Despite advances in efficiency and data accessibility, existing TTA approaches still overlook how class-conditional feature distributions are structured."* (`ADAPT`, *NeurIPS* 2025)
  > - *"However, the detail of region borders can suffer even in the presence of a large Dice score."* (`SFS`, *MedIA* 2024)

### 2.2 `Related Work`: Cross-Domain Analogy & Assumption Critique

- **Drawing structural analogies to mature fields (`MaAS`, *ICML* 2025)**:
  > *"Automating the design of agentic systems is an emerging topic, yet the history of AutoML provides clear precedents. Notably, the progression of agentic automation mirrors that of neural architecture search (NAS). In NAS, however, these black-box methods were eventually eclipsed by efficient supernet training, culminating in seminal works like DARTS and SNAS."*

- **Critiquing off-the-shelf applicability and source bias (`SicTTA`, *MedIA* 2026; `IGTTA`, *IEEE TMI* 2025; `FunOTTA`, *IEEE TMI* 2026)**:
  > - *"Although effective, these methods utilize auxiliary networks and engage specific training strategies during source model training, making it impossible to adapt arbitrary pre-trained models to target downstream tasks."* (`SicTTA`, *MedIA* 2026)
  > - *"Also, these methods do not lend themselves to off-the-shelf adaptation, as they rely on modifying the training procedure by learning extra networks."* (`IGTTA`, *IEEE TMI* 2025)
  > - *"Previous methods create prototypes using the frozen classifier; however, this can introduce heavy source bias, which is particularly detrimental in challenging target domains."* (`FunOTTA`, *IEEE TMI* 2026)

### 2.3 `Methodology`: Physical Intuition, Safeguards & Limiting Cases

- **Explaining module roles and safeguards without code `if-else` jargon (`TestFit`, *MedIA* 2024; `DTTA`, *MedIA* 2021; `IGTTA`, *IEEE TMI* 2025)**:
  > - *"OGNet keeps its hypothesis derived from the original training set to prevent the model from collapsing, while SuppNet seeks to fit the test data distribution."* (`TestFit`, *MedIA* 2024)
  > - *"The reasoning for the threshold-based switching is as follows: in the initial steps of the test-time adaptation, the predicted segmentations will likely be extremely corrupted."* (`DTTA`, *MedIA* 2021)
  > - *"Intuitively, the voxel manifold regularizer constrains the per-pixel functional divergence of $\theta^*$ from $\theta_{\text{ERM}}$, whereas the class-ratio manifold regularizer ensures that the distribution of class types per slice does not diverge."* (`IGTTA`, *IEEE TMI* 2025)

- **Clean symbol binding and limiting-case analysis (`SicTTA`, *MedIA* 2026; `FSM`, *MedIA* 2022; `TTN`, *ICLR* 2023)**:
  > - *"Test time inference is conducted on individual images $x \in \mathbb{R}^{C_0 \times H \times W}$, where $C_0$, $H$, and $W$ denote the channels, height, and width of the input image."* (`SicTTA`, *MedIA* 2026)
  > - *"When $\beta$ equals 0, fine generation reduces to the target image; when $\beta$ equals 1, fine generation approaches coarse generation."* (`FSM`, *MedIA* 2022)
  > - *"Intuitively, we linearly interpolate between CBN and TBN so that TBN has a larger weight than CBN if the standardization needs to be adapted toward the test data."* (`TTN`, *ICLR* 2023)

### 2.4 `Experiments & Discussion`: Crisp Quantitative Reporting & Honest Limitations

- **Reporting quantitative gains and baseline failures without parenthesis overload (`IGTTA`, *IEEE TMI* 2025; `MSFA`, *IEEE TMI* 2024; `SicTTA`, *MedIA* 2026)**:
  > - *"For instance, Tent achieves a lower WT Dice score post-adaptation on 267/740 cases, capturing the issue of unconstrained adaptation."* (`IGTTA`, *IEEE TMI* 2025 — *notice: zero parentheses, 21 words, sharp factual punch*)
  > - *"For instance, on the first sequence $D_0 \to D_1 \to D_2$, our method outperforms the second-best MCC by 14.3 pp (percentage points) on $D_1$ and 5.9 pp on $D_2$, while maintaining 0.5 pp better F1 on $D_0$."* (`MSFA`, *IEEE TMI* 2024)
  > - *"The per-class results show that in the first domain sequence, our method performs best for all classes except LYM, where it still achieves the second-best result."* (`MSFA`, *IEEE TMI* 2024 — *direct, un-apologetic reporting of a non-first column*)
  > - *"Specifically, PTBN achieved the lowest Dice score (70.72%) among all the compared methods, indicating that normalization using statistics from a single target image is insufficient."* (`SicTTA`, *MedIA* 2026)

- **Controlled hypothesis verification and honest limitation framing (`Shape-Aware CTTA`, *MedIA* 2025; `TestFit`, *MedIA* 2024; `AdaMI`, *MedIA* 2022)**:
  > - *"To test our hypothesis, we disabled the BN statistics re-estimation in Tent and observed a 3% improvement in Dice score and 0.4 mm improvement in ASSD in the abdominal segmentation task."* (`Shape-Aware CTTA`, *MedIA* 2025)
  > - *"Compared to conventional inference methods, TestFit requires additional computational resources during test-time inference due to the inclusion of SuppNet."* (`TestFit`, *MedIA* 2024)
  > - *"A limitation of our work is the need for an image-level annotation, compared to fully unsupervised domain adaptation methods."* (`AdaMI`, *MedIA* 2022)
