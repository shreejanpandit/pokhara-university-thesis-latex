#!/usr/bin/env python3
"""
verify_guideline.py
Automated compliance checker for Pokhara University FoST MSc thesis sources and build output.
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path
from typing import Dict, List


def check_thesis(project_dir: Path) -> Dict[str, object]:
    errors: List[str] = []
    warnings: List[str] = []

    tex_files = sorted(
        list((project_dir / "frontmatter").glob("*.tex"))
        + list((project_dir / "chapters").glob("*.tex"))
        + list((project_dir / "backmatter").glob("*.tex"))
    )

    for tf in tex_files:
        rel = tf.relative_to(project_dir)
        text = tf.read_text(encoding="utf-8", errors="replace")

        # 1. Must cite figures as Fig., not Figure
        for m in re.finditer(r"\bFigure[~ ]+\\ref\{", text):
            line_no = text[:m.start()].count("\n") + 1
            errors.append(f"{rel}:{line_no}: Use 'Fig.~\\ref{{...}}' instead of 'Figure~\\ref{{...}}' (PU Guideline p. 19).")

        # 2. Equations should use \eqnref{...}
        for m in re.finditer(r"\bEquation[~ ]+\(?\\ref\{", text):
            line_no = text[:m.start()].count("\n") + 1
            warnings.append(f"{rel}:{line_no}: Prefer '\\eqnref{{...}}' so equations render as 'Eq. (n)'.")

        # 3. Prefer \parencite / \textcite over raw \cite
        for m in re.finditer(r"\\cite\{", text):
            line_no = text[:m.start()].count("\n") + 1
            warnings.append(f"{rel}:{line_no}: Use '\\parencite{{...}}' or '\\textcite{{...}}' for Harvard formatting.")

        # 4. Table captions must come BEFORE tabular/tabularx; no \small/\footnotesize inside tables
        for m in re.finditer(r"\\begin\{table\}(.*?)\\end\{table\}", text, re.S):
            blk = m.group(1)
            cap_idx = blk.find(r"\caption")
            tab_idx = min([i for i in (blk.find(r"\begin{tabular"), blk.find(r"\begin{xltabular")) if i != -1] or [-1])
            if cap_idx != -1 and tab_idx != -1 and cap_idx > tab_idx:
                line_no = text[:m.start()].count("\n") + 1
                errors.append(f"{rel}:{line_no}: Table caption must appear ABOVE tabular environment (PU Guideline p. 19).")
            if r"\label{" not in blk:
                line_no = text[:m.start()].count("\n") + 1
                warnings.append(f"{rel}:{line_no}: Table missing \\label{{...}}.")
            if re.search(r"\\(small|footnotesize|scriptsize|tiny)\b", blk):
                line_no = text[:m.start()].count("\n") + 1
                warnings.append(f"{rel}:{line_no}: Avoid shrinking font size inside tables; PU uses 12 pt.")

        # 5. Figure captions must come AFTER graphic/tikzpicture
        for m in re.finditer(r"\\begin\{figure\}(.*?)\\end\{figure\}", text, re.S):
            blk = m.group(1)
            cap_idx = blk.find(r"\caption")
            gfx_idx = max(blk.find(r"\includegraphics"), blk.find(r"\end{tikzpicture}"))
            if cap_idx != -1 and gfx_idx != -1 and cap_idx < gfx_idx:
                line_no = text[:m.start()].count("\n") + 1
                errors.append(f"{rel}:{line_no}: Figure caption must appear BELOW the figure (PU Guideline p. 19).")
            if r"\label{" not in blk:
                line_no = text[:m.start()].count("\n") + 1
                warnings.append(f"{rel}:{line_no}: Figure missing \\label{{...}}.")

        # 6. Abstract must not contain citations
        if tf.name == "abstract.tex" and re.search(r"\\(parencite|textcite|cite)\{", text):
            errors.append(f"{rel}: Abstract must NOT contain citations (PU Guideline Sec. 3.1.10).")

    # Check main.log if compiled
    log_path = project_dir / "main.log"
    log_info: Dict[str, object] = {}
    if log_path.exists():
        log_txt = log_path.read_text(encoding="utf-8", errors="replace")
        latex_errs = len(re.findall(r"^! ", log_txt, re.M))
        overfulls = len(re.findall(r"Overfull \\hbox", log_txt))
        undef_refs = len(re.findall(r"There were undefined references|Citation .* undefined", log_txt))
        log_info = {"latex_errors": latex_errs, "overfull_hbox": overfulls, "undefined_refs": undef_refs}
        if latex_errs:
            errors.append(f"main.log reports {latex_errs} LaTeX error(s).")
        if overfulls:
            warnings.append(f"main.log reports {overfulls} Overfull \\hbox warning(s).")
        if undef_refs:
            errors.append("main.log reports undefined references or citations.")

    return {
        "ok": len(errors) == 0,
        "errors": errors,
        "warnings": warnings,
        "log": log_info,
        "checked_files": len(tex_files),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Check PU FoST LaTeX thesis compliance.")
    parser.add_argument("project_dir", nargs="?", type=Path, default=Path("."), help="Thesis directory (default: .)")
    args = parser.parse_args()

    res = check_thesis(args.project_dir.resolve())
    print(f"Checked {res['checked_files']} .tex files.")
    if res["log"]:
        print(f"Build log: {res['log']}")
    for e in res["errors"]:
        print(f"ERROR: {e}")
    for w in res["warnings"]:
        print(f"WARN:  {w}")
    if res["ok"]:
        print("PASS: All PU FoST guideline checks passed.")
        return 0
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
