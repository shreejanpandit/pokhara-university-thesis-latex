import json
import subprocess
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))

from convert_to_pu_latex import convert_file  # noqa: E402
from verify_guideline import check_thesis  # noqa: E402


def _make_sample_docx(path: Path) -> None:
    content_types = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">
  <Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>
  <Default Extension="xml" ContentType="application/xml"/>
  <Default Extension="png" ContentType="image/png"/>
  <Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/>
</Types>"""
    rels = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
  <Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/image" Target="media/image1.png"/>
</Relationships>"""
    doc_xml = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"
            xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"
            xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main">
  <w:body>
    <w:p><w:pPr><w:pStyle w:val="Heading1"/></w:pPr><w:r><w:t>Abstract</w:t></w:r></w:p>
    <w:p><w:r><w:t>This thesis studies 100% accuracy &amp; edge models.</w:t></w:r></w:p>
    <w:p><w:pPr><w:pStyle w:val="Heading1"/></w:pPr><w:r><w:t>Chapter 1: Introduction</w:t></w:r></w:p>
    <w:p><w:pPr><w:pStyle w:val="Heading2"/></w:pPr><w:r><w:t>Background</w:t></w:r></w:p>
    <w:p><w:r><w:t>As shown in Figure 1.1 and </w:t></w:r><w:r><w:rPr><w:b/></w:rPr><w:t>bold text</w:t></w:r><w:r><w:t>.</w:t></w:r></w:p>
    <w:p><w:r><w:drawing><a:blip r:embed="rId1"/></w:drawing></w:r></w:p>
    <w:p><w:r><w:t>Fig. 1.1 Sample extracted diagram.</w:t></w:r></w:p>
    <w:p><w:r><w:t>Table 1.1 Summary metrics.</w:t></w:r></w:p>
    <w:tbl>
      <w:tr><w:tc><w:p><w:r><w:t>Method</w:t></w:r></w:p></w:tc><w:tc><w:p><w:r><w:t>F1</w:t></w:r></w:p></w:tc></w:tr>
      <w:tr><w:tc><w:p><w:r><w:t>Model A</w:t></w:r></w:p></w:tc><w:tc><w:p><w:r><w:t>88.5%</w:t></w:r></w:p></w:tc></w:tr>
    </w:tbl>
  </w:body>
</w:document>"""
    # Minimal 1x1 PNG header bytes
    png_bytes = b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\x01\x00\x00\x00\x01\x08\x02\x00\x00\x00\x90wS\xde"
    with zipfile.ZipFile(path, "w") as zf:
        zf.writestr("[Content_Types].xml", content_types)
        zf.writestr("word/_rels/document.xml.rels", rels)
        zf.writestr("word/document.xml", doc_xml)
        zf.writestr("word/media/image1.png", png_bytes)


class TestPUTools(unittest.TestCase):
    def test_template_passes_guideline_checks(self):
        res = check_thesis(ROOT)
        self.assertTrue(res["ok"], f"Errors: {res['errors']}")
        self.assertEqual(res["errors"], [])

    def test_verifier_catches_violations(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp)
            (p / "frontmatter").mkdir()
            (p / "chapters").mkdir()
            (p / "backmatter").mkdir()
            (p / "frontmatter" / "abstract.tex").write_text(r"Bad \parencite{k}.", encoding="utf-8")
            (p / "chapters" / "ch01.tex").write_text(
                "See Figure~\\ref{fig:a}.\n"
                "\\begin{table}\\begin{tabular}{ll}a&b\\end{tabular}\\caption{Bad}\\end{table}\n"
                "\\begin{figure}\\caption{Bad}\\includegraphics{a.png}\\end{figure}\n",
                encoding="utf-8",
            )
            res = check_thesis(p)
            self.assertFalse(res["ok"])
            self.assertEqual(len(res["errors"]), 4)

    def test_docx_conversion_extracts_media_tables_and_escapes(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp_p = Path(tmp)
            docx = tmp_p / "draft.docx"
            _make_sample_docx(docx)
            out_dir = tmp_p / "out"
            res = convert_file(docx, out_dir)
            self.assertEqual(len(res["written"]), 2)
            abs_tex = (out_dir / "frontmatter" / "abstract.tex").read_text(encoding="utf-8")
            self.assertIn(r"100\%", abs_tex)
            self.assertIn(r"\&", abs_tex)
            ch1_tex = (out_dir / "chapters" / "ch01-introduction.tex").read_text(encoding="utf-8")
            self.assertIn(r"\chapter{INTRODUCTION}", ch1_tex)
            self.assertIn(r"\section{Background}", ch1_tex)
            self.assertIn(r"\textbf{bold text}", ch1_tex)
            self.assertIn(r"Fig.~1.1", ch1_tex)
            self.assertIn(r"\includegraphics[width=0.85\textwidth]{figures/fig_imported_01.png}", ch1_tex)
            self.assertIn(r"\caption{Sample extracted diagram.}", ch1_tex)
            self.assertIn(r"\caption{Summary metrics.}", ch1_tex)
            self.assertTrue((out_dir / "figures" / "fig_imported_01.png").exists())

    def test_markdown_conversion(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp_p = Path(tmp)
            md = tmp_p / "notes.md"
            md.write_text(
                "# Abstract\nSummary without citations.\n\n"
                "# Chapter 1: Introduction\n## Motivation\nText with **emphasis** and $x^2$.\n\n"
                "- First item\n- Second item\n\n"
                "Table 1.1 Demo metrics.\n"
                "| Name | Score |\n| --- | --- |\n| A | 90% |\n",
                encoding="utf-8",
            )
            out_dir = tmp_p / "out"
            convert_file(md, out_dir)
            ch1 = (out_dir / "chapters" / "ch01-introduction.tex").read_text(encoding="utf-8")
            self.assertIn(r"\section{Motivation}", ch1)
            self.assertIn(r"\textbf{emphasis}", ch1)
            self.assertIn(r"$x^2$", ch1)
            self.assertIn(r"\begin{itemize}", ch1)
            self.assertIn(r"90\%", ch1)

    def test_mcp_server_stdio(self):
        reqs = [
            {"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {}},
            {"jsonrpc": "2.0", "method": "notifications/initialized"},
            {"jsonrpc": "2.0", "id": 2, "method": "tools/list"},
            {"jsonrpc": "2.0", "id": 3, "method": "tools/call", "params": {"name": "get_guideline_rules", "arguments": {"topic": "paper_and_margins"}}},
            {"jsonrpc": "2.0", "id": 4, "method": "tools/call", "params": {"name": "check_thesis_compliance", "arguments": {}}},
        ]
        stdin_data = "\n".join(json.dumps(r) for r in reqs) + "\n"
        proc = subprocess.run(
            [sys.executable, str(ROOT / "mcp" / "pu_thesis_mcp.py")],
            input=stdin_data,
            capture_output=True,
            text=True,
            check=True,
        )
        responses = [json.loads(line) for line in proc.stdout.strip().splitlines()]
        self.assertEqual(len(responses), 4)
        self.assertEqual(responses[0]["result"]["serverInfo"]["name"], "pu-fost-thesis-mcp")
        tool_names = [t["name"] for t in responses[1]["result"]["tools"]]
        self.assertIn("convert_document_to_latex", tool_names)
        rules_payload = json.loads(responses[2]["result"]["content"][0]["text"])
        self.assertEqual(rules_payload["paper_and_margins"]["left"], "3.0 cm")
        comp_payload = json.loads(responses[3]["result"]["content"][0]["text"])
        self.assertTrue(comp_payload["ok"])



    def test_docx_styles_xml_toc_skip_and_main_tex_sync(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp_p = Path(tmp)
            proj = tmp_p / "proj"
            (proj / "chapters").mkdir(parents=True)
            (proj / "frontmatter").mkdir()
            (proj / "backmatter").mkdir()
            (proj / "main.tex").write_text(
                "% BEGIN_APPENDICES_LIST\n\\input{frontmatter/appendices_list.tex}\n% END_APPENDICES_LIST\n"
                "% BEGIN_CHAPTERS\n\\input{chapters/ch01-introduction.tex}\n% END_CHAPTERS\n"
                "% BEGIN_APPENDICES\n\\appendix\n\\input{backmatter/appendices.tex}\n% END_APPENDICES\n",
                encoding="utf-8",
            )
            docx = tmp_p / "styled.docx"
            styles_xml = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<w:styles xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">
  <w:style w:type="paragraph" w:styleId="16"><w:name w:val="toc 1"/></w:style>
  <w:style w:type="paragraph" w:styleId="21"><w:name w:val="Heading1"/></w:style>
</w:styles>"""
            rows = "".join(
                f"<w:tr><w:tc><w:p><w:r><w:t>R{k}</w:t></w:r></w:p></w:tc><w:tc><w:p><w:r><w:t>V{k}</w:t></w:r></w:p></w:tc></w:tr>"
                for k in range(1, 15)
            )
            doc_xml = f"""<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">
  <w:body>
    <w:p><w:r><w:t>Cover boilerplate to skip</w:t></w:r></w:p>
    <w:p><w:pPr><w:pStyle w:val="16"/></w:pPr><w:r><w:t>Chapter 1: Intro 1</w:t></w:r></w:p>
    <w:p><w:pPr><w:pStyle w:val="21"/></w:pPr><w:r><w:t>Chapter 1: Intro</w:t></w:r></w:p>
    <w:p><w:r><w:t>Real body text.</w:t></w:r></w:p>
    <w:tbl>{rows}</w:tbl>
    <w:p><w:pPr><w:pStyle w:val="21"/></w:pPr><w:r><w:t>Chapter 6: Extra</w:t></w:r></w:p>
    <w:p><w:r><w:t>Sixth chapter.</w:t></w:r></w:p>
  </w:body>
</w:document>"""
            with zipfile.ZipFile(docx, "w") as zf:
                zf.writestr("[Content_Types].xml", '<?xml version="1.0" encoding="UTF-8"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"/>')
                zf.writestr("word/styles.xml", styles_xml)
                zf.writestr("word/document.xml", doc_xml)

            res = convert_file(docx, proj)
            self.assertEqual(res["sections"], 2)
            ch1 = (proj / "chapters" / "ch01-intro.tex" if (proj / "chapters" / "ch01-intro.tex").exists() else proj / "chapters" / "ch01-introduction.tex").read_text(encoding="utf-8")
            self.assertNotIn("Cover boilerplate", ch1)
            self.assertIn("xltabular", ch1)
            m_txt = (proj / "main.tex").read_text(encoding="utf-8")
            self.assertIn("ch02-literature.tex", m_txt)
            self.assertIn(r"% \appendix", m_txt)


if __name__ == "__main__":
    unittest.main()
