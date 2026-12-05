#!/usr/bin/env python3
"""
convert_to_pu_latex.py
Zero-dependency converter from Word (.docx), Markdown (.md), or Plain Text (.txt)
into Pokhara University MSc Thesis LaTeX files.

Handles:
- Automatic splitting of Abstract, Acknowledgements, Chapters 1..N, and Appendices A..Z
- Resolving Word style IDs via word/styles.xml (ignoring TOC/LOT/LOF & frontmatter boilerplate)
- Embedded .docx image extraction into figures/ with PU-compliant below-figure captions
- Word & Markdown tables converted to booktabs + tabularx with above-table captions
- Bullet/numbered lists, bold/italic/code spans, inline math, and special-character escaping
- Updating main.tex chapter & appendix includes automatically for full project conversions
"""

from __future__ import annotations

import argparse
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
    text = text.replace("\r", "").replace("\x0b", " ").replace("\x0c", " ")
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


def _strip_heading_formatting(text: str) -> str:
    """Remove outer \\textbf{...} or \\textit{...} wrappers from headings."""
    s = text.strip()
    changed = True
    while changed:
        changed = False
        for cmd in (r"\textbf{", r"\textit{"):
            if s.startswith(cmd) and s.endswith("}"):
                depth = 0
                balanced = True
                for idx, ch in enumerate(s):
                    if ch == "{":
                        depth += 1
                    elif ch == "}":
                        depth -= 1
                        if depth == 0 and idx < len(s) - 1:
                            balanced = False
                            break
                if balanced and depth == 0:
                    s = s[len(cmd):-1].strip()
                    changed = True
    return s


def slugify(text: str) -> str:
    s = re.sub(r"[^a-zA-Z0-9]+", "-", text.lower()).strip("-")
    return s[:40] or "section"


def normalize_pu_refs(tex: str) -> str:
    """Normalize common informal references to PU style (Fig. n, Eq. (n))."""
    tex = re.sub(r"\bFigures?\s+(\d+(?:\.\d+)?)", r"Fig.~\1", tex)
    tex = re.sub(r"\bEquations?\s*\(?(\d+(?:\.\d+)?)\)?", r"Eq.~(\1)", tex)
    return tex


@dataclass
class SectionDoc:
    kind: str  # "abstract", "acknowledgements", "chapter", "appendix", "references_note", "skip"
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


def _parse_docx_styles(zf: zipfile.ZipFile) -> Dict[str, str]:
    """Map Word styleId -> lowercase style name via word/styles.xml."""
    styles: Dict[str, str] = {}
    if "word/styles.xml" not in zf.namelist():
        return styles
    root = ET.fromstring(zf.read("word/styles.xml"))
    for st in root.findall(_wtag("style")):
        sid = st.attrib.get(_wtag("styleId"), "")
        nm = st.find(_wtag("name"))
        if sid:
            val = nm.attrib.get(_wtag("val"), sid) if nm is not None else sid
            styles[sid] = val.lower()
    return styles


def _extract_runs_latex(p_elem: ET.Element, zf: zipfile.ZipFile, rels: Dict[str, str], figures_dir: Path, img_counter: List[int]) -> Tuple[str, List[str]]:
    parts: List[str] = []
    images: List[str] = []

    for child in p_elem:
        tag = child.tag
        if tag == _wtag("r"):
            rpr = child.find(_wtag("rPr"))
            is_bold = rpr is not None and rpr.find(_wtag("b")) is not None and rpr.find(_wtag("b")).attrib.get(_wtag("val"), "1") != "0"
            is_italic = rpr is not None and rpr.find(_wtag("i")) is not None and rpr.find(_wtag("i")).attrib.get(_wtag("val"), "1") != "0"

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


def _render_table_latex(rows: List[List[str]], cap: str, lbl: str) -> str:
    ncols = max(len(r) for r in rows)
    for r in rows:
        while len(r) < ncols:
            r.append("")
    col_spec = "@{}" + (r">{\raggedright\arraybackslash}X" * ncols) + "@{}"
    if len(rows) > 12 or sum(len(c) for r in rows for c in r) > 1400:
        lines = [
            rf"\begin{{xltabular}}{{\textwidth}}{{{col_spec}}}",
            rf"\caption{{{cap}}}\label{{{lbl}}}\\",
            r"\toprule",
            " & ".join(rows[0]) + r" \\",
            r"\midrule",
            r"\endfirsthead",
            r"\toprule",
            " & ".join(rows[0]) + r" \\",
            r"\midrule",
            r"\endhead",
            r"\bottomrule",
            r"\endlastfoot",
        ]
        for r in rows[1:]:
            lines.append(" & ".join(r) + r" \\")
        lines.append(r"\end{xltabular}")
        return "\n".join(lines)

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

    table_counter[0] += 1
    cap = pending_caption or f"Imported table {table_counter[0]}."
    lbl = f"tab:imported-{table_counter[0]:02d}"
    return _render_table_latex(rows, cap, lbl)


def parse_docx(path: Path, figures_dir: Path) -> List[Tuple[str, str]]:
    """Return a stream of (block_type, payload) tuples from a .docx file."""
    blocks: List[Tuple[str, str]] = []
    with zipfile.ZipFile(path, "r") as zf:
        rels = _parse_docx_rels(zf)
        styles = _parse_docx_styles(zf)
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

                style_name = styles.get(style_val, style_val).lower().strip()
                # Skip Word-generated TOC / List of Tables / List of Figures entries
                if style_name.startswith("toc") or style_name in ("table of figures", "table of authorities"):
                    continue

                text, imgs = _extract_runs_latex(child, zf, rels, figures_dir, img_counter)

                for img_path in imgs:
                    blocks.append(("image", img_path))

                if not text:
                    continue

                plain_heading = _strip_heading_formatting(text)

                if (
                    style_name in ("heading1", "heading 1")
                    or re.match(r"^(chapter\s+\d+|appendix\s+[a-z])\b", plain_heading, re.I)
                ):
                    blocks.append(("h1", plain_heading))
                elif style_name in ("heading2", "heading 2"):
                    blocks.append(("h2", re.sub(r"^\d+\.\d+\.?\s+", "", plain_heading)))
                elif style_name in ("heading3", "heading 3"):
                    blocks.append(("h3", re.sub(r"^\d+\.\d+\.\d+\.?\s+", "", plain_heading)))
                elif "list" in style_name or has_num:
                    blocks.append(("bullet", text))
                elif re.match(r"^Table\s+\d+(?:\.\d+)?[:.\s]+", plain_heading, re.I):
                    pending_table_caption = re.sub(r"^Table\s+\d+(?:\.\d+)?[:.\s]+", "", plain_heading, flags=re.I).strip()
                elif re.match(r"^Fig(?:ure)?\.?\s+\d+(?:\.\d+)?[:.\s]+", plain_heading, re.I):
                    cap = re.sub(r"^Fig(?:ure)?\.?\s+\d+(?:\.\d+)?[:.\s]+", "", plain_heading, flags=re.I).strip()
                    if blocks and blocks[-1][0] == "image":
                        img_p = blocks.pop()[1]
                        blocks.append(("figure", f"{img_p}|||{cap}"))
                    else:
                        blocks.append(("para", text))
                else:
                    if re.match(r"^\d+\.\d+\.\d+\.?\s+\S+", plain_heading):
                        blocks.append(("h3", re.sub(r"^\d+\.\d+\.\d+\.?\s+", "", plain_heading)))
                    elif re.match(r"^\d+\.\d+\.?\s+\S+", plain_heading) and len(plain_heading) < 120:
                        blocks.append(("h2", re.sub(r"^\d+\.\d+\.?\s+", "", plain_heading)))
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

    text = re.sub(r"\$([^$\n]+)\$", lambda m: stash(f"${m.group(1)}$"), text)
    text = re.sub(r"`([^`]+)`", lambda m: stash(rf"\texttt{{{escape_latex(m.group(1))}}}"), text)
    text = re.sub(r"\*\*([^*]+)\*\*", lambda m: stash(rf"\textbf{{{escape_latex(m.group(1))}}}"), text)
    text = re.sub(r"\*([^*]+)\*", lambda m: stash(rf"\textit{{{escape_latex(m.group(1))}}}"), text)

    escaped = escape_latex(text)
    for idx, val in enumerate(tokens):
        escaped = escaped.replace(f"@@TOK{idx}@@", val)
    return escaped


def parse_markdown_or_text(path: Path) -> List[Tuple[str, str]]:
    raw_lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
    blocks: List[Tuple[str, str]] = []
    para_buf: List[str] = []
    pending_table_caption: Optional[str] = None
    table_idx = 0

    def flush_para() -> None:
        if para_buf:
            joined = " ".join(x.strip() for x in para_buf if x.strip())
            if joined:
                blocks.append(("para", _inline_md_to_latex(joined)))
            para_buf.clear()

    i = 0
    while i < len(raw_lines):
        line = raw_lines[i]
        stripped = line.strip()

        if not stripped:
            flush_para()
            i += 1
            continue

        m_h = re.match(r"^(#{1,3})\s+(.+)$", stripped)
        if m_h:
            flush_para()
            lvl = len(m_h.group(1))
            title = _strip_heading_formatting(_inline_md_to_latex(m_h.group(2).strip()))
            blocks.append((f"h{lvl}", title))
            i += 1
            continue

        if re.match(r"^(Abstract|Acknowledgements|Acknowledgments|Chapter\s+\d+.*|Appendix\s+[A-Z].*)$", stripped, re.I):
            flush_para()
            blocks.append(("h1", escape_latex(stripped)))
            i += 1
            continue

        m_sub = re.match(r"^(\d+\.\d+\.\d+)\.?\s+(.+)$", stripped)
        if m_sub:
            flush_para()
            blocks.append(("h3", _strip_heading_formatting(_inline_md_to_latex(m_sub.group(2)))))
            i += 1
            continue

        m_sec = re.match(r"^(\d+\.\d+)\.?\s+(.+)$", stripped)
        if m_sec and len(stripped) < 120:
            flush_para()
            blocks.append(("h2", _strip_heading_formatting(_inline_md_to_latex(m_sec.group(2)))))
            i += 1
            continue

        m_img = re.match(r"^!\[(.*?)\]\((.+?)\)$", stripped)
        if m_img:
            flush_para()
            cap = _inline_md_to_latex(m_img.group(1).strip() or "Imported figure.")
            img_p = m_img.group(2).strip()
            blocks.append(("figure", f"{img_p}|||{cap}"))
            i += 1
            continue

        if re.match(r"^Table\s+\d+(?:\.\d+)?[:.\s]+", stripped, re.I):
            flush_para()
            pending_table_caption = _inline_md_to_latex(
                re.sub(r"^Table\s+\d+(?:\.\d+)?[:.\s]+", "", stripped, flags=re.I).strip()
            )
            i += 1
            continue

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
                cap = pending_table_caption or f"Imported table {table_idx}."
                pending_table_caption = None
                blocks.append(("raw", _render_table_latex(parsed_rows, cap, f"tab:imported-{table_idx:02d}")))
            continue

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
# Section splitter & LaTeX writer
# ---------------------------------------------------------------------------

_BOILERPLATE_H1 = {
    "declaration",
    "recommendation",
    "supervisor's recommendation",
    "supervisors recommendation",
    "certificate",
    "certificate of evaluation",
    "table of contents",
    "table of content",
    "contents",
    "list of tables",
    "list of figures",
    "list of appendices",
    "list of abbreviations",
    "list of abbreviations/acronyms",
    "abbreviations",
    "acronyms",
}


def _blocks_to_sections(blocks: List[Tuple[str, str]]) -> List[SectionDoc]:
    has_h1 = any(b[0] == "h1" for b in blocks)
    sections: List[SectionDoc] = []
    # If the document has explicit top-level headings, ignore pre-heading cover boilerplate
    current = SectionDoc(
        kind="skip" if has_h1 else "chapter",
        title="PREAMBLE" if has_h1 else "INTRODUCTION",
        number=None if has_h1 else 1,
    )
    chap_num = 0 if has_h1 else 1
    fig_num = 0
    app_idx = 0

    i = 0
    while i < len(blocks):
        btype, payload = blocks[i]
        if btype == "h1":
            low = payload.lower().strip()
            if current.blocks or (sections and current.kind not in ("skip",)):
                if current.kind != "skip":
                    sections.append(current)
            if "abstract" in low:
                current = SectionDoc(kind="abstract", title="ABSTRACT")
            elif "acknowledg" in low:
                current = SectionDoc(kind="acknowledgements", title="ACKNOWLEDGEMENTS")
            elif low in _BOILERPLATE_H1 or low.startswith("list of "):
                current = SectionDoc(kind="skip", title=payload)
            elif low.startswith("appendix"):
                app_idx += 1
                clean_title = re.sub(r"^Appendix\s+[A-Z]?[:.\s]*", "", payload, flags=re.I).strip() or "Additional Material"
                current = SectionDoc(kind="appendix", title=clean_title, number=app_idx)
            elif "reference" in low or "bibliography" in low:
                current = SectionDoc(kind="references_note", title="REFERENCES")
            else:
                chap_num += 1
                clean_title = re.sub(r"^Chapter\s+\d+[:.\s]*", "", payload, flags=re.I).strip() or payload
                current = SectionDoc(kind="chapter", title=clean_title.upper(), number=chap_num)
            i += 1
            continue

        if current.kind == "skip":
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

    if current.kind != "skip" and (current.blocks or not sections):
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


def _sync_main_tex(out_dir: Path, chapter_files: List[str], appendices: List[SectionDoc], backup: bool) -> None:
    """Update main.tex chapter & appendix includes when converting into a full project directory."""
    main_tex = out_dir / "main.tex"
    if not main_tex.exists():
        return
    txt = main_tex.read_text(encoding="utf-8")
    if backup:
        shutil.copy2(main_tex, main_tex.with_suffix(".tex.bak"))

    if chapter_files and "% BEGIN_CHAPTERS" in txt and "% END_CHAPTERS" in txt:
        chap_block = "\n".join(f"\\input{{chapters/{cf}}}" for cf in chapter_files)
        txt = re.sub(
            r"% BEGIN_CHAPTERS\n.*?% END_CHAPTERS",
            lambda _m: f"% BEGIN_CHAPTERS\n{chap_block}\n% END_CHAPTERS",
            txt,
            flags=re.S,
        )

    if appendices:
        app_list_path = out_dir / "frontmatter" / "appendices_list.tex"
        if backup and app_list_path.exists():
            shutil.copy2(app_list_path, app_list_path.with_suffix(".tex.bak"))
        letters = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
        rows = [
            f"\\noindent Appendix {letters[idx]}. {sec.title}\\hfill\\pageref{{app:{slugify(sec.title)}}}\\par"
            for idx, sec in enumerate(appendices[:len(letters)])
        ]
        app_list_content = (
            "% Auto-generated List of Appendices\n"
            "\\fmlistpage{LIST OF APPENDICES}\n"
            "{\\setstretch{1.5}\\setlength{\\parskip}{0pt}\\begin{adjustwidth}{0cm}{1.9cm}\n"
            "\\PuTitlePageRow{2.37cm}{59.7pt}{7.2pt}\n"
            + "\n".join(rows)
            + "\n\\end{adjustwidth}}\n"
        )
        app_list_path.write_text(app_list_content, encoding="utf-8")
        if "% BEGIN_APPENDICES_LIST" in txt and "% END_APPENDICES_LIST" in txt:
            txt = re.sub(
                r"% BEGIN_APPENDICES_LIST\n.*?% END_APPENDICES_LIST",
                lambda _m: "% BEGIN_APPENDICES_LIST\n\\input{frontmatter/appendices_list.tex}\n% END_APPENDICES_LIST",
                txt,
                flags=re.S,
            )
        if "% BEGIN_APPENDICES" in txt and "% END_APPENDICES" in txt:
            txt = re.sub(
                r"% BEGIN_APPENDICES\n.*?% END_APPENDICES",
                lambda _m: "% BEGIN_APPENDICES\n\\appendix\n\\input{backmatter/appendices.tex}\n% END_APPENDICES",
                txt,
                flags=re.S,
            )
    else:
        if "% BEGIN_APPENDICES_LIST" in txt and "% END_APPENDICES_LIST" in txt:
            txt = re.sub(
                r"% BEGIN_APPENDICES_LIST\n.*?% END_APPENDICES_LIST",
                lambda _m: "% BEGIN_APPENDICES_LIST\n% \\input{frontmatter/appendices_list.tex}\n% END_APPENDICES_LIST",
                txt,
                flags=re.S,
            )
        if "% BEGIN_APPENDICES" in txt and "% END_APPENDICES" in txt:
            txt = re.sub(
                r"% BEGIN_APPENDICES\n.*?% END_APPENDICES",
                lambda _m: "% BEGIN_APPENDICES\n% \\appendix\n% \\input{backmatter/appendices.tex}\n% END_APPENDICES",
                txt,
                flags=re.S,
            )

    main_tex.write_text(txt, encoding="utf-8")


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
    ref_notes: List[SectionDoc] = []
    chapter_files: List[str] = []
    chap_idx = 0

    for sec in sections:
        if sec.kind == "references_note":
            ref_notes.append(sec)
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
            chapter_files.append(fname)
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

    if ref_notes and not dry_run and (out_dir / "main.tex").exists():
        ref_out = out_dir / "references_imported.txt"
        ref_lines = [b for s in ref_notes for b in s.blocks]
        if ref_lines:
            ref_out.write_text("\n\n".join(ref_lines) + "\n", encoding="utf-8")

    if not dry_run:
        _sync_main_tex(out_dir, chapter_files, appendices, backup)

    return {"written": written, "sections": len(sections), "blocks": len(blocks)}


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Convert Word (.docx), Markdown (.md), or Plain Text (.txt) into Pokhara University MSc Thesis LaTeX chapters."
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
