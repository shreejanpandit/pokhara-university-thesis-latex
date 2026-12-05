#!/usr/bin/env python3
"""
pu_thesis_mcp.py
Zero-dependency Model Context Protocol (MCP) stdio server for Pokhara University
FoST MSc theses. Exposes guideline rules, Word/Markdown/Text-to-LaTeX
conversion, metadata scaffolding, compliance verification, and XeLaTeX build.
"""

from __future__ import annotations

import json
import re
import subprocess
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional

ROOT_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT_DIR / "tools"))

from convert_to_pu_latex import convert_file  # noqa: E402
from verify_guideline import check_thesis  # noqa: E402


GUIDELINE_RULES: Dict[str, Any] = {
    "source": "A Guideline for the Preparation of Master's Thesis, Faculty of Science and Technology (FoST), Pokhara University (September 2019)",
    "paper_and_margins": {
        "paper": "A4 (21 cm x 29.7 cm)",
        "left": "3.0 cm",
        "right": "2.5 cm",
        "top": "2.5 cm",
        "bottom": "2.5 cm",
    },
    "typography": {
        "font_family": "Times New Roman (everywhere, including URLs and code)",
        "body_size_pt": 12,
        "line_spacing": 1.5,
        "chapter_and_section_headings": "12 pt bold, left-aligned, ALL CAPS chapter titles",
        "preliminary_page_headings": "16 pt bold, centered",
        "list_headings_toc_lot_lof": "14 pt bold, centered",
        "figure_caption_size_pt": 11,
        "table_caption_size_pt": 12,
        "hyphenation": "Disabled (word breaking across lines not allowed)",
    },
    "preliminary_order": [
        "Cover page (unnumbered)",
        "Title page (roman i, number omitted)",
        "Declaration (ii)",
        "Recommendation (iii)",
        "Certificate (iv)",
        "Acknowledgements (v)",
        "Abstract (vi; 300-350 words, 1 page, NO citations, 3-7 keywords)",
        "Table of Content (no dot leaders, bold CHAPTER n)",
        "List of tables",
        "List of figures",
        "List of appendices",
        "List of abbreviations/acronyms",
    ],
    "citations_and_captions": {
        "citation_style": "Harvard author-year: \\parencite{k} -> (Author & Author, Year); \\textcite{k} -> Author and Author (Year); 3+ authors -> et al.",
        "figure_citation": "Fig. n.n (e.g., Fig.~\\ref{fig:example})",
        "figure_caption": "Below figure, left-aligned, 11 pt, label 'Fig. 1.1 Title'",
        "table_citation": "Table n.n (e.g., Table~\\ref{tab:example})",
        "table_caption": "Above table, left-aligned, 12 pt, label 'Table 1.1. Title'",
        "equation_citation": "Eq. (n) via \\eqnref{eq:label}",
    },
}


def _tool_get_guideline_rules(args: Dict[str, Any]) -> Dict[str, Any]:
    topic = (args.get("topic") or "all").strip().lower()
    if topic == "all" or topic not in GUIDELINE_RULES:
        return GUIDELINE_RULES
    return {topic: GUIDELINE_RULES[topic]}


def _tool_convert_document(args: Dict[str, Any]) -> Dict[str, Any]:
    input_path = Path(args["input_path"]).expanduser().resolve()
    out_dir = Path(args.get("out_dir") or ROOT_DIR).expanduser().resolve()
    single = Path(args["single_file"]) if args.get("single_file") else None
    backup = bool(args.get("backup", True))
    dry_run = bool(args.get("dry_run", False))
    return convert_file(input_path, out_dir, single_file=single, backup=backup, dry_run=dry_run)


def _tool_update_metadata(args: Dict[str, Any]) -> Dict[str, Any]:
    project_dir = Path(args.get("project_dir") or ROOT_DIR).expanduser().resolve()
    meta_path = project_dir / "metadata.tex"
    if not meta_path.exists():
        raise FileNotFoundError(f"metadata.tex not found in {project_dir}")

    field_to_macro = {
        "title": "ThesisTitle",
        "author_name": "AuthorName",
        "registration_no": "AuthorRegNo",
        "roll_no": "AuthorRollNo",
        "email": "AuthorEmail",
        "degree": "DegreeName",
        "degree_abbrev": "DegreeAbbrev",
        "university": "UniversityName",
        "faculty": "FacultyName",
        "school": "SchoolName",
        "city": "SubmissionCity",
        "month": "SubmissionMonth",
        "year": "SubmissionYear",
        "supervisor": "SupervisorName",
        "supervisor_designation": "SupervisorDesignation",
        "external_examiner": "ExternalExaminerName",
        "department_head": "DepartmentHeadName",
        "keywords": "ThesisKeywords",
    }
    text = meta_path.read_text(encoding="utf-8")
    updated: List[str] = []
    for key, macro in field_to_macro.items():
        if key in args and args[key] is not None:
            val = str(args[key])
            pattern = rf"(\\renewcommand\{{\\{macro}\}}\{{)(.*?)(\}})"
            if re.search(pattern, text, re.S):
                text = re.sub(pattern, lambda m: f"{m.group(1)}{val}{m.group(3)}", text, count=1, flags=re.S)
                updated.append(macro)
    meta_path.write_text(text, encoding="utf-8")
    return {"metadata_file": str(meta_path), "updated_macros": updated}


def _tool_check_compliance(args: Dict[str, Any]) -> Dict[str, Any]:
    project_dir = Path(args.get("project_dir") or ROOT_DIR).expanduser().resolve()
    return check_thesis(project_dir)


def _tool_build_thesis(args: Dict[str, Any]) -> Dict[str, Any]:
    project_dir = Path(args.get("project_dir") or ROOT_DIR).expanduser().resolve()
    proc = subprocess.run(
        ["latexmk", "-xelatex", "-interaction=nonstopmode", "main.tex"],
        cwd=str(project_dir),
        capture_output=True,
        text=True,
    )
    log_path = project_dir / "main.log"
    errs = 0
    if log_path.exists():
        errs = len(re.findall(r"^! ", log_path.read_text(encoding="utf-8", errors="replace"), re.M))
    return {
        "returncode": proc.returncode,
        "latex_errors": errs,
        "pdf_exists": (project_dir / "main.pdf").exists(),
        "stdout_tail": "\n".join(proc.stdout.splitlines()[-25:]),
        "stderr_tail": "\n".join(proc.stderr.splitlines()[-15:]),
    }


TOOLS = [
    {
        "name": "get_guideline_rules",
        "description": "Return Pokhara University FoST MSc thesis formatting, structure, caption, and Harvard citation rules.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "topic": {
                    "type": "string",
                    "description": "Optional topic key: paper_and_margins, typography, preliminary_order, citations_and_captions, or all",
                }
            },
        },
    },
    {
        "name": "convert_document_to_latex",
        "description": "Convert a Word (.docx), Markdown (.md), or Plain Text (.txt) thesis draft into PU FoST LaTeX chapters/frontmatter.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "input_path": {"type": "string", "description": "Path to .docx, .md, or .txt source file"},
                "out_dir": {"type": "string", "description": "Target LaTeX repo directory (defaults to template root)"},
                "single_file": {"type": "string", "description": "Optional single .tex destination instead of chapter splitting"},
                "backup": {"type": "boolean", "default": True},
                "dry_run": {"type": "boolean", "default": False},
            },
            "required": ["input_path"],
        },
    },
    {
        "name": "update_metadata",
        "description": "Update thesis title, author, registration number, supervisor, and keywords in metadata.tex.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "project_dir": {"type": "string"},
                "title": {"type": "string"},
                "author_name": {"type": "string"},
                "registration_no": {"type": "string"},
                "roll_no": {"type": "string"},
                "email": {"type": "string"},
                "month": {"type": "string"},
                "year": {"type": "string"},
                "supervisor": {"type": "string"},
                "external_examiner": {"type": "string"},
                "department_head": {"type": "string"},
                "keywords": {"type": "string"},
            },
        },
    },
    {
        "name": "check_thesis_compliance",
        "description": "Audit .tex files and main.log against Pokhara University FoST guideline rules.",
        "inputSchema": {
            "type": "object",
            "properties": {"project_dir": {"type": "string"}},
        },
    },
    {
        "name": "build_thesis",
        "description": "Compile main.tex using latexmk -xelatex and report build status and errors.",
        "inputSchema": {
            "type": "object",
            "properties": {"project_dir": {"type": "string"}},
        },
    },
]


RESOURCES = [
    {
        "uri": "pu-thesis://guideline-summary",
        "name": "PU FoST 2019 MSc Thesis Guideline Summary",
        "mimeType": "application/json",
    },
    {
        "uri": "pu-thesis://template-structure",
        "name": "Template Directory Layout",
        "mimeType": "text/plain",
    },
]


def _handle_request(req: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    method = req.get("method", "")
    req_id = req.get("id")
    params = req.get("params") or {}

    if method == "initialize":
        return {
            "jsonrpc": "2.0",
            "id": req_id,
            "result": {
                "protocolVersion": "2024-11-05",
                "capabilities": {"tools": {}, "resources": {}},
                "serverInfo": {"name": "pu-fost-thesis-mcp", "version": "1.0.0"},
            },
        }
    if method in ("notifications/initialized", "notifications/cancelled"):
        return None
    if method == "ping":
        return {"jsonrpc": "2.0", "id": req_id, "result": {}}
    if method == "tools/list":
        return {"jsonrpc": "2.0", "id": req_id, "result": {"tools": TOOLS}}
    if method == "tools/call":
        name = params.get("name")
        args = params.get("arguments") or {}
        dispatch = {
            "get_guideline_rules": _tool_get_guideline_rules,
            "convert_document_to_latex": _tool_convert_document,
            "update_metadata": _tool_update_metadata,
            "check_thesis_compliance": _tool_check_compliance,
            "build_thesis": _tool_build_thesis,
        }
        if name not in dispatch:
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "error": {"code": -32601, "message": f"Unknown tool: {name}"},
            }
        try:
            payload = dispatch[name](args)
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {"content": [{"type": "text", "text": json.dumps(payload, indent=2)}]},
            }
        except Exception as exc:
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {
                    "isError": True,
                    "content": [{"type": "text", "text": f"Error: {exc}"}],
                },
            }
    if method == "resources/list":
        return {"jsonrpc": "2.0", "id": req_id, "result": {"resources": RESOURCES}}
    if method == "resources/read":
        uri = params.get("uri")
        if uri == "pu-thesis://guideline-summary":
            txt = json.dumps(GUIDELINE_RULES, indent=2)
        elif uri == "pu-thesis://template-structure":
            files = sorted(str(p.relative_to(ROOT_DIR)) for p in ROOT_DIR.rglob("*") if p.is_file() and ".git" not in p.parts)
            txt = "\n".join(files)
        else:
            return {"jsonrpc": "2.0", "id": req_id, "error": {"code": -32602, "message": f"Unknown resource: {uri}"}}
        return {
            "jsonrpc": "2.0",
            "id": req_id,
            "result": {"contents": [{"uri": uri, "mimeType": "text/plain", "text": txt}]},
        }
    if req_id is None:
        return None
    return {"jsonrpc": "2.0", "id": req_id, "error": {"code": -32601, "message": f"Method not found: {method}"}}


def main() -> int:
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        try:
            req = json.loads(line)
        except json.JSONDecodeError as exc:
            sys.stdout.write(json.dumps({"jsonrpc": "2.0", "id": None, "error": {"code": -32700, "message": str(exc)}}) + "\n")
            sys.stdout.flush()
            continue
        resp = _handle_request(req)
        if resp is not None:
            sys.stdout.write(json.dumps(resp) + "\n")
            sys.stdout.flush()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
