#!/usr/bin/env python3
"""Negative control fixtures for report embedding verification.

Each test mutates a disposable copy of passing artifacts, runs verify(),
and asserts the expected check code appears. No production files are modified.
"""
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
SCRIPT = REPO_ROOT / "scripts" / "verify_report_formats.py"
REPORTS_DIR = REPO_ROOT / "reports"
PYTHON = sys.executable


def _run_verify(directory, extra_args=None):
    cmd = [PYTHON, "-B", str(SCRIPT), "--directory", str(directory)]
    if extra_args:
        cmd.extend(extra_args)
    result = subprocess.run(cmd, capture_output=True, text=True, timeout=120)
    return json.loads(result.stdout) if result.stdout else {"ok": False, "errors": [{"check": "subprocess", "message": result.stderr}]}


def _baseline_passed():
    result = _run_verify(REPORTS_DIR)
    return result.get("ok", False)


def _check_contains(result, check_code):
    return any(e.get("check") == check_code for e in result.get("errors", []))


def test_missing_embed():
    with tempfile.TemporaryDirectory() as td:
        td = Path(td)
        (td / "figures").mkdir()
        for src in (REPORTS_DIR / "figures").glob("*.png"):
            import shutil
            shutil.copy2(src, td / "figures" / src.name)
        for suffix in ("md", "html", "docx", "pdf"):
            import shutil
            shutil.copy2(REPORTS_DIR / f"VASOTONIN_Clinical_Study_Report.{suffix}", td / f"VASOTONIN_Clinical_Study_Report.{suffix}")

        # Remove first embed from markdown
        md = td / "VASOTONIN_Clinical_Study_Report.md"
        text = md.read_text()
        import re
        text = re.sub(r"!\[[^\]]*\]\([^)]+\)", "", text, count=1)
        md.write_text(text)

        result = _run_verify(td)
        assert not result["ok"], "mutant should fail"
        assert _check_contains(result, "markdown.count"), f"expected markdown.count in {result['errors']}"
        print("PASS: missing_embed -> markdown.count")


def test_broken_path():
    with tempfile.TemporaryDirectory() as td:
        td = Path(td)
        (td / "figures").mkdir()
        for src in (REPORTS_DIR / "figures").glob("*.png"):
            import shutil
            shutil.copy2(src, td / "figures" / src.name)
        for suffix in ("md", "html", "docx", "pdf"):
            import shutil
            shutil.copy2(REPORTS_DIR / f"VASOTONIN_Clinical_Study_Report.{suffix}", td / f"VASOTONIN_Clinical_Study_Report.{suffix}")

        md = td / "VASOTONIN_Clinical_Study_Report.md"
        text = md.read_text()
        import re
        text = re.sub(r"!\[([^\]]*)\]\([^)]+\)", r"![\1](figures/fig11_missing.png)", text, count=1)
        md.write_text(text)

        result = _run_verify(td)
        assert not result["ok"]
        assert _check_contains(result, "markdown.path"), f"expected markdown.path in {result['errors']}"
        print("PASS: broken_path -> markdown.path")


def test_wrong_number():
    with tempfile.TemporaryDirectory() as td:
        td = Path(td)
        (td / "figures").mkdir()
        for src in (REPORTS_DIR / "figures").glob("*.png"):
            import shutil
            shutil.copy2(src, td / "figures" / src.name)
        for suffix in ("md", "html", "docx", "pdf"):
            import shutil
            shutil.copy2(REPORTS_DIR / f"VASOTONIN_Clinical_Study_Report.{suffix}", td / f"VASOTONIN_Clinical_Study_Report.{suffix}")

        md = td / "VASOTONIN_Clinical_Study_Report.md"
        text = md.read_text()
        import re
        def replace_first(match):
            alt = match.group(1)
            return match.group(0).replace(alt, alt.replace("Figure 1", "Figure 99", 1))
        text = re.sub(r"!\[([^\]]*)\]\([^)]+\)", replace_first, text, count=1)
        md.write_text(text)

        result = _run_verify(td)
        assert not result["ok"]
        assert _check_contains(result, "markdown.number"), f"expected markdown.number in {result['errors']}"
        print("PASS: wrong_number -> markdown.number")


def test_missing_docx_rel():
    with tempfile.TemporaryDirectory() as td:
        td = Path(td)
        (td / "figures").mkdir()
        for src in (REPORTS_DIR / "figures").glob("*.png"):
            import shutil
            shutil.copy2(src, td / "figures" / src.name)
        for suffix in ("md", "html", "docx", "pdf"):
            import shutil
            shutil.copy2(REPORTS_DIR / f"VASOTONIN_Clinical_Study_Report.{suffix}", td / f"VASOTONIN_Clinical_Study_Report.{suffix}")

        from zipfile import ZipFile, ZIP_DEFLATED
        import xml.etree.ElementTree as ET

        docx = td / "VASOTONIN_Clinical_Study_Report.docx"
        with ZipFile(docx) as archive:
            entries = {name: archive.read(name) for name in archive.namelist()}

        doc = ET.fromstring(entries["word/document.xml"])
        blip = doc.find(".//w:drawing//a:blip", {"w": "http://schemas.openxmlformats.org/wordprocessingml/2006/main",
                                                  "a": "http://schemas.openxmlformats.org/drawingml/2006/main",
                                                  "r": "http://schemas.openxmlformats.org/officeDocument/2006/relationships"})
        if blip is not None:
            rid = blip.get("{" + "http://schemas.openxmlformats.org/officeDocument/2006/relationships" + "}embed")
            rels = ET.fromstring(entries["word/_rels/document.xml.rels"])
            for rel in list(rels):
                if rel.get("Id") == rid:
                    rels.remove(rel)
                    break
            entries["word/_rels/document.xml.rels"] = ET.tostring(rels)

        with ZipFile(docx, "w", ZIP_DEFLATED) as archive:
            for name, data in entries.items():
                archive.writestr(name, data)

        result = _run_verify(td)
        assert not result["ok"]
        assert _check_contains(result, "docx.relationship"), f"expected docx.relationship in {result['errors']}"
        print("PASS: missing_docx_rel -> docx.relationship")


def test_missing_html_resource():
    with tempfile.TemporaryDirectory() as td:
        td = Path(td)
        (td / "figures").mkdir()
        for src in (REPORTS_DIR / "figures").glob("*.png"):
            import shutil
            shutil.copy2(src, td / "figures" / src.name)
        for suffix in ("md", "html", "docx", "pdf"):
            import shutil
            shutil.copy2(REPORTS_DIR / f"VASOTONIN_Clinical_Study_Report.{suffix}", td / f"VASOTONIN_Clinical_Study_Report.{suffix}")

        html = td / "VASOTONIN_Clinical_Study_Report.html"
        text = html.read_text()
        import re
        images = list(re.finditer(r"<img\b[^>]*>", text, flags=re.I))
        src_re = re.compile(r'''\bsrc\s*=\s*(["'])(.*?)\1''', re.S | re.I)
        first = images[0]
        tag = src_re.sub(r'src=""', first.group(), count=1)
        text = text[:first.start()] + tag + text[first.end():]
        html.write_text(text)

        result = _run_verify(td)
        assert not result["ok"]
        assert _check_contains(result, "html.resource"), f"expected html.resource in {result['errors']}"
        print("PASS: missing_html_resource -> html.resource")


def test_pdf_missing_figure():
    with tempfile.TemporaryDirectory() as td:
        td = Path(td)
        (td / "figures").mkdir()
        for src in (REPORTS_DIR / "figures").glob("*.png"):
            import shutil
            shutil.copy2(src, td / "figures" / src.name)
        for suffix in ("md", "html", "docx", "pdf"):
            import shutil
            shutil.copy2(REPORTS_DIR / f"VASOTONIN_Clinical_Study_Report.{suffix}", td / f"VASOTONIN_Clinical_Study_Report.{suffix}")

        import fitz
        pdf_path = td / "VASOTONIN_Clinical_Study_Report.pdf"
        with fitz.open(pdf_path) as pdf:
            for page in pdf:
                info = page.get_image_info(xrefs=True)
                if info:
                    page.add_redact_annot(fitz.Rect(info[0]["bbox"]))
                    page.apply_redactions(images=1)
                    break
            data = pdf.tobytes(garbage=4, deflate=True)
        pdf_path.write_bytes(data)

        result = _run_verify(td)
        assert not result["ok"]
        assert _check_contains(result, "pdf.count"), f"expected pdf.count in {result['errors']}"
        print("PASS: pdf_missing_figure -> pdf.count")


def test_wrong_image_mapping():
    with tempfile.TemporaryDirectory() as td:
        td = Path(td)
        (td / "figures").mkdir()
        for src in (REPORTS_DIR / "figures").glob("*.png"):
            import shutil
            shutil.copy2(src, td / "figures" / src.name)
        for suffix in ("md", "html", "docx", "pdf"):
            import shutil
            shutil.copy2(REPORTS_DIR / f"VASOTONIN_Clinical_Study_Report.{suffix}", td / f"VASOTONIN_Clinical_Study_Report.{suffix}")

        html = td / "VASOTONIN_Clinical_Study_Report.html"
        text = html.read_text()
        import re
        images = list(re.finditer(r"<img\b[^>]*>", text, flags=re.I))
        src_re = re.compile(r'''\bsrc\s*=\s*(["'])(.*?)\1''', re.S | re.I)
        first = images[0]
        second_src = src_re.search(images[1].group())
        if second_src:
            replacement = second_src.group(2)
            tag = src_re.sub(lambda m: 'src="' + replacement + '"', first.group(), count=1)
            text = text[:first.start()] + tag + text[first.end():]
            html.write_text(text)

        result = _run_verify(td)
        assert not result["ok"]
        assert _check_contains(result, "html.identity"), f"expected html.identity in {result['errors']}"
        print("PASS: wrong_image_mapping -> html.identity")


if __name__ == "__main__":
    if not _baseline_passed():
        print("SKIP: negative tests require a passing baseline (old reports are expected to fail)")
        sys.exit(0)

    for test in [test_missing_embed, test_broken_path, test_wrong_number,
                 test_missing_docx_rel, test_missing_html_resource,
                 test_pdf_missing_figure, test_wrong_image_mapping]:
        try:
            test()
        except AssertionError as e:
            print(f"FAIL: {test.__name__}: {e}")
            sys.exit(1)
    print("All negative control tests passed")
