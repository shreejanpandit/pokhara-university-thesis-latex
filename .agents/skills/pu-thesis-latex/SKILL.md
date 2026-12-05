---
name: pu-thesis-latex
description: Use when drafting, converting from Word/Markdown/text, formatting, or verifying a Pokhara University FoST MSc thesis in LaTeX
---

# Pokhara University FoST MSc Thesis LaTeX Skill

## Overview

This repository provides an exact LaTeX implementation of *A Guideline for the Preparation of Master's Thesis* (Faculty of Science and Technology, Pokhara University, September 2019), stored at `docs/Pokhara_University_MSc_Thesis_Guidelines.pdf`.

All layout rules live in `pu-fost-thesis.cls`. Never manually override margins, font sizes, TOC leaders, or spacing inside chapter `.tex` files.

## Project Map

- `metadata.tex`: Student name, PU registration number, title, supervisor, examiners, keywords.
- `frontmatter/`: `declaration.tex`, `recommendation.tex`, `certificate.tex`, `acknowledgements.tex`, `abstract.tex`, `appendices_list.tex`, `abbreviations.tex`.
- `chapters/`: `ch01-introduction.tex` through `ch05-conclusion.tex`.
- `backmatter/appendices.tex`: Appendices A, B, etc.
- `references.bib`: BibLaTeX Harvard database.
- `tools/convert_to_pu_latex.py`: Converts `.docx`, `.md`, or `.txt` drafts directly into PU LaTeX files.
- `tools/verify_guideline.py`: Audits `.tex` sources and `main.log` against PU rules.
- `mcp/pu_thesis_mcp.py`: Stdio MCP server exposing conversion, metadata, compliance, and build tools.

## Non-Negotiable PU FoST Rules

1. **Engine & Fonts**: Build with **XeLaTeX** (`make` or `latexmk -xelatex main.tex`). Body text is 12 pt Times New Roman, 1.5 line spacing, hyphenation disabled.
2. **Margins**: 3 cm left, 2.5 cm top/bottom/right (enforced in `pu-fost-thesis.cls`).
3. **Abstract**: `frontmatter/abstract.tex` must fit on **one page** (300–350 words), include **3–7 keywords**, and contain **zero citations**.
4. **Captions & References**:
   - Figures: caption **below** the figure (`Fig. 1.1 Title`), 11 pt, left-aligned. Cite in prose as `Fig.~\ref{fig:...}` (never `Figure~\ref{...}`).
   - Tables: caption **above** the table (`Table 1.1. Title`), 12 pt, left-aligned. Keep table text at 12 pt (do not shrink with `\small` or `\footnotesize`). Cite in prose as `Table~\ref{tab:...}`.
   - Equations: cite using `\eqnref{eq:...}` so it renders as `Eq. (n)`.
5. **Diagrams**: Black-and-white only (no colored fills). Use thick solid borders for learned models and dashed borders for label-free/I/O blocks.
6. **Harvard Citations**:
   - Parenthetical: `\parencite{key}` -> `(Author & Author, Year)` or `(Author, et al., Year)`.
   - Narrative: `\textcite{key}` -> `Author and Author (Year)`.
   - Never hand-format references in prose; add BibTeX entries to `references.bib`.

## Fast Word / Text / Markdown Conversion Workflow

When the user supplies an existing draft in `.docx`, `.md`, or `.txt`:

1. Run a dry run first or convert with backups:
   ```bash
   python3 tools/convert_to_pu_latex.py path/to/draft.docx --out-dir . --backup
   ```
   - `.docx` images are extracted automatically into `figures/` and wrapped in `\begin{figure}[!htbp]...\caption{...}\end{figure}`.
   - Tables are converted to `booktabs` + `tabularx` with `\caption{}` above the table.
   - `Abstract`, `Acknowledgements`, `Chapter 1..5`, and `Appendix A..` are routed to their matching files.
2. Update `metadata.tex` with the student's title, name, registration number, supervisor, and keywords.
3. Convert plain-text citations `(Author, Year)` into `\parencite{key}` / `\textcite{key}` backed by `references.bib`.
4. Update `frontmatter/appendices_list.tex` and `frontmatter/abbreviations.tex` to match the final appendices and acronyms.
5. Verify and build:
   ```bash
   make check && make
   ```

## Verification Checklist Before Reporting Done

- `python3 tools/verify_guideline.py` prints `PASS: All PU FoST guideline checks passed.`
- `make` exits `0` with `0` LaTeX errors and `0` undefined references/citations.
- `main.pdf` has Roman preliminary pages followed by Arabic body pages starting at `1`.
