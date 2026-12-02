#!/usr/bin/env python3
"""Zero-dependency LaTeX and plain-text pre-flight linter for sci-prose.

Supports:
- Multi-file LaTeX expansion (`\\input` / `\\include`) and plain-text / Markdown (`--text` / `--stdin`).
- Automatic venue profile detection (`auto`, `media`, `author-year`, `numeric`, `nature`).
- Stylometric cadence, parenthesis density, AI clichés, smothered verbs, vague demonstratives,
  citation grammar, acronym discipline, inline math density, table/float hygiene, and optional
  `latexmk` compilation + PDF footer clearance checks.
- Project overrides via `.sci-prose.json` (with fallback to `.academic-lint.json`).
"""

from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import statistics
import subprocess
import sys
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Set, Tuple

DEFAULT_ZERO_MATH_SECTIONS = {"abstract", "conclusion"}
CONFIG_FILENAMES = (".sci-prose.json", ".academic-lint.json")

TIER1_BANNED_AI_WORDS = (
    "delve", "delves", "delving",
    "underscore", "underscores", "underscoring",
    "intricate", "tapestry", "testament", "realm",
    "meticulously", "groundbreaking", "boasts", "boasting",
)

TIER2_OVERUSED_AI_WORDS = (
    "leverage", "leverages", "leveraging",
    "showcase", "showcases", "showcasing",
    "pivotal", "foster", "fosters", "seamless", "seamlessly",
)

LOADED_ADJECTIVES = ("intrusively", "catastrophically")

BANNED_PHRASES = (
    r"\bbridges?\s+(?:the|this)\s+(?:deployment\s+)?gap\b",
    r"\bpaves?\s+the\s+way\b",
    r"\bof\s+paramount\s+importance\b",
    r"\bsheds?\s+light\s+on\b",
    r"\bit\s+is\s+worth\s+noting\s+that\b",
    r"\bit\s+should\s+be\s+emphasized\s+that\b",
)

CLUTTER_PHRASES: Tuple[Tuple[str, str], ...] = (
    (r"\bin\s+order\s+to\b", "to"),
    (r"\bdue\s+to\s+the\s+fact\s+that\b", "because"),
    (r"\bin\s+light\s+of\s+the\s+fact\s+that\b", "because / since"),
    (r"\bon\s+the\s+basis\s+of\b", "based on"),
    (r"\bin\s+the\s+event\s+that\b", "if"),
    (r"\bat\s+the\s+present\s+time\b", "now / currently"),
    (r"\bit\s+is\s+(?:important|interesting|noteworthy)\s+to\s+note\s+that\b", "delete throat-clearing"),
    (r"\bthere\s+(?:is|are)\s+(?:several|many|a\s+number\s+of|numerous)\s+studies\s+that\b", "prior/several studies"),
)

SMOTHERED_VERB_MAP: Dict[str, str] = {
    "analysis": "analyze",
    "assessment": "assess",
    "evaluation": "evaluate",
    "investigation": "investigate",
    "examination": "examine",
    "review": "review",
    "description": "describe",
    "confirmation": "confirm",
    "estimate": "estimate",
    "estimation": "estimate",
    "adjustment": "adjust",
    "reduction": "reduce",
    "comparison": "compare",
    "quantification": "quantify",
    "measurement": "measure",
}

SMOTHERED_VERB_PATTERN = re.compile(
    r"\b(?:perform(?:s|ed|ing)?|conduct(?:s|ed|ing)?|carry(?:ing)?\s+out|carried\s+out|"
    r"make(?:s|ing)?|made|provide(?:s|d|ing)?|offer(?:s|ed|ing)?|obtain(?:s|ed|ing)?|"
    r"achieve(?:s|d|ing)?)\s+(?:a|an|the)\s+"
    r"(" + "|".join(SMOTHERED_VERB_MAP) + r")"
    r"\s+(?:of|in|to|on)\b",
    re.IGNORECASE,
)

VAGUE_THIS_PATTERN = re.compile(
    r"(?:^|(?<=[.!?]\s))(?:This|These)\s+"
    r"(?:is|are|was|were|shows?|indicates?|demonstrates?|suggests?|motivates?|"
    r"leads?|results?|allows?|enables?|prevents?|causes?|makes?|highlights?|"
    r"confirms?|implies?|means?|requires?)\b"
)

ING_TAIL_FAIL_PATTERN = re.compile(
    r",\s+(?:(?:highlighting|underscoring|demonstrating|paving|fostering|showcasing)\b"
    r"|(?:thereby|thus|effectively|ultimately)\s+[a-z]+ing\b)",
    re.IGNORECASE,
)

ING_TAIL_WARN_PATTERN = re.compile(
    r",\s+(?:causing|incorporating|relying|extending|violating|incurring|"
    r"creating|forcing|generalizing)\b",
    re.IGNORECASE,
)

DISPLAY_MATH_ENV_RE = re.compile(
    r"\\begin\{(?:equation|align|gather|multline)\*?\}.*?\\end\{(?:equation|align|gather|multline)\*?\}",
    re.S,
)
DISPLAY_MATH_DELIM_RE = re.compile(r"(?<!\\)\$\$.+?(?<!\\)\$\$|\\\[.*?\\\]", re.S)
INLINE_MATH_RE = re.compile(r"(?<!\\)\$[^$]+(?<!\\)\$|\\\(.*?\\\)", re.S)
FLOAT_ENV_RE = re.compile(
    r"\\begin\{(table\*?|figure\*?|algorithm\*?|tikzpicture)\}.*?\\end\{\1\}",
    re.S,
)
PDFLATEX_BAD_UNICODE = re.compile(r"[✓✗†−★≤≥]")
NATURE_MOVE4_RE = re.compile(
    r"\b(?:Here\s+we\s+show|We\s+show|We\s+found|We\s+demonstrate|We\s+report|Our\s+results\s+show)\b",
    re.IGNORECASE,
)


def strip_comments(tex: str) -> str:
    """Strip unescaped LaTeX % comments while preserving line count."""
    return "\n".join(re.sub(r"(?<!\\)%.*$", "", line) for line in tex.splitlines())


def line_number_at(text: str, pos: int) -> int:
    return text.count("\n", 0, pos) + 1


def strip_display_math(text: str, repl: str = " ") -> str:
    return DISPLAY_MATH_DELIM_RE.sub(repl, DISPLAY_MATH_ENV_RE.sub(repl, text))


def strip_all_math(text: str, repl: str = " ") -> str:
    return INLINE_MATH_RE.sub(repl, strip_display_math(text, repl))


def expand_latex_inputs(tex_path: Path, visited: Optional[Set[Path]] = None) -> Tuple[str, bool]:
    """Recursively inline \\input{...} and \\include{...}; return (expanded_text, has_includes)."""
    if visited is None:
        visited = set()
    resolved = tex_path.resolve()
    if resolved in visited or not resolved.exists():
        return ("", False)
    visited.add(resolved)
    base_dir = resolved.parent
    raw = resolved.read_text(encoding="utf-8", errors="replace")
    has_includes = False

    def repl(match: re.Match) -> str:
        nonlocal has_includes
        candidate = base_dir / match.group(2).strip()
        if not candidate.suffix:
            candidate = candidate.with_suffix(".tex")
        if candidate.exists():
            has_includes = True
            child_text, _ = expand_latex_inputs(candidate, visited)
            return child_text
        return match.group(0)

    lines: List[str] = []
    for line in raw.splitlines():
        code_part = re.sub(r"(?<!\\)%.*$", "", line)
        if re.search(r"\\(input|include)\s*\{([^}]+)\}", code_part):
            lines.append(re.sub(r"\\(input|include)\s*\{([^}]+)\}", repl, code_part))
        else:
            lines.append(line)
    return ("\n".join(lines), has_includes)


def load_project_config(start_path: Optional[Path], explicit_cfg: Optional[Path]) -> Dict[str, Any]:
    """Load `.sci-prose.json` (or legacy `.academic-lint.json`) upward up to 4 levels."""
    if explicit_cfg and explicit_cfg.exists():
        return json.loads(explicit_cfg.read_text(encoding="utf-8"))
    if start_path is None:
        return {}
    cur = start_path.resolve()
    if cur.is_file():
        cur = cur.parent
    for _ in range(4):
        for fname in CONFIG_FILENAMES:
            cand = cur / fname
            if cand.exists():
                return json.loads(cand.read_text(encoding="utf-8"))
        if cur.parent == cur:
            break
        cur = cur.parent
    return {}


def detect_venue_profile(full_tex: str, cli_venue: str, cfg: Dict[str, Any], is_latex: bool) -> Dict[str, Any]:
    """Resolve venue profile, citation mode, cas-dc table rules, and zero-math zones."""
    cfg_venue = cfg.get("venue", "auto")
    if cfg_venue == "generic":
        cfg_venue = "auto"
    venue = cli_venue if cli_venue != "auto" else cfg_venue

    no_comm = strip_comments(full_tex[:6000]) if is_latex else ""
    is_cas_dc = is_latex and bool(re.search(r"\\documentclass(?:\[[^\]]*\])?\{cas-dc\}", no_comm))
    is_author_year = is_cas_dc or (
        is_latex
        and bool(
            re.search(r"\\usepackage\[[^\]]*authoryear[^\]]*\]\{natbib\}", no_comm)
            or re.search(r"\\usepackage(?:\[[^\]]*\])?\{icml\d*\}", no_comm)
            or re.search(r"\\usepackage(?:\[[^\]]*\])?\{iclr\d*_conference\}", no_comm)
        )
    )
    is_cvpr_or_ieee = is_latex and bool(
        re.search(r"\\usepackage(?:\[[^\]]*\])?\{(?:cvpr|iccv|eccv)\}", no_comm)
        or re.search(r"\\documentclass(?:\[[^\]]*\])?\{(?:IEEEtran|llncs)\}", no_comm)
        or re.search(r"\\usepackage\[[^\]]*numbers[^\]]*\]\{natbib\}", no_comm)
    )

    if venue == "media" or (venue == "auto" and is_cas_dc):
        cite_mode, cas_dc_tables, effective_venue = "author-year", True, "media"
        profile_name = "Elsevier MedIA (cas-dc, Harvard author-year)"
    elif venue == "nature":
        cite_mode, cas_dc_tables, effective_venue = "numeric", False, "nature"
        profile_name = "Nature Portfolio (Summary Paragraph)"
    elif venue == "author-year" or (venue == "auto" and is_author_year and not is_cvpr_or_ieee):
        cite_mode, cas_dc_tables, effective_venue = "author-year", False, "author-year"
        profile_name = "Author-Year Conference/Journal (Harvard natbib)"
    else:
        cite_mode, cas_dc_tables, effective_venue = "numeric", False, "numeric"
        profile_name = "Plain Text / Markdown" if not is_latex else "Numeric Citation Venue (CVPR / IEEE / LNCS)"

    zero_math = (
        {s.lower() for s in cfg["zero_math_sections"]}
        if "zero_math_sections" in cfg
        else set(DEFAULT_ZERO_MATH_SECTIONS)
    )

    return {
        "profile_name": profile_name,
        "venue": effective_venue,
        "cite_mode": cite_mode,
        "cas_dc_tables": cas_dc_tables and is_latex,
        "zero_math_sections": zero_math,
        "strict_zero_math": bool(cfg.get("strict_zero_math", effective_venue == "nature")),
        "forbidden_internal_patterns": cfg.get("forbidden_internal_patterns", []),
        "non_code_texttt_tokens": cfg.get("non_code_texttt_tokens", []),
        "acronyms": dict(cfg.get("acronyms", {})),
    }


def extract_section_scope(full_tex: str, section_query: Optional[str]) -> Tuple[str, str, int, int]:
    """Return (scope_name, snippet, start_line, end_line) from full_tex."""
    if not section_query:
        start_m = (
            re.search(r"\\begin\{abstract\}", full_tex)
            or re.search(r"\\maketitle", full_tex)
            or re.search(r"\\begin\{document\}", full_tex)
        )
        end_m = re.search(r"\\end\{document\}", full_tex)
        start = start_m.start() if start_m else 0
        end = end_m.start() if end_m else len(full_tex)
        return ("Full document", full_tex[start:end], line_number_at(full_tex, start), line_number_at(full_tex, end))

    q = section_query.strip().lower()
    if q == "abstract":
        m = re.search(r"\\begin\{abstract\}(.*?)\\end\{abstract\}", full_tex, re.S)
        if not m:
            raise ValueError("Could not find \\begin{abstract}...\\end{abstract}")
        return ("Abstract", m.group(0), line_number_at(full_tex, m.start()), line_number_at(full_tex, m.end()))

    sec_matches = list(re.finditer(r"\\section\*?\{([^}]+)\}", full_tex))
    for idx, m in enumerate(sec_matches):
        title = m.group(1).strip()
        if q in title.lower():
            start = m.start()
            if idx + 1 < len(sec_matches):
                end = sec_matches[idx + 1].start()
            else:
                bm = re.search(r"\\(?:printcredits|bibliographystyle|bibliography|end\{document\})", full_tex[start:])
                end = start + bm.start() if bm else len(full_tex)
            return (title, full_tex[start:end], line_number_at(full_tex, start), line_number_at(full_tex, end))

    raise ValueError(f"Section matching '{section_query}' not found in LaTeX file.")


def clean_markdown(text: str) -> str:
    """Strip common Markdown formatting syntax so prose metrics remain accurate."""
    text = re.sub(r"```.*?```", "\n", text, flags=re.S)
    text = re.sub(r"!\[[^\]]*\]\([^)]+\)", "", text)
    text = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", text)
    text = re.sub(r"(?m)^\s*>\s?", "", text)
    text = re.sub(r"(?m)^\s*[-*+]\s+", "", text)
    text = re.sub(r"`([^`]+)`", r"\1", text)
    text = re.sub(r"\*\*([^*]+)\*\*|__([^_]+)__", lambda m: m.group(1) or m.group(2), text)
    text = re.sub(r"(?<!\*)\*([^*]+)\*(?!\*)", r"\1", text)
    return text


def split_paragraphs(prose_text: str, is_latex: bool) -> List[Tuple[str, str]]:
    """Split prose into labeled paragraphs (section label, paragraph text)."""
    text = prose_text
    if is_latex:
        text = re.sub(r"\\(?:begin|end)\{(?:abstract|itemize|enumerate|keywords)\}", "", text)
        text = re.sub(r"\\(?:maketitle|printcredits|bibliographystyle\{[^}]+\}|bibliography\{[^}]+\}|clearpage)", "", text)
    else:
        text = clean_markdown(text)

    current_label = "Body"
    paragraphs: List[Tuple[str, str]] = []
    for blk in re.split(r"\n\s*\n", text):
        blk = blk.strip()
        if not blk:
            continue
        if is_latex:
            sec_m = re.match(r"\\(?:sub)*section\*?\{([^}]+)\}(?:\\label\{[^}]+\})?(.*)", blk, re.S)
            if sec_m:
                current_label = sec_m.group(1).strip()
                rest = sec_m.group(2).strip()
                if rest:
                    paragraphs.append((current_label, rest))
                continue
            if blk.startswith("\\item"):
                for j, it in enumerate((x.strip() for x in re.split(r"(?=\\item\b)", blk) if x.strip()), 1):
                    paragraphs.append((f"{current_label} [item {j}]", re.sub(r"^\\item\s*", "", it)))
                continue
            if re.match(
                r"^\\(?:label|caption|centering|includegraphics|vspace|hspace|cortext|author|affiliation|ead|credit|shorttitle|shortauthors|title|def)\b",
                blk,
            ):
                continue
        else:
            md_h = re.match(r"^#{1,6}\s+(.+?)(?:\n(.*))?$", blk, re.S)
            if md_h:
                current_label = md_h.group(1).strip()
                rest = (md_h.group(2) or "").strip()
                if rest:
                    paragraphs.append((current_label, rest))
                continue
        paragraphs.append((current_label, blk))
    return paragraphs


def strip_formatting_macros(text: str) -> str:
    """Iteratively unwrap nested LaTeX formatting macros."""
    pat = re.compile(r"\\(?:textbf|emph|textit|texttt|text|mathrm|underline)\{([^{}]*)\}")
    prev = None
    while prev != text:
        prev = text
        text = pat.sub(r"\1", text)
    return text


def tokenize_sentences(para: str) -> List[Tuple[str, int]]:
    """Return list of (cleaned_sentence, word_count) excluding citation keys."""
    clean = re.sub(r"\\citet\{[^}]+\}", "Authors", para)
    clean = re.sub(r"\\cite\w*(?:\[[^\]]*\])*\{[^}]+\}", "", clean)
    clean = re.sub(r"\\(?:C|c)?ref\{[^}]+\}", "1", clean)
    clean = re.sub(r"\\eqref\{[^}]+\}", "(1)", clean)
    clean = strip_all_math(clean, " MATH ")
    clean = re.sub(r"\\paragraph\{([^}]*)\}", r"\1.", clean)
    clean = strip_formatting_macros(clean)
    clean = re.sub(r"\\texttimes\\?", "x", clean)
    clean = clean.replace("~", " ")
    clean = re.sub(r"\b(Fig|Figs|Sec|Eq|Eqs|Tab|Alg|al|vs|e\.g|i\.e)\.\s*", r"\1 ", clean)
    clean = re.sub(r"\s+", " ", clean).strip()
    if not clean:
        return []
    result: List[Tuple[str, int]] = []
    for sent in (s.strip() for s in re.split(r"(?<=[.!?])\s+", clean) if s.strip()):
        words = re.findall(r"[A-Za-z0-9%'.-]+", sent)
        if words:
            result.append((sent, len(words)))
    return result


def count_non_cite_parens(para: str) -> int:
    """Count parenthetical groups `(...)` in prose excluding citations, math, and short indices."""
    no_cite = re.sub(r"\\(?:cite\w*(?:\[[^\]]*\])*|eqref)\{[^}]+\}", "", para)
    no_math = strip_all_math(no_cite, " ")
    no_sub = re.sub(r"\((?:[a-z]|[ivx]{1,4}|\d+)\)", "", no_math, flags=re.IGNORECASE)
    return len(re.findall(r"\([^()]+\)", no_sub))


def is_numeric_or_stat_math(expr: str) -> bool:
    """Return True if an inline math expression is purely numeric, statistical, or unit formatting."""
    inner = expr.strip()
    if inner.startswith("$$") or inner.startswith(r"\["):
        return False
    if inner.startswith("$") and inner.endswith("$"):
        inner = inner[1:-1].strip()
    elif inner.startswith(r"\(") and inner.endswith(r"\)"):
        inner = inner[2:-2].strip()
    inner = re.sub(r"\\(?:text|mathrm|textbf|mathit)\{([^{}]*)\}", r" \1 ", inner)
    inner = re.sub(r"\\(?:times|pm|mp|sim|approx|le|leq|ge|geq|neq|cdot|%|,|;|!|\s)+", " ", inner)
    inner = re.sub(r"\b(?:p|N|n|k|r|t|F|CI|SD|SE|pp|mm|cm|ms|Hz|kHz|MHz|GHz|dB|GB|MB)\b", " ", inner)
    inner = re.sub(r"[0-9.,+\-/*=<>~^_()\[\]\s%|:]", "", inner)
    return len(inner) == 0


def check_zero_math_block(
    label: str,
    prose_only: str,
    base_line: int,
    strict_inline: bool,
    fails: List[str],
    warns: List[str],
) -> None:
    """Enforce zero display equations in restricted sections; flag non-numeric inline algebra."""
    for m in DISPLAY_MATH_DELIM_RE.finditer(prose_only):
        ln = base_line + line_number_at(prose_only, m.start()) - 1
        fails.append(f"[Zero-Math] Display math `{m.group(0).replace(chr(10), ' ')[:60]}` in {label} (~L{ln}).")
    for m in re.finditer(r"\\begin\{(?:equation|align|gather|multline)\*?\}", prose_only):
        ln = base_line + line_number_at(prose_only, m.start()) - 1
        fails.append(f"[Zero-Math] Display math environment `{m.group(0)}` in {label} (~L{ln}).")

    no_disp = strip_display_math(prose_only, " ")
    for m in INLINE_MATH_RE.finditer(no_disp):
        span = m.group(0)
        if is_numeric_or_stat_math(span):
            continue
        ln = base_line + line_number_at(no_disp, m.start()) - 1
        msg = f"[Zero-Math] Algebraic inline math `{span.replace(chr(10), ' ')[:60]}` in {label} (~L{ln}); prefer plain prose."
        (fails if strict_inline else warns).append(msg)


def check_acronym_discipline(full_no_comments: str, warns: List[str]) -> None:
    """Check dual abstract/body acronym definition and flag single-use defined acronyms."""
    prose_all = FLOAT_ENV_RE.sub("\n", full_no_comments)
    seen_once: Set[str] = set()
    for m in re.finditer(r"\(\s*([A-Z][A-Za-z0-9-]{1,7})\s*\)", prose_all):
        acr = m.group(1)
        if acr in seen_once or not re.search(r"[A-Z].*[A-Z]", acr):
            continue
        if len(re.findall(rf"\b{re.escape(acr)}\b", prose_all)) <= 1:
            seen_once.add(acr)
            warns.append(f"[Acronym-Once] `{acr}` is defined in parentheses but never used again; drop one-off acronym.")

    abs_m = re.search(r"\\begin\{abstract\}(.*?)\\end\{abstract\}", full_no_comments, re.S)
    if not abs_m:
        return
    abs_text = abs_m.group(1)
    body_text = FLOAT_ENV_RE.sub("\n", full_no_comments[abs_m.end():])
    abs_defs = set(re.findall(r"\(\s*([A-Z][A-Z0-9-]{1,7})\s*\)", abs_text))
    body_defs = set(re.findall(r"\(\s*([A-Z][A-Z0-9-]{1,7})\s*\)", body_text))

    for acr in sorted(body_defs - abs_defs):
        if re.search(rf"\b{re.escape(acr)}\b", abs_text):
            warns.append(f"[Acronym-Abstract] `{acr}` appears in Abstract without definition (defined only in main text).")
    for acr in sorted(abs_defs - body_defs):
        if re.search(rf"\b{re.escape(acr)}\b", body_text):
            warns.append(f"[Acronym-Body] `{acr}` is defined in Abstract and used in main text without main-text definition.")


def check_prose(
    scope_name: str,
    raw_snippet: str,
    full_text: str,
    full_no_comments: str,
    start_line: int,
    bib_keys: Optional[Set[str]],
    profile: Dict[str, Any],
    is_latex: bool,
    fails: List[str],
    warns: List[str],
) -> List[str]:
    """Run all prose, micro-syntax, citation, and cadence checks; return cadence summary lines."""
    no_comments = strip_comments(raw_snippet) if is_latex else raw_snippet
    prose_only = FLOAT_ENV_RE.sub("\n", no_comments) if is_latex else clean_markdown(no_comments)
    scope_low = scope_name.lower()
    venue = profile["venue"]

    # 1. Zero-Math zones (LaTeX only)
    if is_latex:
        zero_math_secs: Set[str] = profile["zero_math_sections"]
        strict_zm: bool = profile["strict_zero_math"]
        if scope_low == "full document":
            for zm_sec in zero_math_secs:
                try:
                    z_name, z_snip, z_start, _ = extract_section_scope(full_text, zm_sec)
                    check_zero_math_block(
                        z_name, FLOAT_ENV_RE.sub("\n", strip_comments(z_snip)), z_start, strict_zm, fails, warns
                    )
                except ValueError:
                    pass
        elif any(z in scope_low for z in zero_math_secs):
            check_zero_math_block(scope_name, prose_only, start_line, strict_zm, fails, warns)

    # 1b. Nature Summary Paragraph check
    nature_summary_active = False
    if venue == "nature" and (not is_latex or scope_low == "full document" or "abstract" in scope_low):
        abs_clean: Optional[str] = None
        if not is_latex:
            abs_clean = prose_only
            nature_summary_active = True
        else:
            try:
                _, abs_snip, _, _ = extract_section_scope(full_text, "abstract")
                abs_clean = strip_comments(abs_snip)
                nature_summary_active = "abstract" in scope_low
            except ValueError:
                pass
        if abs_clean is not None:
            abs_wc = sum(w for _, w in tokenize_sentences(abs_clean))
            if abs_wc > 300:
                warns.append(f"[Nature-Summary] Summary paragraph is {abs_wc} words (>300w ceiling; target ~200w).")
            if not NATURE_MOVE4_RE.search(abs_clean):
                warns.append(
                    "[Nature-Summary] Missing explicit Move-4 result marker ('Here we show...', 'We found...', 'We demonstrate...')."
                )

    # 2. AI clichés, clutter, smothered verbs, vague 'This', loaded modifiers, internal leaks
    for word in TIER1_BANNED_AI_WORDS:
        for m in re.finditer(rf"\b{re.escape(word)}\b", prose_only, re.IGNORECASE):
            fails.append(f"[Banned-AI] Zero-occurrence AI cliché `{m.group(0)}` found in prose.")

    tier2_hits = [
        m.group(0)
        for word in TIER2_OVERUSED_AI_WORDS
        for m in re.finditer(rf"\b{re.escape(word)}\b", prose_only, re.IGNORECASE)
    ]
    if len(tier2_hits) >= 3:
        fails.append(
            f"[Overused-AI] Tier-2 AI words used {len(tier2_hits)} times ({', '.join(tier2_hits[:5])}); "
            "replace with concrete domain verbs."
        )
    elif tier2_hits:
        warns.append(
            f"[Overused-AI] Tier-2 AI word(s) `{', '.join(tier2_hits)}` detected ({len(tier2_hits)}x); "
            "prefer domain verbs (`use`, `exploit`, `demonstrate`, `align`)."
        )

    for pat in BANNED_PHRASES:
        for m in re.finditer(pat, prose_only, re.IGNORECASE):
            fails.append(f"[Banned-Phrase] Boilerplate AI phrase `{m.group(0)}` found in prose.")
    for pat, repl in CLUTTER_PHRASES:
        for m in re.finditer(pat, prose_only, re.IGNORECASE):
            warns.append(f"[Clutter-Phrase] Dead-weight phrase `{m.group(0)}` -> prefer `{repl}`.")
    for m in SMOTHERED_VERB_PATTERN.finditer(prose_only):
        target_v = SMOTHERED_VERB_MAP.get(m.group(1).lower(), "an active verb")
        warns.append(f"[Smothered-Verb] Nominalization `{m.group(0)}` -> resurrect verb `{target_v}`.")
    for m in VAGUE_THIS_PATTERN.finditer(prose_only):
        warns.append(f"[Vague-This] Bare demonstrative opener `{m.group(0)}` -> name the referent (`This <noun> ...`).")
    for word in LOADED_ADJECTIVES:
        for m in re.finditer(rf"\b{re.escape(word)}\b", prose_only, re.IGNORECASE):
            fails.append(f"[Tone] Loaded modifier `{m.group(0)}` found; use neutral technical wording.")
    for pat in profile["forbidden_internal_patterns"]:
        for m in re.finditer(pat, no_comments):
            fails.append(f"[Internal-Leak] Project-forbidden internal identifier `{m.group(0)}` leaked.")

    # 3. Em-dashes & trailing -ing participles
    paras = split_paragraphs(prose_only, is_latex=is_latex)
    para_em_counts = [len(re.findall(r"—|---", p)) for _, p in paras]
    total_em, max_para_em = sum(para_em_counts), max(para_em_counts, default=0)
    if max_para_em >= 3 or total_em >= 5:
        fails.append(
            f"[Em-Dash] Em-dash cluster detected ({total_em} total, max {max_para_em} in one paragraph); "
            "recast with commas, colons, or parentheses."
        )
    elif total_em >= 1:
        warns.append(
            f"[Em-Dash] {total_em} em-dash(es) detected; prefer commas, colons, or parentheses."
        )

    for m in ING_TAIL_FAIL_PATTERN.finditer(prose_only):
        ctx = prose_only[max(0, m.start() - 25):min(len(prose_only), m.end() + 25)].replace("\n", " ")
        fails.append(f"[Ing-Tail] High-confidence AIGC participle tail `{m.group(0).strip()}` near: ...{ctx}...")
    for m in ING_TAIL_WARN_PATTERN.finditer(prose_only):
        ctx = prose_only[max(0, m.start() - 25):min(len(prose_only), m.end() + 25)].replace("\n", " ")
        warns.append(f"[Ing-Tail] Review causal participle `{m.group(0).strip()}` near: ...{ctx}...")

    # 4. LaTeX-specific citation, hyperref, \texttt, and Method inline-math checks
    if is_latex:
        for m in re.finditer(r"\\hyperref\[[^\]]+\]\{(?:Fig|Table|Sec|Eq)\.~?\d+", no_comments):
            fails.append(f"[Hardcoded-Ref] Use `\\ref{{...}}` instead of hardcoded `{m.group(0)}`.")

        if bib_keys is not None:
            for m in re.finditer(r"\\cite\w*(?:\[[^\]]*\])*\{([^}]+)\}", no_comments):
                for key in (k.strip() for k in m.group(1).split(",")):
                    if key and key not in bib_keys:
                        fails.append(f"[Missing-Bib] Citation key `{key}` not found in .bib file.")

        if profile["cite_mode"] == "author-year":
            prose_no_opt = re.sub(r"\\[A-Za-z@]+\*?\s*\[[^\]]*\]", "", prose_only)
            for m in re.finditer(r"(?<!\\)\[\d+(?:\s*[-–,]\s*\d+)*\]", prose_no_opt):
                pre = prose_no_opt[max(0, m.start() - 20):m.start()]
                if re.search(r"(?:CI|interval|range|\bin|\bfrom|\bto|:\s*)\s*$", pre, re.IGNORECASE):
                    continue
                if "," in m.group(0) and re.search(r"\[\s*0\s*,\s*1\s*\]", m.group(0)):
                    continue
                fails.append(f"[Numeric-Cite] Non-Harvard numeric citation `{m.group(0)}` in author-year mode.")

            for m in re.finditer(r"\([^()]*\\citep(?:\[[^\]]*\])*\{[^}]+\}[^()]*\)", prose_only):
                fails.append(f"[Double-Parens] Nested citation parentheses `{m.group(0)[:70]}`.")

        for m in re.finditer(r"\b(?:In|in|by|from)\s+\\cite(?:p)?\{[^}]+\}", prose_only):
            fails.append(
                f"[Cite-As-Noun] Citation used as grammatical noun: `{m.group(0)}` "
                "(write `Author et al.~\\cite{...}` or `\\citet{...}`)."
            )

        if profile["non_code_texttt_tokens"]:
            pat_tt = re.compile(
                r"\\texttt\{(?:" + "|".join(re.escape(t) for t in profile["non_code_texttt_tokens"]) + r")\}"
            )
            for m in pat_tt.finditer(prose_only):
                warns.append(f"[Texttt-Style] Avoid `\\texttt` for non-code token `{m.group(0)}`.")

        if "method" in scope_low or scope_low == "full document":
            try:
                m_snip = (
                    prose_only
                    if "method" in scope_low
                    else FLOAT_ENV_RE.sub("\n", strip_comments(extract_section_scope(full_text, "Method")[1]))
                )
                m_no_disp = strip_display_math(m_snip, " ")
                inline_spans = INLINE_MATH_RE.findall(m_no_disp)
                prose_toks = len(m_no_disp.split())
                if prose_toks >= 100:
                    density = 100.0 * len(inline_spans) / prose_toks
                    if density > 12.0:
                        warns.append(
                            f"[Inline-Math-Density] Methodology has {len(inline_spans)} inline math spans "
                            f"across {prose_toks} tokens ({density:.1f}/100w > 12.0 ceiling); "
                            "keep numerical guards in code and pair equations with zero-symbol intuition."
                        )
            except ValueError:
                pass

    # 5. Acronyms (configured + dual abstract/body & single-use checks)
    for abbr, def_pat in profile["acronyms"].items():
        if re.search(rf"\b{re.escape(abbr)}\b", no_comments):
            if not re.search(def_pat, full_no_comments, re.IGNORECASE):
                warns.append(f"[Acronym] `{abbr}` used without expansion matching `{def_pat}`.")
    if is_latex and scope_low == "full document":
        check_acronym_discipline(full_no_comments, warns)

    # 6. Paragraph cadence, parenthesis density & citation dumping
    cadence_lines: List[str] = []
    for idx, (label, para) in enumerate(paras, 1):
        sents = tokenize_sentences(para)
        if not sents:
            continue
        lens = [w for _, w in sents]
        mean_w = statistics.mean(lens)
        short_n = sum(1 for w in lens if w <= 15)
        short_pct = 100.0 * short_n / len(lens)
        max_w = max(lens)
        consec_28 = any(lens[j] > 28 and lens[j + 1] > 28 for j in range(len(lens) - 1))
        we_openers = sum(1 for s, _ in sents if re.match(r"^We\b", s))
        citep_pre = len(re.findall(r"\\citep\[[^\]]+\]\[[^\]]*\]\{", para)) if is_latex else 0
        non_cite_parens = count_non_cite_parens(para)
        paren_rate = non_cite_parens / len(lens)

        tag = f"P{idx} ({label})"
        cadence_lines.append(
            f"  {tag}: {len(lens)} sents, {sum(lens)}w, mean={mean_w:.2f}w, "
            f"short<=15w={short_n}/{len(lens)} ({short_pct:.1f}%), max={max_w}w, "
            f"parens/sent={paren_rate:.2f}, We={we_openers}"
        )

        # Nature summary paragraphs intentionally use uniform compressed declarative sentences.
        skip_cadence_var = nature_summary_active or (venue == "nature" and "abstract" in label.lower())
        if not skip_cadence_var:
            if max_w > 36:
                warns.append(f"[Cadence-Max] {tag} has a {max_w}w sentence (>36w ceiling).")
            if consec_28:
                warns.append(f"[Cadence-Consec] {tag} has consecutive >28w sentences.")
            if we_openers > 1:
                warns.append(f"[We-Opener] {tag} has {we_openers} sentences opening with 'We' (>1).")
            if len(lens) >= 3:
                if not (18.0 <= mean_w <= 23.5):
                    warns.append(f"[Cadence-Mean] {tag} mean sentence length {mean_w:.2f}w outside 18-23.5w target.")
                if short_pct < 25.0:
                    warns.append(f"[Cadence-Short] {tag} short sentences (<=15w) {short_pct:.1f}% < 25% target.")
        if len(lens) >= 3 and paren_rate > 0.65:
            warns.append(
                f"[Paren-Density] {tag} has {non_cite_parens} non-citation parentheses across "
                f"{len(lens)} sentences ({paren_rate:.2f}/sent > 0.65 ceiling); let tables carry secondary numbers."
            )
        if citep_pre >= 4:
            warns.append(
                f"[Cite-Dump] {tag} uses `\\citep[Name,][]{...}` {citep_pre} times; "
                "consider grouping secondary citations by mechanism."
            )

    return cadence_lines


def extract_balanced_braces(text: str, open_idx: int) -> Tuple[str, int]:
    """Extract content inside balanced {...} starting at open_idx; return (inner, next_idx)."""
    if open_idx >= len(text) or text[open_idx] != "{":
        return ("", open_idx)
    depth = 0
    for i in range(open_idx, len(text)):
        ch = text[i]
        if ch == "{" and (i == 0 or text[i - 1] != "\\"):
            depth += 1
        elif ch == "}" and (i == 0 or text[i - 1] != "\\"):
            depth -= 1
            if depth == 0:
                return (text[open_idx + 1:i], i + 1)
    return (text[open_idx + 1:], len(text))


def iter_tabular_colspecs(body: str) -> List[str]:
    """Extract balanced column specs for every \\begin{tabular} or \\begin{tabular*}."""
    specs: List[str] = []
    for m in re.finditer(r"\\begin\{(tabular\*?)\}", body):
        pos = m.end()
        while pos < len(body) and body[pos].isspace():
            pos += 1
        if m.group(1) == "tabular*":
            _, pos = extract_balanced_braces(body, pos)
            while pos < len(body) and body[pos].isspace():
                pos += 1
        if pos < len(body) and body[pos] == "[":
            end_br = body.find("]", pos)
            if end_br != -1:
                pos = end_br + 1
                while pos < len(body) and body[pos].isspace():
                    pos += 1
        spec, _ = extract_balanced_braces(body, pos)
        if spec:
            specs.append(spec)
    return specs


def count_float_words(text: str) -> int:
    """Count prose words inside a caption or table-footnote block."""
    cleaned = re.sub(r"\\eqref\{[^}]+\}", "1", text)
    cleaned = re.sub(r"\\(?:scriptsize|footnotesize|small|normalsize|centering|noindent|vspace\{[^}]*\})", " ", cleaned)
    cleaned = re.sub(r"\\\\", " ", cleaned)
    return sum(wc for _, wc in tokenize_sentences(cleaned))


def check_tables(
    raw_snippet: str,
    full_no_comments: str,
    profile: Dict[str, Any],
    fails: List[str],
    warns: List[str],
) -> None:
    """Check float caption/footnote length, booktabs rules, cas-dc options, and table ref order."""
    no_comments = strip_comments(raw_snippet)
    cas_dc_tables = profile["cas_dc_tables"]

    for fm in re.finditer(r"\\begin\{(figure\*?|table\*?)\}(.*?)\\end\{\1\}", no_comments, re.S):
        f_env, f_body = fm.group(1), fm.group(2)
        cap_m = re.search(r"\\caption(?:\[[^\]]*\])?\s*\{", f_body)
        if cap_m:
            cap_text, _ = extract_balanced_braces(f_body, cap_m.end() - 1)
            cap_wc = count_float_words(cap_text)
            if cap_wc > 65:
                lbl_m = re.search(r"\\label\{([^}]+)\}", f_body)
                lbl = lbl_m.group(1) if lbl_m else f_env
                warns.append(f"[Caption-Length] `{lbl}` caption has {cap_wc} words (>65w target; keep to 2-3 lines).")

    for m in re.finditer(r"\\begin\{(table\*?)\}(.*?)\\end\{\1\}", no_comments, re.S):
        env, body = m.group(1), m.group(2)
        fn_m = re.search(r"\\begin\{flushleft\}(.*?)\\end\{flushleft\}", body, re.S)
        if fn_m:
            fn_wc = count_float_words(fn_m.group(1))
            if fn_wc > 85:
                lbl_m = re.search(r"\\label\{([^}]+)\}", body)
                lbl = lbl_m.group(1) if lbl_m else env
                warns.append(f"[Footnote-Length] `{lbl}` footnote block has {fn_wc} words (>85w target).")

        if cas_dc_tables and env == "table*":
            opt_m = re.match(r"\s*\[([^\]]*)\]", body)
            if not opt_m:
                fails.append("[Table-CAS] `table*` missing `[width=...,cols=...,pos=...]` option.")
            else:
                opts = opt_m.group(1)
                if not all(k in opts for k in ("width=", "cols=", "pos=")):
                    fails.append(f"[Table-CAS] `table*` option `[{opts}]` must include width=, cols=, pos=.")
                w_m = re.search(r"width\s*=\s*([0-9.]+)\s*mm", opts)
                if w_m and float(w_m.group(1)) > 173.0:
                    fails.append(f"[Table-Width] `table*` width {w_m.group(1)}mm exceeds 173.0mm cap.")
                if r"width=\textwidth" in opts:
                    warns.append("[Table-Width] Prefer explicit `width=173mm` over `width=\\textwidth` in cas-dc.")

        for bad in (r"\resizebox", r"\scalebox", r"\thead"):
            if bad in body:
                if cas_dc_tables:
                    fails.append(f"[Table-CAS] Forbidden macro `{bad}` inside `{env}`.")
                else:
                    warns.append(f"[Table-Scale] Avoid `{bad}` inside `{env}`; prefer `\\setlength{{\\tabcolsep}}` or font sizing.")

        for um in PDFLATEX_BAD_UNICODE.finditer(body):
            fails.append(f"[Table-Unicode] Forbidden raw Unicode symbol `{um.group(0)}` in `{env}`; use pdfLaTeX macros.")

        for spec in iter_tabular_colspecs(body):
            spec_no_at = re.sub(r"@\{[^{}]*(?:\{[^{}]*\}[^{}]*)*\}", "", spec)
            if "|" in spec_no_at:
                warns.append(f"[Table-Booktabs] Vertical rule `|` detected in tabular spec `{spec}`; prefer booktabs.")
            if re.search(r"(?<![A-Za-z\\])[pm]\{", spec_no_at) and r"\raggedright" not in spec_no_at:
                warns.append("[Table-Align] `p{...}`/`m{...}` column without `>{\\raggedright\\arraybackslash}` risks Underfull hbox.")

        for bm in re.finditer(r"\\textbf\{\s*(?:Yes|No)\s*\}", body):
            warns.append(f"[Table-Bold] Boolean cell `{bm.group(0)}` bolded; bold only best numeric values and method labels.")

    # Generic table reference order check: map every table \label{...} in definition order.
    defined_tables: Dict[str, int] = {}
    for tm in re.finditer(r"\\begin\{table\*?\}(.*?)\\end\{table\*?\}", full_no_comments, re.S):
        for lm in re.finditer(r"\\label\{([^}]+)\}", tm.group(1)):
            key = lm.group(1).strip()
            if key not in defined_tables:
                defined_tables[key] = len(defined_tables) + 1

    if defined_tables:
        prose_only = FLOAT_ENV_RE.sub("\n", full_no_comments)
        first_refs: List[Tuple[int, str]] = []
        seen_tabs: Set[str] = set()
        for rm in re.finditer(r"\\(?:C|c)?ref\{([^}]+)\}", prose_only):
            for key in (k.strip() for k in rm.group(1).split(",")):
                if key in defined_tables and key not in seen_tabs:
                    seen_tabs.add(key)
                    first_refs.append((defined_tables[key], key))
        nums = [n for n, _ in first_refs]
        if nums != sorted(nums):
            order_str = " -> ".join(f"{k}(#{n})" for n, k in first_refs)
            warns.append(f"[Table-Order] First Table references appear out of definition order: {order_str}.")


def build_tex_env() -> Dict[str, str]:
    """Augment PATH with standard TinyTeX / TeX Live / MacTeX / MiKTeX locations across platforms."""
    env = os.environ.copy()
    home = Path.home()
    candidates = [
        home / "Library/TinyTeX/bin/universal-darwin",
        Path("/Library/TeX/texbin"),
        Path("/opt/homebrew/bin"),
        home / ".TinyTeX/bin/x86_64-linux",
        home / ".TinyTeX/bin/aarch64-linux",
        home / "AppData/Roaming/TinyTeX/bin/windows",
    ]
    tl_root = Path("/usr/local/texlive")
    if tl_root.exists():
        candidates.extend(sorted(tl_root.glob("*/bin/*"), reverse=True))
    existing = [str(p) for p in candidates if p.exists()]
    if existing:
        env["PATH"] = os.pathsep.join(existing + [env.get("PATH", "")])
    env["max_print_line"] = "10000"
    return env


def run_compile_check(
    tex_path: Path,
    start_line: int,
    end_line: int,
    filter_by_line: bool,
    fails: List[str],
    warns: List[str],
    info_lines: List[str],
) -> None:
    """Compile with latexmk and audit undefined cites/refs, Overfull hbox, and PDF footer clearance."""
    env = build_tex_env()
    latexmk = shutil.which("latexmk", path=env["PATH"])
    if not latexmk:
        fails.append("[Compile] `latexmk` not found in PATH or standard TeX Live / TinyTeX / MacTeX locations.")
        return

    if not filter_by_line:
        info_lines.append("Compile log scope: full manuscript (multi-file \\input detected)")

    proc = subprocess.run(
        [latexmk, "-pdf", "-g", tex_path.name],
        cwd=str(tex_path.parent),
        env=env,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        errors="replace",
    )
    log_text = proc.stdout or ""
    if proc.returncode != 0:
        tail = "\n".join(log_text.splitlines()[-20:])
        fails.append(f"[Compile] `latexmk` exited with code {proc.returncode}:\n{tail}")
        return

    passes = log_text.split("This is pdfTeX")
    last_pass = passes[-1] if passes else log_text

    def in_scope(ln1: int, ln2: Optional[int] = None) -> bool:
        if not filter_by_line:
            return True
        hi = ln2 if ln2 is not None else ln1
        return not (hi < start_line or ln1 > end_line)

    for m in re.finditer(r"Package natbib Warning: Citation `([^']+)' .*?input line (\d+)", last_pass):
        ln = int(m.group(2))
        if in_scope(ln):
            fails.append(f"[Compile-Cite] Undefined citation `{m.group(1)}` at line {ln}.")

    for m in re.finditer(r"LaTeX Warning: Citation `([^']+)' on page \d+ undefined on input line (\d+)", last_pass):
        ln = int(m.group(2))
        if in_scope(ln):
            fails.append(f"[Compile-Cite] Undefined citation `{m.group(1)}` at line {ln}.")

    for m in re.finditer(r"Overfull \\hbox \(([^)]+)\).*?lines? (\d+)(?:--(\d+))?", last_pass):
        ln1, ln2 = int(m.group(2)), int(m.group(3) or m.group(2))
        if in_scope(ln1, ln2):
            pt_m = re.search(r"([0-9.]+)pt", m.group(1))
            pt_val = float(pt_m.group(1)) if pt_m else 99.0
            if pt_val > 3.0:
                fails.append(f"[Compile-Overfull] Overfull \\hbox ({m.group(1)}) at lines {ln1}-{ln2} (>3.0pt ceiling).")
            else:
                warns.append(f"[Compile-Overfull] Minor Overfull \\hbox ({m.group(1)}) at lines {ln1}-{ln2} (<=3.0pt).")

    for m in re.finditer(r"Underfull \\hbox \(([^)]+)\).*?lines? (\d+)(?:--(\d+))?", last_pass):
        ln1, ln2 = int(m.group(2)), int(m.group(3) or m.group(2))
        if in_scope(ln1, ln2):
            warns.append(f"[Compile-Underfull] Underfull \\hbox ({m.group(1)}) at lines {ln1}-{ln2}.")

    for m in re.finditer(r"LaTeX Warning: Reference `([^']+)' on page \d+ undefined on input line (\d+)", last_pass):
        ln = int(m.group(2))
        if in_scope(ln):
            warns.append(f"[Compile-Ref] Undefined reference `{m.group(1)}` at line {ln}.")

    if "LaTeX Font Warning:" in last_pass:
        warns.append("[Compile-Font] LaTeX Font Warning detected during final pass; check font sizes.")

    pdf_path = tex_path.with_suffix(".pdf")
    pdftotext_bin = shutil.which("pdftotext", path=env["PATH"])
    if pdftotext_bin and pdf_path.exists():
        bbox_proc = subprocess.run(
            [pdftotext_bin, "-bbox", str(pdf_path), "-"],
            env=env,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            errors="replace",
        )
        if bbox_proc.returncode == 0 and bbox_proc.stdout.strip():
            try:
                root = ET.fromstring(bbox_proc.stdout)
                ns = {"x": "http://www.w3.org/1999/xhtml"}
                pages = root.findall(".//x:page", ns)
                min_gap, min_page = float("inf"), -1
                for p_idx, page in enumerate(pages, 1):
                    footer_cut = float(page.attrib.get("height", "793.701")) - 42.0
                    words = page.findall(".//x:word", ns)
                    footer_ys = [float(w.attrib["yMin"]) for w in words if float(w.attrib["yMin"]) > footer_cut]
                    body_ys = [float(w.attrib["yMax"]) for w in words if float(w.attrib["yMin"]) <= footer_cut]
                    if footer_ys and body_ys:
                        gap = min(footer_ys) - max(body_ys)
                        if gap < min_gap:
                            min_gap, min_page = gap, p_idx
                        if gap < 6.0:
                            fails.append(f"[Compile-FooterOverlap] Page {p_idx}/{len(pages)}: footer collision (gap={gap:.1f}pt < 6.0pt).")
                        elif gap < 10.0:
                            warns.append(f"[Compile-FooterTight] Page {p_idx}/{len(pages)}: tight footer gap ({gap:.1f}pt < 10.0pt).")
                if pages and min_page != -1:
                    info_lines.append(f"PDF layout: {len(pages)} pages, min footer gap={min_gap:.1f}pt (P{min_page:02d})")
                elif pages:
                    info_lines.append(f"PDF layout: {len(pages)} pages")
            except ET.ParseError:
                warns.append("[Compile-Layout] Failed to parse pdftotext -bbox XML for footer clearance check.")


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="Zero-dependency LaTeX and plain-text pre-flight linter for sci-prose.")
    src_group = parser.add_mutually_exclusive_group(required=True)
    src_group.add_argument("--tex", type=Path, help="Path to root LaTeX file (e.g., main.tex).")
    src_group.add_argument("--text", type=Path, help="Path to plain-text or Markdown file.")
    src_group.add_argument("--stdin", action="store_true", help="Read plain text / Markdown from stdin.")
    parser.add_argument("--bib", type=Path, default=None, help="Optional path to .bib file (LaTeX mode).")
    parser.add_argument("--section", default=None, help="Optional section substring to audit (LaTeX mode).")
    parser.add_argument(
        "--venue",
        choices=["auto", "media", "author-year", "numeric", "nature"],
        default="auto",
        help="Venue register (default: auto-detected from LaTeX preamble).",
    )
    parser.add_argument("--config", type=Path, default=None, help="Optional `.sci-prose.json` / `.academic-lint.json`.")
    parser.add_argument("--compile", action="store_true", help="Run latexmk -pdf -g and audit build logs (LaTeX mode).")
    args = parser.parse_args(argv)

    is_latex = args.tex is not None
    has_includes = False
    if is_latex:
        full_text, has_includes = expand_latex_inputs(args.tex)
        full_no_comments = strip_comments(full_text)
        cfg = load_project_config(args.tex, args.config)
        scope_name, snippet, start_line, end_line = extract_section_scope(full_text, args.section)
    else:
        full_text = sys.stdin.read() if args.stdin else args.text.read_text(encoding="utf-8", errors="replace")
        full_no_comments = full_text
        cfg = load_project_config(args.text, args.config)
        scope_name = "stdin" if args.stdin else args.text.name
        snippet, start_line, end_line = full_text, 1, max(1, full_text.count("\n") + 1)

    profile = detect_venue_profile(full_text, args.venue, cfg, is_latex=is_latex)
    bib_keys: Optional[Set[str]] = None
    if is_latex and args.bib and args.bib.exists():
        bib_keys = set(re.findall(r"@\w+\{([^,\s]+)\s*,", args.bib.read_text(encoding="utf-8", errors="replace")))

    fails: List[str] = []
    warns: List[str] = []
    info_lines: List[str] = [f"Venue profile: {profile['profile_name']} (cite_mode={profile['cite_mode']})"]

    cadence_lines = check_prose(
        scope_name, snippet, full_text, full_no_comments, start_line, bib_keys, profile, is_latex, fails, warns
    )
    if is_latex:
        check_tables(snippet, full_no_comments, profile, fails, warns)
        if args.compile:
            run_compile_check(args.tex, start_line, end_line, not has_includes, fails, warns, info_lines)

    print(f"=== lint_manuscript.py | Scope: {scope_name} (L{start_line}-L{end_line}) ===")
    for il in info_lines:
        print(il)
    if cadence_lines:
        print("Cadence summary:")
        for cl in cadence_lines:
            print(cl)
    print(f"\nFAILs ({len(fails)}):")
    for f in fails:
        print(f"  [FAIL] {f}")
    print(f"\nWARNs ({len(warns)}):")
    for w in warns:
        print(f"  [WARN] {w}")

    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
