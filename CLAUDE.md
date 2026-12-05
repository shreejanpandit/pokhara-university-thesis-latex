# AI Agent Instructions — PU FoST MSc Thesis Template

This repository implements the Pokhara University Faculty of Science and Technology (FoST) MSc Thesis Guideline (September 2019).

- **Skill**: Read `.agents/skills/pu-thesis-latex/SKILL.md` before editing or generating chapters.
- **MCP Server**: `.mcp.json` configures `pu-thesis` (`python3 mcp/pu_thesis_mcp.py`) with tools for guideline lookup, `.docx`/`.md`/`.txt` conversion, metadata updates, compliance checks, and XeLaTeX builds.
- **Edit only content files**: `metadata.tex`, `frontmatter/*.tex`, `chapters/*.tex`, `backmatter/appendices.tex`, `references.bib`. Keep formatting inside `pu-fost-thesis.cls`.
- **Always verify before finishing**: run `make check && make`.
