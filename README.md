# Pokhara University Thesis LaTeX Template, Guideline & Sample

A complete, ready-to-compile **Pokhara University MSc Thesis LaTeX template**, bundled with the **official Pokhara University thesis guideline PDF**, a **full 34-page public-safe sample thesis**, a **Word (`.docx`) / Markdown (`.md`) → LaTeX converter**, and an **AI Agent Skill & MCP server**.

### Quick Downloads & Links
- **Official Guideline PDF**: [`docs/Pokhara_University_MSc_Thesis_Guidelines.pdf`](docs/Pokhara_University_MSc_Thesis_Guidelines.pdf) — exact official copy of *A Guideline for the Preparation of Master's Thesis* (Pokhara University, Faculty of Science and Technology, September 2019), on which every margin, heading, frontmatter page, caption, and citation rule in this template is built.
- **Full Sample Thesis PDF**: [`main.pdf`](main.pdf) — 34-page complete sample MSc thesis (*Email Spoofing Protection of Nepali Institutions: A Passive DNS Measurement of SPF and DMARC Deployment Under RFC 9989*) with cover, title page, frontmatter, tables, grayscale vector charts, Harvard references, and appendices (`[Your Full Name]` placeholders ready to replace).
- **LaTeX Class & Compliance Tools**: `pu-fost-thesis.cls`, zero-dependency `.docx`/`.md`/`.txt` converter (`tools/convert_to_pu_latex.py`), automated guideline verifier (`tools/verify_guideline.py`), AI Skill (`SKILL.md`), and MCP Server (`mcp/pu_thesis_mcp.py`).

---

## Why This Template?

Most unofficial LaTeX templates leave dotted TOC leaders, wrong heading sizes, APA citations, or wrong caption alignment. Every measurement in [`pu-fost-thesis.cls`](pu-fost-thesis.cls) was calibrated directly against the official [`Pokhara_University_MSc_Thesis_Guidelines.pdf`](docs/Pokhara_University_MSc_Thesis_Guidelines.pdf):

| Guideline Rule | Official Pokhara University Requirement | Implemented in Template |
| --- | --- | --- |
| **Paper & Margins** | A4; 3.0 cm left, 2.5 cm top/bottom/right | `geometry` in `pu-fost-thesis.cls` |
| **Font Family** | Times New Roman everywhere (including URLs & math symbols) | XeLaTeX `fontspec` + `unicode-math` |
| **Body Spacing** | 12 pt, 1.5 line spacing, no word hyphenation | `12bp/13.8bp` + `\setstretch{1.5}` + `[none]{hyphenat}` |
| **Cover & Title Page** | Exact vertical baselines, PU crest (`1.6 in × 1.6 in`), title 20 pt bold | `\GuidelineCover` & `\GuidelineTitlePage` |
| **Preliminary Pages** | 16 pt bold centered (`Declaration`, `Recommendation`, `Certificate`, `Acknowledgements`, `ABSTRACT`), Roman numerals | `\fmpage{...}` + exact signature gaps |
| **TOC / LOT / LOF** | 14 pt bold centered, `Title ... Page` header, **no dot leaders**, bold `CHAPTER n`, `1.1.` indent | Custom `tocloft` + `\Pu@listentry` |
| **Chapter & Section Headings** | 12 pt bold left-aligned, ALL CAPS chapter titles | `titlesec` + `\Pu@chapterhead` |
| **Captions** | Table caption **above** (`Table 1.1. Title`, 12 pt); Figure caption **below** (`Fig. 1.1 Title`, 11 pt); left-aligned | `caption` setup |
| **Citations & References** | Harvard author-year: `(Author & Author, Year)`, `Author and Author (Year)`, `(Author, et al., Year)`, `Journal, vol (no), pp.x-y`, unbroken DOI/arXiv | `biblatex` (`authoryear`) + `biber` |

---

## Quick Start

### 1. Clone and Build Locally

Requires **TeX Live** (XeLaTeX + `biber`) and **Times New Roman** installed on your system (standard on macOS and Windows; on Ubuntu/Debian install `ttf-mscorefonts-installer` or Liberation/Times equivalent).

```bash
git clone https://github.com/shreejanpandit/pokhara-university-thesis-latex.git my-thesis
cd my-thesis
make
```

This builds `main.pdf` cleanly with XeLaTeX and Biber.

### 2. Using on Overleaf

1. Upload the project ZIP (or import from GitHub) into Overleaf.
2. Open **Menu → Compiler → XeLaTeX**.
3. Click **Recompile**.

### 3. Customize for Your Own Thesis

1. Edit [`metadata.tex`](metadata.tex) with your title, name, PU registration number, supervisor, and keywords.
2. Replace `figures/pu_logo.png` only if your college/school uses a different crest (default is the Pokhara University logo).
3. Update [`frontmatter/acknowledgements.tex`](frontmatter/acknowledgements.tex), [`frontmatter/abstract.tex`](frontmatter/abstract.tex), [`frontmatter/abbreviations.tex`](frontmatter/abbreviations.tex), and [`frontmatter/appendices_list.tex`](frontmatter/appendices_list.tex).
4. Replace the sample chapters in [`chapters/ch01-introduction.tex`](chapters/ch01-introduction.tex) – [`chapters/ch05-conclusion.tex`](chapters/ch05-conclusion.tex), [`backmatter/appendices.tex`](backmatter/appendices.tex), and [`references.bib`](references.bib) with your own work.

---

## Fast Migration: Word (`.docx`), Markdown (`.md`), or Text (`.txt`) → PU LaTeX

Already drafted your thesis in Microsoft Word, Google Docs (export as `.docx`), Markdown, or plain text? Convert it in one command with **zero external Python packages**:

```bash
# Preview detected sections, tables, and figures first
python3 tools/convert_to_pu_latex.py path/to/your_thesis.docx --dry-run

# Convert into chapters/ and frontmatter/ (creates .bak backups before overwriting)
python3 tools/convert_to_pu_latex.py path/to/your_thesis.docx --out-dir . --backup

# Or convert a single chapter / markdown / plain-text file
python3 tools/convert_to_pu_latex.py chapter1_draft.md --single-file chapters/ch01-introduction.tex --backup
```

**What the converter handles automatically:**
- Splits `Abstract`, `Acknowledgements`, `Chapter 1..N`, and `Appendix A..` into matching `.tex` files
- Converts Word headings (`Heading 1/2/3`) and numeric headings (`1.1`, `1.1.1`) into `\chapter`, `\section`, `\subsection`
- Preserves **bold**, *italic*, inline math, bullet lists, and numbered lists
- Extracts embedded `.docx` images into `figures/` and writes `\begin{figure}...\caption{...}\end{figure}` **below** the image
- Converts Word and Markdown tables into `booktabs` + `tabularx` with `\caption{...}` **above** the table
- Normalizes `Figure 1.2` → `Fig.~1.2` and `Equation (3.1)` → `Eq.~(3.1)` and escapes LaTeX special characters (`%`, `&`, `#`, `$`, `_`)

After converting, verify compliance and compile:

```bash
make check && make
```

---

## Using with AI Coding Agents (Skill + MCP Server)

This repo ships ready for **Claude Code**, **Cursor**, **Antigravity**, and **OpenAI Codex**:

### Agent Skill (`SKILL.md`)
- Included at [`.agents/skills/pu-thesis-latex/SKILL.md`](.agents/skills/pu-thesis-latex/SKILL.md) and [`.claude/skills/pu-thesis-latex/SKILL.md`](.claude/skills/pu-thesis-latex/SKILL.md), alongside [`AGENTS.md`](AGENTS.md) and [`CLAUDE.md`](CLAUDE.md).
- Any compatible agent opening this repository automatically learns the Pokhara University 2019 thesis constraints, Harvard citation macros (`\parencite`, `\textcite`), caption rules, and conversion pipeline.

### MCP Server (`mcp/pu_thesis_mcp.py`)
Configured out of the box in [`.mcp.json`](.mcp.json):

```json
{
  "mcpServers": {
    "pu-thesis": {
      "command": "python3",
      "args": ["mcp/pu_thesis_mcp.py"]
    }
  }
}
```

Available MCP tools:
- `get_guideline_rules` — structured Pokhara University thesis formatting & citation rules
- `convert_document_to_latex` — convert `.docx`, `.md`, or `.txt` drafts into template chapters
- `update_metadata` — cleanly update `metadata.tex`
- `check_thesis_compliance` — audit `.tex` sources and `main.log`
- `build_thesis` — compile `main.tex` with `latexmk -xelatex`

---

## Repository Structure

```text
.
├── main.tex                                      # Document entry point
├── main.pdf                                      # Full 34-page compiled sample thesis PDF
├── pu-fost-thesis.cls                            # Pokhara University MSc Thesis LaTeX class
├── metadata.tex                                  # Title, student, supervisor, keywords
├── references.bib                                # Sample Harvard bibliography
├── Makefile & latexmkrc                          # Build & check automation
├── frontmatter/                                  # Declaration, Recommendation, Certificate, Abstract, Lists
├── chapters/                                     # Full public-safe sample thesis (Chapters 1–5)
├── backmatter/appendices.tex                     # Sample Appendices A–C
├── figures/                                      # PU crest + grayscale vector sample charts
├── docs/
│   └── Pokhara_University_MSc_Thesis_Guidelines.pdf  # Official PU MSc Thesis Guideline PDF
├── tools/
│   ├── convert_to_pu_latex.py                    # Word (.docx) / Markdown / Text -> PU LaTeX
│   └── verify_guideline.py                       # Automated guideline compliance checker
├── mcp/pu_thesis_mcp.py                          # Zero-dependency stdio MCP server
├── .agents/skills/pu-thesis-latex/               # Cross-agent Skill
├── .claude/skills/pu-thesis-latex/               # Claude Code Skill
└── tests/test_tools.py                           # Automated test suite (`make test`)
```

---

## Verification & Tests

```bash
make test    # Unit tests for Word/MD converter, verifier, and stdio MCP server
make check   # Compliance audit on .tex sources and main.log
make         # Full XeLaTeX + Biber build
```

---

## License

Template files, scripts, skill, and MCP server are released under the [MIT License](LICENSE).  
[`docs/Pokhara_University_MSc_Thesis_Guidelines.pdf`](docs/Pokhara_University_MSc_Thesis_Guidelines.pdf) is the official guideline document published by Pokhara University (Faculty of Science and Technology, September 2019).
