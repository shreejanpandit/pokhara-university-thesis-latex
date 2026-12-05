#!/usr/bin/env python3
"""
convert_to_pu_latex.py
Convert Word (.docx), Markdown (.md), or Plain Text (.txt) drafts into
Pokhara University FoST MSc Thesis LaTeX files.

Zero external Python dependencies (uses stdlib zipfile + xml.etree for .docx).
"""

from __future__ import annotations

import argparse
import os
import re
import shutil
import sys
import xml.etree.ElementTree as ET
import zipfile
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List, Optional, Tuple


W_NS = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
R_NS = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
A_NS = "http://schemas.openxmlformats.org/drawingml/2006/main"
REL_NS = "http://schemas.openxmlformats.org/package/2006/relationships"


def escape_latex(text: str) -> str:
    """Escape LaTeX special characters in plain text without mangling whitespace."""
    replacements = [
        ("\\", r"\textbackslash{}"),
        ("&", r"\&"),
        ("%", r"\%"),
        ("$", r"\$"),
        ("#", r"\#"),
        ("_", r"\_"),
        ("{", r"\{"),
        ("}", r"\}"),
        ("~", r"\textasciitilde{}"),
        ("^", r"\textasciicircum{}"),
    ]
    out = text
    for k, v in replacements:
        out = out.replace(k, v)
    return out


def slugify(text: str) -> str:
    s = re.sub(r"[^a-zA-Z0-9]+", "-", text.lower()).strip("-")
    return s[:40] or "section"


def normalize_pu_refs(tex: str) -> str:
    """Normalize common informal references to PU FoST style (Fig. n, Eq. (n))."""
    tex = re.sub(r"\bFigures?\s+(\d+(?:\.\d+)?)", r"Fig.~\1", tex)
    tex = re.sub(r"\bEquations?\s*\(?(\d+(?:\.\d+)?)\)?", r"Eq.~(\1)", tex)
    return tex


@dataclass
class SectionDoc:
    kind: str  # "abstract", "acknowledgements", "chapter", "appendix", "body"
    title: str
    number: Optional[int] = None
    blocks: List[str] = field(default_factory=list)


# ---------------------------------------------------------------------------
# .docx parser (stdlib zipfile + xml.etree)
# ---------------------------------------------------------------------------

def _wtag(local: str) -> str:
    return f"{{{W_NS}}}{local}"


def _parse_docx_rels(zf: zipfile.ZipFile) -> Dict[str, str]:
    rels: Dict[str, str] = {}
    if "word/_rels/document.xml.rels" not in zf.namelist():
        return rels
    root = ET.fromstring(zf.read("word/_rels/document.xml.rels"))
    for rel in root.findall(f"{{{REL_NS}}}Relationship"):
        rid = rel.attrib.get("Id", "")
        target = rel.attrib.get("Target", "")
        if rid and target:
            rels[rid] = target.lstrip("/")
    return rels


def _extract_runs_latex(p_elem: ET.Element, zf: zipfile.ZipFile, rels: Dict[str, str], figures_dir: Path, img_counter: List[int]) -> Tuple[str, List[str]]:
    parts: List[str] = []
    images: List[str] = []

    for child in p_elem:
        tag = child.tag
        if tag == _wtag("r"):
            rpr = child.find(_wtag("rPr"))
            is_bold = rpr is not None and rpr.find(_wtag("b")) is not None and rpr.find(_wtag("b")).attrib.get(_wtag("val"), "1") != "0"
            is_italic = rpr is not None and rpr.find(_wtag("i")) is not None and rpr.find(_wtag("i")).attrib.get(_wtag("val"), "1") != "0"

            # Check embedded images inside <w:drawing>
            for blip in child.findall(f".//{{{A_NS}}}blip"):
                rid = blip.attrib.get(f"{{{R_NS}}}embed")
                if rid and rid in rels:
                    media_rel = rels[rid]
                    zip_path = media_rel if media_rel.startswith("word/") else f"word/{media_rel}"
                    if zip_path in zf.namelist():
                        img_counter[0] += 1
                        ext = Path(zip_path).suffix.lower() or ".png"
                        out_name = f"fig_imported_{img_counter[0]:02d}{ext}"
                        figures_dir.mkdir(parents=True, exist_ok=True)
                        (figures_dir / out_name).write_bytes(zf.read(zip_path))
                        images.append(f"figures/{out_name}")

            run_texts: List[str] = []
            for sub in child:
                if sub.tag == _wtag("t"):
                    run_texts.append(sub.text or "")
                elif sub.tag == _wtag("tab"):
                    run_texts.append(" ")
                elif sub.tag == _wtag("br"):
                    run_texts.append("\n")
            raw = "".join(run_texts)
            if raw:
                escaped = escape_latex(raw)
                if is_bold and is_italic:
                    escaped = rf"\textbf{{\textit{{{escaped}}}}}"
                elif is_bold:
                    escaped = rf"\textbf{{{escaped}}}"
                elif is_italic:
                    escaped = rf"\textit{{{escaped}}}"
                parts.append(escaped)
        elif tag == _wtag("hyperlink"):
            sub_txt, sub_imgs = _extract_runs_latex(child, zf, rels, figures_dir, img_counter)
            parts.append(sub_txt)
            images.extend(sub_imgs)

    return "".join(parts).strip(), images


def _convert_docx_table(tbl_elem: ET.Element, zf: zipfile.ZipFile, rels: Dict[str, str], figures_dir: Path, img_counter: List[int], table_counter: List[int], pending_caption: Optional[str]) -> str:
    rows: List[List[str]] = []
    for tr in tbl_elem.findall(_wtag("tr")):
        row: List[str] = []
        for tc in tr.findall(_wtag("tc")):
            cell_parts = []
            for p in tc.findall(_wtag("p")):
                t, _ = _extract_runs_latex(p, zf, rels, figures_dir, img_counter)
                if t:
                    cell_parts.append(t)
            row.append(" ".join(cell_parts).strip())
        if any(row):
            rows.append(row)

    if not rows:
        return ""

    ncols = max(len(r) for r in rows)
    for r in rows:
        while len(r) < ncols:
            r.append("")

    table_counter[0] += 1
    cap = pending_caption or f"Imported table {table_counter[0]}."
    lbl = f"tab:imported-{table_counter[0]:02d}"
    col_spec = "@{}" + ("l" if ncols > 1 else "") + (">{\\raggedright\\arraybackslash}X" * max(1, ncols - 1)) + "@{}"

    lines = [
        r"\begin{table}[!htbp]",
        rf"\caption{{{cap}}}",
        rf"\label{{{lbl}}}",
        rf"\begin{{tabularx}}{{\textwidth}}{{{col_spec}}}",
        r"\toprule",
        " & ".join(rows[0]) + r" \\",
        r"\midrule",
    ]
    for r in rows[1:]:
        lines.append(" & ".join(r) + r" \\")
    lines.extend([r"\bottomrule", r"\end{tabularx}", r"\end{table}"])
    return "\n".join(lines)


def parse_docx(path: Path, figures_dir: Path) -> List[Tuple[str, str]]:
    """Return a stream of (block_type, payload) tuples from a .docx file."""
    blocks: List[Tuple[str, str]] = []
    with zipfile.ZipFile(path, "r") as zf:
        rels = _parse_docx_rels(zf)
        doc_root = ET.fromstring(zf.read("word/document.xml"))
        body = doc_root.find(_wtag("body"))
        if body is None:
            return blocks

        img_counter = [0]
        table_counter = [0]
        pending_table_caption: Optional[str] = None

        for child in body:
            if child.tag == _wtag("p"):
                ppr = child.find(_wtag("pPr"))
                style_val = ""
                has_num = False
                if ppr is not None:
                    pstyle = ppr.find(_wtag("pStyle"))
                    if pstyle is not None:
                        style_val = pstyle.attrib.get(_wtag("val"), "")
                    has_num = ppr.find(_wtag("numPr")) is not None

                text, imgs = _extract_runs_latex(child, zf, rels, figures_dir, img_counter)

                for img_path in imgs:
                    blocks.append(("image", img_path))

                if not text:
                    continue

                s_low = style_val.lower()
                if s_low in ("heading1", "heading 1", "title") or re.match(r"^(chapter\s+\d+|appendix\s+[a-z])\b", text, re.I):
                    blocks.append(("h1", text))
                elif s_low in ("heading2", "heading 2"):
                    blocks.append(("h2", text))
                elif s_low in ("heading3", "heading 3"):
                    blocks.append(("h3", text))
                elif "list" in s_low or has_num:
                    blocks.append(("bullet", text))
                elif re.match(r"^Table\s+\d+(?:\.\d+)?[:.\s]+", text, re.I):
                    pending_table_caption = re.sub(r"^Table\s+\d+(?:\.\d+)?[:.\s]+", "", text, flags=re.I).strip()
                elif re.match(r"^Fig(?:ure)?\.?\s+\d+(?:\.\d+)?[:.\s]+", text, re.I):
                    cap = re.sub(r"^Fig(?:ure)?\.?\s+\d+(?:\.\d+)?[:.\s]+", "", text, flags=re.I).strip()
                    if blocks and blocks[-1][0] == "image":
                        img_p = blocks.pop()[1]
                        blocks.append(("figure", f"{img_p}|||{cap}"))
                    else:
                        blocks.append(("para", text))
                else:
                    # Also detect numeric section headings like "1.1 Background" or "1.1.1 Overview"
                    if re.match(r"^\d+\.\d+\.\d+\.?\s+\S+", text):
                        blocks.append(("h3", re.sub(r"^\d+\.\d+\.\d+\.?\s+", "", text)))
                    elif re.match(r"^\d+\.\d+\.?\s+\S+", text):
                        blocks.append(("h2", re.sub(r"^\d+\.\d+\.?\s+", "", text)))
                    else:
                        blocks.append(("para", text))

            elif child.tag == _wtag("tbl"):
                tbl_tex = _convert_docx_table(child, zf, rels, figures_dir, img_counter, table_counter, pending_table_caption)
                pending_table_caption = None
                if tbl_tex:
                    blocks.append(("raw", tbl_tex))

    return blocks


# ---------------------------------------------------------------------------
# Markdown / Plain-text parser
# ---------------------------------------------------------------------------

def _inline_md_to_latex(text: str) -> str:
    """Convert inline markdown (**bold**, *italic*, `code`) into LaTeX safely."""
    tokens: List[str] = []

    def stash(val: str) -> str:
        tokens.append(val)
        return f"@@TOK{len(tokens)-1}@@"

    # Preserve inline math $...$
    text = re.sub(r"\$([^$\n]+)\$", lambda m: stash(f"${m.group(1)}$"), text)
    # Code spans
    text = re.sub(r"`([^`]+)`", lambda m: stash(rf"\texttt{{{escape_latex(m.group(1))}}}"), text)
    # Bold
    text = re.sub(r"\*\*([^*]+)\*\*", lambda m: stash(rf"\textbf{{{escape_latex(m.group(1))}}}"), text)
    # Italic
    text = re.sub(r"\*([^*]+)\*", lambda m: stash(rf"\textit{{{escape_latex(m.group(1))}}}"), text)

    out = escape_latex(text)
    for idx, val in enumerate(tokens):
        out = out.replace(f"@@TOK{idx}@@", val)
    return out


def parse_markdown_or_text(path: Path) -> List[Tuple[str, str]]:
    raw_lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
    blocks: List[Tuple[str, str]] = []
    i = 0
    table_idx = 0
    pending_table_caption: Optional[str] = None
    para_buf: List[str] = []

    def flush_para() -> None:
        if para_buf:
            joined = " ".join(para_buf).strip()
            para_buf.clear()
            if joined:
                blocks.append(("para", _inline_md_to_latex(joined)))

    while i < len(raw_lines):
        line = raw_lines[i].rstrip()
        stripped = line.strip()

        if not stripped:
            flush_para()
            i += 1
            continue

        # Markdown headings
        m_h = re.match(r"^(#{1,3})\s+(.+)$", stripped)
        if m_h:
            flush_para()
            lvl = len(m_h.group(1))
            title = _inline_md_to_latex(m_h.group(2).strip())
            blocks.append((f"h{lvl}", title))
            i += 1
            continue

        # Plain-text Chapter / Appendix / Preliminary headings
        if re.match(r"^(CHAPTER\s+\d+|Chapter\s+\d+[:.\s]|APPENDIX\s+[A-Z]|Appendix\s+[A-Z][:.\s]|ABSTRACT|ACKNOWLEDGEMENTS?)$", stripped, re.I) or re.match(r"^(?:CHAPTER|Chapter)\s+\d+[:.\s]+.+$", stripped):
            flush_para()
            blocks.append(("h1", _inline_md_to_latex(stripped)))
            i += 1
            continue

        m_sub = re.match(r"^(\d+\.\d+\.\d+)\.?\s+(.+)$", stripped)
        if m_sub:
            flush_para()
            blocks.append(("h3", _inline_md_to_latex(m_sub.group(2))))
            i += 1
            continue

        m_sec = re.match(r"^(\d+\.\d+)\.?\s+(.+)$", stripped)
        if m_sec and len(stripped) < 120:
            flush_para()
            blocks.append(("h2", _inline_md_to_latex(m_sec.group(2))))
            i += 1
            continue

        # Markdown image: ![caption](path)
        m_img = re.match(r"^!\[(.*?)\]\((.+?)\)$", stripped)
        if m_img:
            flush_para()
            cap = _inline_md_to_latex(m_img.group(1).strip() or "Imported figure.")
            img_p = m_img.group(2).strip()
            blocks.append(("figure", f"{img_p}|||{cap}"))
            i += 1
            continue

        # Table caption line right before markdown table
        if re.match(r"^Table\s+\d+(?:\.\d+)?[:.\s]+", stripped, re.I):
            flush_para()
            pending_table_caption = _inline_md_to_latex(
                re.sub(r"^Table\s+\d+(?:\.\d+)?[:.\s]+", "", stripped, flags=re.I).strip()
            )
            i += 1
            continue

        # Markdown table block
        if stripped.startswith("|") and i + 1 < len(raw_lines) and re.match(r"^\|[\s:\-|]+\|$", raw_lines[i + 1].strip()):
            flush_para()
            tbl_lines = []
            while i < len(raw_lines) and raw_lines[i].strip().startswith("|"):
                tbl_lines.append(raw_lines[i].strip())
                i += 1
            parsed_rows = []
            for idx_r, tl in enumerate(tbl_lines):
                if idx_r == 1:
                    continue
                cells = [_inline_md_to_latex(c.strip()) for c in tl.strip("|").split("|")]
                parsed_rows.append(cells)
            if parsed_rows:
                table_idx += 1
                ncols = max(len(r) for r in parsed_rows)
                for r in parsed_rows:
                    while len(r) < ncols:
                        r.append("")
                cap = pending_table_caption or f"Imported table {table_idx}."
                pending_table_caption = None
                col_spec = "@{}" + ("l" if ncols > 1 else "") + (">{\\raggedright\\arraybackslash}X" * max(1, ncols - 1)) + "@{}"
                t_tex = [
                    r"\begin{table}[!htbp]",
                    rf"\caption{{{cap}}}",
                    rf"\label{{tab:imported-{table_idx:02d}}}",
                    rf"\begin{{tabularx}}{{\textwidth}}{{{col_spec}}}",
                    r"\toprule",
                    " & ".join(parsed_rows[0]) + r" \\",
                    r"\midrule",
                ]
                for r in parsed_rows[1:]:
                    t_tex.append(" & ".join(r) + r" \\")
                t_tex.extend([r"\bottomrule", r"\end{tabularx}", r"\end{table}"])
                blocks.append(("raw", "\n".join(t_tex)))
            continue

        # Bullets / numbered lists
        m_bul = re.match(r"^(?:[-*•])\s+(.+)$", stripped)
        if m_bul:
            flush_para()
            blocks.append(("bullet", _inline_md_to_latex(m_bul.group(1))))
            i += 1
            continue

        m_enum = re.match(r"^\d+[.)]\s+(.+)$", stripped)
        if m_enum:
            flush_para()
            blocks.append(("enum", _inline_md_to_latex(m_enum.group(1))))
            i += 1
            continue

        para_buf.append(stripped)
        i += 1

    flush_para()
    return blocks


# ---------------------------------------------------------------------------
# Assemble blocks into PU LaTeX sections
# ---------------------------------------------------------------------------

def _blocks_to_sections(blocks: List[Tuple[str, str]]) -> List[SectionDoc]:
    sections: List[SectionDoc] = []
    current = SectionDoc(kind="chapter", title="INTRODUCTION", number=1)
    chap_num = 0
    fig_num = 0

    i = 0
    while i < len(blocks):
        btype, payload = blocks[i]

        if btype == "h1":
            low = payload.strip().lower()
            if "abstract" in low:
                if current.blocks or sections:
                    sections.append(current)
                current = SectionDoc(kind="abstract", title="ABSTRACT")
            elif "acknowledgement" in low or "acknowledgment" in low:
                if current.blocks or sections:
                    sections.append(current)
                current = SectionDoc(kind="acknowledgements", title="ACKNOWLEDGEMENTS")
            elif low.startswith("appendix"):
                if current.blocks or sections:
                    sections.append(current)
                clean_title = re.sub(r"^Appendix\s+[A-Z]?[:.\s]*", "", payload, flags=re.I).strip() or "Additional Material"
                current = SectionDoc(kind="appendix", title=clean_title)
            elif "reference" in low:
                # Skip manual reference text headings if bibliography uses references.bib
                if current.blocks or sections:
                    sections.append(current)
                current = SectionDoc(kind="references_note", title="REFERENCES")
            else:
                if current.blocks or sections:
                    sections.append(current)
                chap_num += 1
                clean_title = re.sub(r"^Chapter\s+\d+[:.\s]*", "", payload, flags=re.I).strip() or payload
                current = SectionDoc(kind="chapter", title=clean_title.upper(), number=chap_num)
            i += 1
            continue

        if btype == "h2":
            current.blocks.append(rf"\section{{{payload}}}")
        elif btype == "h3":
            current.blocks.append(rf"\subsection{{{payload}}}")
        elif btype == "para":
            current.blocks.append(normalize_pu_refs(payload))
        elif btype == "raw":
            current.blocks.append(payload)
        elif btype in ("image", "figure"):
            fig_num += 1
            if "|||" in payload:
                img_p, cap = payload.split("|||", 1)
            else:
                img_p, cap = payload, f"Imported figure {fig_num}."
            fig_tex = "\n".join([
                r"\begin{figure}[!htbp]",
                r"\centering",
                rf"\includegraphics[width=0.85\textwidth]{{{img_p}}}",
                rf"\caption{{{cap}}}",
                rf"\label{{fig:imported-{fig_num:02d}}}",
                r"\end{figure}",
            ])
            current.blocks.append(fig_tex)
        elif btype in ("bullet", "enum"):
            env = "itemize" if btype == "bullet" else "enumerate"
            items = [rf"\item {normalize_pu_refs(payload)}"]
            while i + 1 < len(blocks) and blocks[i + 1][0] == btype:
                i += 1
                items.append(rf"\item {normalize_pu_refs(blocks[i][1])}")
            current.blocks.append("\n".join([rf"\begin{{{env}}}"] + items + [rf"\end{{{env}}}"]))
        i += 1

    if current.blocks or not sections:
        sections.append(current)
    return [s for s in sections if s.blocks or s.kind in ("chapter", "abstract")]


def render_section(sec: SectionDoc) -> str:
    body = "\n\n".join(sec.blocks)
    if sec.kind == "abstract":
        return (
            "% Auto-converted abstract — verify 300-350 words, single page, no citations.\n"
            "\\fmpage{ABSTRACT}\n\n"
            f"{body}\n\n"
            "\\vspace{\\baselineskip}\n"
            "\\noindent\\textbf{Keywords:} \\ThesisKeywords\n"
        )
    if sec.kind == "acknowledgements":
        return (
            "\\fmpage{ACKNOWLEDGEMENTS}\n\n"
            f"{body}\n\n"
            "\\PuSignature{Signature\\\\\n"
            "Name of the Student: \\AuthorName\\\\\n"
            "P.U. Registration Number: \\AuthorRegNo\\\\\n"
            "Date:}\n"
        )
    if sec.kind == "appendix":
        lbl = slugify(sec.title)
        return f"\\chapter{{{sec.title}}}\n\\label{{app:{lbl}}}\n\n{body}\n"
    if sec.kind == "chapter":
        return f"\\chapter{{{sec.title}}}\n\n{body}\n"
    return body + "\n"


def convert_file(input_path: Path, out_dir: Path, single_file: Optional[Path] = None, backup: bool = False, dry_run: bool = False) -> Dict[str, object]:
    ext = input_path.suffix.lower()
    figures_dir = out_dir / "figures"

    if ext == ".docx":
        blocks = parse_docx(input_path, figures_dir)
    elif ext in (".md", ".markdown", ".txt"):
        blocks = parse_markdown_or_text(input_path)
    else:
        raise ValueError(f"Unsupported input format '{ext}'. Expected .docx, .md, or .txt.")

    if single_file is not None:
        # Render everything cleanly into one target .tex file
        sections = _blocks_to_sections(blocks)
        rendered = "\n\n".join(render_section(s) for s in sections if s.kind != "references_note")
        target = single_file if single_file.is_absolute() else (out_dir / single_file)
        if not dry_run:
            target.parent.mkdir(parents=True, exist_ok=True)
            if backup and target.exists():
                shutil.copy2(target, target.with_suffix(target.suffix + ".bak"))
            target.write_text(rendered, encoding="utf-8")
        return {"written": [str(target)], "sections": len(sections), "blocks": len(blocks)}

    sections = _blocks_to_sections(blocks)
    written: List[str] = []
    appendices: List[SectionDoc] = []
    chap_idx = 0

    for sec in sections:
        if sec.kind == "references_note":
            continue
        if sec.kind == "abstract":
            target = out_dir / "frontmatter" / "abstract.tex"
        elif sec.kind == "acknowledgements":
            target = out_dir / "frontmatter" / "acknowledgements.tex"
        elif sec.kind == "appendix":
            appendices.append(sec)
            continue
        else:
            chap_idx += 1
            slug = slugify(sec.title)
            if chap_idx <= 5:
                defaults = [
                    "ch01-introduction.tex",
                    "ch02-literature.tex",
                    "ch03-methodology.tex",
                    "ch04-results.tex",
                    "ch05-conclusion.tex",
                ]
                fname = defaults[chap_idx - 1]
            else:
                fname = f"ch{chap_idx:02d}-{slug}.tex"
            target = out_dir / "chapters" / fname

        content = render_section(sec)
        if not dry_run:
            target.parent.mkdir(parents=True, exist_ok=True)
            if backup and target.exists():
                shutil.copy2(target, target.with_suffix(target.suffix + ".bak"))
            target.write_text(content, encoding="utf-8")
        written.append(str(target))

    if appendices:
        app_target = out_dir / "backmatter" / "appendices.tex"
        app_content = "\n\n".join(render_section(a) for a in appendices)
        if not dry_run:
            app_target.parent.mkdir(parents=True, exist_ok=True)
            if backup and app_target.exists():
                shutil.copy2(app_target, app_target.with_suffix(app_target.suffix + ".bak"))
            app_target.write_text(app_content, encoding="utf-8")
        written.append(str(app_target))

    return {"written": written, "sections": len(sections), "blocks": len(blocks)}


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Convert Word (.docx), Markdown (.md), or Plain Text (.txt) into Pokhara University FoST LaTeX chapters."
    )
    parser.add_argument("input", type=Path, help="Path to .docx, .md, or .txt file")
    parser.add_argument("--out-dir", type=Path, default=Path("."), help="Target PU thesis LaTeX directory (default: .)")
    parser.add_argument("--single-file", type=Path, default=None, help="Write all converted content to one .tex file instead of splitting chapters")
    parser.add_argument("--backup", action="store_true", help="Create .bak backups before overwriting existing .tex files")
    parser.add_argument("--dry-run", action="store_true", help="Preview detected sections without writing files")
    args = parser.parse_args()

    if not args.input.exists():
        print(f"Error: Input file not found: {args.input}", file=sys.stderr)
        return 1

    res = convert_file(args.input, args.out_dir.resolve(), args.single_file, args.backup, args.dry_run)
    action = "Would write" if args.dry_run else "Wrote"
    print(f"Parsed {res['blocks']} blocks into {res['sections']} sections. {action}:")
    for p in res["written"]:
        print(f"  - {p}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
