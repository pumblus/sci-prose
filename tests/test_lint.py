"""Standard-library unit tests for scripts/lint_manuscript.py."""

from __future__ import annotations

import io
import json
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import lint_manuscript as lm  # noqa: E402


def run_cli(argv: list[str], stdin_text: str | None = None) -> tuple[int, str]:
    buf = io.StringIO()
    old_stdin = sys.stdin
    try:
        if stdin_text is not None:
            sys.stdin = io.StringIO(stdin_text)
        with redirect_stdout(buf):
            code = lm.main(argv)
        return code, buf.getvalue()
    finally:
        sys.stdin = old_stdin


class TestSciProseLinter(unittest.TestCase):
    def test_venue_detection_and_generic_alias(self) -> None:
        cas = r"\documentclass[a4paper,fleqn]{cas-dc}"
        prof = lm.detect_venue_profile(cas, "auto", {"venue": "generic"}, is_latex=True)
        self.assertEqual(prof["venue"], "media")
        self.assertEqual(prof["cite_mode"], "author-year")
        self.assertTrue(prof["cas_dc_tables"])

        cvpr = r"\documentclass{article}\usepackage{cvpr}"
        prof2 = lm.detect_venue_profile(cvpr, "auto", {}, is_latex=True)
        self.assertEqual(prof2["venue"], "numeric")
        self.assertFalse(prof2["cas_dc_tables"])

        icml = r"\documentclass{article}\usepackage{icml2026}"
        prof3 = lm.detect_venue_profile(icml, "auto", {}, is_latex=True)
        self.assertEqual(prof3["venue"], "author-year")

    def test_clean_numeric_manuscript_passes(self) -> None:
        tex = r"""
\documentclass{article}
\usepackage{cvpr}
\begin{document}
\begin{abstract}
Domain shift degrades segmentation under single-image streams.
We align batch statistics online without backpropagation ($p < 0.001$).
Across three benchmarks, accuracy rises by $2\times$ fewer drifts.
\end{abstract}
\section{Introduction}
Clinical streams arrive sequentially without large batches.
Wang et al.~\cite{wang2025} adapt normalization layers per volume.
In contrast, our estimator anchors source statistics during updates.
\end{document}
"""
        bib = "@inproceedings{wang2025, title={TTA}, author={Wang}, year={2025}}\n"
        with tempfile.TemporaryDirectory() as td:
            p = Path(td)
            (p / "main.tex").write_text(tex, encoding="utf-8")
            (p / "refs.bib").write_text(bib, encoding="utf-8")
            code, out = run_cli(["--tex", str(p / "main.tex"), "--bib", str(p / "refs.bib")])
            self.assertEqual(code, 0, out)
            self.assertIn("FAILs (0):", out)

    def test_ai_cliches_microsyntax_and_citations(self) -> None:
        tex = r"""
\documentclass{cas-dc}
\begin{document}
\section{Introduction}
We delve into this problem, highlighting its impact.
In \citep{missing2026}, prior work [1] conducts an analysis of noise (\citep{missing2026}).
This shows that our approach leverages, showcases, and fosters accuracy.
\end{document}
"""
        bib = "@article{other2024, title={Other}, author={Li}, year={2024}}\n"
        with tempfile.TemporaryDirectory() as td:
            p = Path(td)
            (p / "main.tex").write_text(tex, encoding="utf-8")
            (p / "refs.bib").write_text(bib, encoding="utf-8")
            code, out = run_cli(["--tex", str(p / "main.tex"), "--bib", str(p / "refs.bib")])
            self.assertEqual(code, 1)
            for tag in (
                "[Banned-AI]",
                "[Ing-Tail]",
                "[Overused-AI]",
                "[Smothered-Verb]",
                "[Vague-This]",
                "[Missing-Bib]",
                "[Numeric-Cite]",
                "[Double-Parens]",
                "[Cite-As-Noun]",
            ):
                self.assertIn(tag, out)

    def test_generic_table_reference_order_and_cas_dc_rules(self) -> None:
        tex = r"""
\documentclass{cas-dc}
\begin{document}
\section{Experiments}
We report ablations in Table~\ref{tab:ablation} before main results in Table~\ref{tab:main}.
\begin{table*}[width=180mm,cols=3,pos=t]
\caption{Main comparison.}
\label{tab:main}
\begin{tabular}{l|cc}
Method & Dice & Status \\
Ours & 81.2 & ✓ \\
\end{tabular}
\end{table*}
\begin{table*}[width=170mm,cols=2,pos=t]
\caption{Ablation study.}
\label{tab:ablation}
\begin{tabular}{lc}
Variant & Dice \\
Full & 81.2 \\
\end{tabular}
\end{table*}
\end{document}
"""
        with tempfile.TemporaryDirectory() as td:
            p = Path(td)
            (p / "main.tex").write_text(tex, encoding="utf-8")
            code, out = run_cli(["--tex", str(p / "main.tex")])
            self.assertEqual(code, 1)
            self.assertIn("[Table-Width]", out)
            self.assertIn("[Table-Unicode]", out)
            self.assertIn("[Table-Booktabs]", out)
            self.assertIn("[Table-Order]", out)

    def test_multifile_input_expansion_and_config_fallback(self) -> None:
        main_tex = r"""
\documentclass{article}
\usepackage{cvpr}
\begin{document}
\input{sec/intro}
\end{document}
"""
        intro_tex = r"""
\section{Introduction}
We evaluate abl_debug on public scans.
"""
        cfg = {"forbidden_internal_patterns": [r"\babl_[a-z0-9_]+\b"]}
        with tempfile.TemporaryDirectory() as td:
            p = Path(td)
            (p / "sec").mkdir()
            (p / "main.tex").write_text(main_tex, encoding="utf-8")
            (p / "sec" / "intro.tex").write_text(intro_tex, encoding="utf-8")
            (p / ".academic-lint.json").write_text(json.dumps(cfg), encoding="utf-8")

            expanded, has_inc = lm.expand_latex_inputs(p / "main.tex")
            self.assertTrue(has_inc)
            self.assertIn("abl_debug", expanded)

            code, out = run_cli(["--tex", str(p / "main.tex")])
            self.assertEqual(code, 1)
            self.assertIn("[Internal-Leak]", out)

            # `.sci-prose.json` takes precedence over `.academic-lint.json`
            (p / ".sci-prose.json").write_text(json.dumps({"forbidden_internal_patterns": []}), encoding="utf-8")
            code2, out2 = run_cli(["--tex", str(p / "main.tex")])
            self.assertEqual(code2, 0, out2)

    def test_plain_text_and_nature_summary_mode(self) -> None:
        good_nature = (
            "Cellular imaging reveals tissue remodeling across disease stages. "
            "However, conventional reconstruction blurs fine vessels under low dose. "
            "Here we show that physics-guided regularization recovers capillary geometry without extra exposure. "
            "This formulation improves contrast across three imaging modalities."
        )
        code, out = run_cli(["--stdin", "--venue", "nature"], stdin_text=good_nature)
        self.assertEqual(code, 0, out)
        self.assertNotIn("[Nature-Summary]", out)
        self.assertNotIn("[Cadence-Mean]", out)

        bad_nature = (
            "In this paper we delve into low-dose imaging reconstruction. "
            "Our model predicts cleaner slices across benchmarks."
        )
        code2, out2 = run_cli(["--stdin", "--venue", "nature"], stdin_text=bad_nature)
        self.assertEqual(code2, 1)
        self.assertIn("[Banned-AI]", out2)
        self.assertIn("[Nature-Summary]", out2)

    def test_acronym_discipline(self) -> None:
        tex = r"""
\documentclass{article}
\begin{document}
\begin{abstract}
We evaluate Magnetic Resonance Imaging (MRI) segmentation under CT shift.
\end{abstract}
\section{Introduction}
We train on Computed Tomography (CT) and test on MRI volumes.
A one-off Single Use Term (SUT) never recurs.
\end{document}
"""
        with tempfile.TemporaryDirectory() as td:
            p = Path(td)
            (p / "main.tex").write_text(tex, encoding="utf-8")
            code, out = run_cli(["--tex", str(p / "main.tex")])
            self.assertEqual(code, 0, out)
            self.assertIn("[Acronym-Abstract]", out)
            self.assertIn("[Acronym-Body]", out)
            self.assertIn("[Acronym-Once]", out)


if __name__ == "__main__":
    unittest.main()
