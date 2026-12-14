#!/usr/bin/env python3
"""Programmatic embedding checks, not visual or scientific certification.

API: verify(output_dir, expected_order=DEFAULT_ORDER) -> JSON-serializable dict.
CLI: python scripts/verify_report_formats.py --directory reports [--negative-tests]
Exit 0 means all requested checks passed; exit 1 means at least one failed.
Negative controls require a passing baseline and modify disposable copies only.
Dependencies: Pillow, PyMuPDF, Python standard library.
"""
from __future__ import annotations

import argparse
import base64
import hashlib
import io
import json
import math
import posixpath
import re
import shutil
import tempfile
import xml.etree.ElementTree as ET
from collections import Counter
from html.parser import HTMLParser
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED

from PIL import Image, ImageChops, ImageStat
try:
    import pymupdf as fitz
except ImportError:
    import fitz

BASENAME = "VASOTONIN_Clinical_Study_Report"
DEFAULT_ORDER = (11, 1, 5, 2, 3, 4, 7, 6, 8, 9, 10)
FIGURES = set(range(1, 12))
MD_IMAGE = re.compile(r"!\[([^\]]*)\]\(([^)\n]+)\)")
CAPTION = re.compile(r"^\s*Figure\s+(\d+)\s*[:.]\s*(\S.*)", re.I | re.S)
NS = {"w": "http://schemas.openxmlformats.org/wordprocessingml/2006/main",
      "a": "http://schemas.openxmlformats.org/drawingml/2006/main",
      "r": "http://schemas.openxmlformats.org/officeDocument/2006/relationships",
      "wp": "http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing"}
REL_NS = "http://schemas.openxmlformats.org/package/2006/relationships"


def _caption_number(text):
    match = CAPTION.match(text or "")
    return int(match.group(1)) if match else None


def _rgb(data):
    with Image.open(io.BytesIO(data)) as image:
        image.load()  # Force a complete decode, not just a valid header.
        rgba = image.convert("RGBA")
        bg = Image.new("RGBA", rgba.size, "white")
        bg.alpha_composite(rgba)
        return bg.convert("RGB")


def _pixel_hash(image):
    payload = f"RGB:{image.width}:{image.height}:".encode() + image.tobytes()
    return hashlib.sha256(payload).hexdigest()


def _nonblank(image):
    stat = ImageStat.Stat(image.convert("RGB"))
    return max(stat.stddev) > 0.5 and any(hi - lo > 5 for lo, hi in image.getextrema())


class _HTMLImages(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.images = []

    def handle_starttag(self, tag, attrs):
        if tag.lower() == "img":
            self.images.append(dict(attrs))


def _identity(image, sources, tolerant=False):
    digest = _pixel_hash(image)
    exact = [n for n, src in sources.items() if src["pixel_sha256"] == digest]
    if len(exact) == 1:
        return exact[0], {"method": "exact_rgb_pixels", "pixel_sha256": digest}
    if not tolerant:
        return None, {"method": "no_exact_rgb_match", "pixel_sha256": digest}
    # Explicit conservative tolerance for PDF recompression. Aspect must match;
    # nearest candidate must be unambiguous. Never use PDF resource counts alone.
    scores = []
    for n, src in sources.items():
        ref = src["image"]
        if abs(image.width / image.height - ref.width / ref.height) > 0.005:
            continue
        a = image.resize((128, 128), Image.Resampling.LANCZOS)
        b = ref.resize((128, 128), Image.Resampling.LANCZOS)
        delta = ImageChops.difference(a, b)
        stat = ImageStat.Stat(delta)
        mae = sum(stat.mean) / 3
        rmse = math.sqrt(sum(v * v for v in stat.rms) / 3)
        large = sum(count for i, count in enumerate(delta.histogram()) if i % 256 > 32)
        fraction = large / (128 * 128 * 3)
        scores.append((mae, rmse, fraction, n))
    scores.sort()
    if scores:
        mae, rmse, fraction, number = scores[0]
        margin = scores[1][0] - mae if len(scores) > 1 else None
        detail = {"method": "tolerant_rgb", "pixel_sha256": digest,
                  "mae_128": mae, "rmse_128": rmse, "fraction_over_32": fraction,
                  "runner_up_mae_margin": margin}
        if mae <= 3 and rmse <= 10 and fraction <= 0.01 and (margin is None or margin > 0.5):
            return number, detail
        detail["method"] = "no_unambiguous_rgb_match"
        return None, detail
    return None, {"method": "no_rgb_match", "pixel_sha256": digest}


def verify(output_dir, expected_order=DEFAULT_ORDER):
    """Read-only verification; ordinary artifact defects are returned, not raised.

    `ok` is the acceptance flag. `errors` carry stable check codes, `formats`
    contains occurrence-level evidence, and `per_figure`/`pdf_page_mapping`
    expose completeness. This cannot certify readability or scientific validity.
    """
    directory = Path(output_dir).resolve()
    expected_order = tuple(expected_order)
    if len(expected_order) != 11 or set(expected_order) != FIGURES:
        raise ValueError("expected_order must contain each figure number 1..11 exactly once")
    result = {"schema_version": 1, "directory": str(directory), "basename": BASENAME,
              "expected_order": list(expected_order), "expected_figure_count": 11,
              "ok": False, "visual_certification": False,
              "scope": "Programmatic embedding integrity only; no visual or scientific certification.",
              "errors": [], "formats": {}, "per_figure": {}, "pdf_page_mapping": {}}
    sources = {}

    def fail(code, message, **context):
        result["errors"].append({"check": code, "message": str(message), **context})

    def complete(fmt, records):
        order = [r.get("figure") for r in records]
        result["formats"][fmt] = {"occurrences": records, "count": len(records), "order": order}
        if len(records) != 11:
            fail(fmt + ".count", f"Expected 11 displayed embeds; found {len(records)}")
        if Counter(order) != Counter(expected_order):
            fail(fmt + ".completeness", "Each source figure must occur exactly once", actual=order)
        if order != list(expected_order):
            fail(fmt + ".order", "Narrative order differs from expected", actual=order)

    for path in sorted((directory / "figures").glob("*.png")):
        match = re.fullmatch(r"fig(\d{2})_.+\.png", path.name)
        if not match or int(match.group(1)) not in FIGURES:
            fail("source.filename", "Unexpected scientific PNG filename", path=str(path))
            continue
        number = int(match.group(1))
        if number in sources:
            fail("source.duplicate", "Multiple source files for one figure", figure=number)
            continue
        try:
            image = _rgb(path.read_bytes())
            if not _nonblank(image):
                fail("source.nonblank", "Source image is blank", figure=number)
            sources[number] = {"path": path, "image": image, "pixel_sha256": _pixel_hash(image)}
        except Exception as exc:
            fail("source.decode", exc, figure=number, path=str(path))
    if set(sources) != FIGURES:
        fail("source.completeness", "Expected decodable sources fig01..fig11", actual=sorted(sources))
    hashes = [s["pixel_sha256"] for s in sources.values()]
    if len(hashes) != len(set(hashes)):
        fail("source.unique", "Source figures do not have unique decoded pixels")

    # Markdown is also the numbered caption reference for downstream artifacts.
    records = []
    try:
        text = (directory / (BASENAME + ".md")).read_text(encoding="utf-8")
        for index, match in enumerate(MD_IMAGE.finditer(text)):
            alt, target = match.groups()
            number = _caption_number(alt)
            record = {"index": index, "figure": number, "alt": alt, "path": target}
            records.append(record)
            if number not in FIGURES:
                fail("markdown.number", "Expected alt 'Figure N: title' with N in 1..11", index=index)
            path_match = re.fullmatch(r"(?:figures/|(\.\./reports/)?)figures/(fig(\d{2})_[^/]+\.png)", target)
            if not path_match:
                fail("markdown.path", "Expected canonical relative path figures/figNN_name.png or ../reports/figures/figNN_name.png", index=index)
                continue
            file_number = int(path_match.group(3))
            if file_number != number:
                fail("markdown.number", "Alt numbering does not match source filename", index=index, figure=number)
            path = directory / target
            if not path.is_file():
                fail("markdown.path", "Image path does not exist", index=index, path=target)
                continue
            try:
                image = _rgb(path.read_bytes())
                identity, detail = _identity(image, sources)
                record.update({"source_figure": identity, **detail})
                if identity != number or identity is None:
                    fail("markdown.identity", "Image pixels do not match numbered figure", index=index, figure=number)
            except Exception as exc:
                fail("markdown.decode", exc, index=index)
    except Exception as exc:
        fail("markdown.read", exc)
    complete("markdown", records)

    records = []
    try:
        parser = _HTMLImages()
        parser.feed((directory / (BASENAME + ".html")).read_text(encoding="utf-8"))
        for index, attrs in enumerate(parser.images):
            number = _caption_number(attrs.get("alt", ""))
            record = {"index": index, "figure": number, "alt": attrs.get("alt")}
            records.append(record)
            if number not in FIGURES:
                fail("html.number", "Image alt must contain its numbered caption", index=index)
            data = re.fullmatch(r"data:image/png;base64,([A-Za-z0-9+/=\s]+)", attrs.get("src", ""))
            if not data:
                fail("html.resource", "Expected embedded PNG data URI; external/missing images rejected", index=index)
                continue
            try:
                raw = base64.b64decode(re.sub(r"\s", "", data.group(1)), validate=True)
                image = _rgb(raw)
                identity, detail = _identity(image, sources)
                record.update({"source_figure": identity, **detail})
                if identity != number or identity is None:
                    fail("html.identity", "Decoded pixels do not match numbered figure", index=index, figure=number)
            except Exception as exc:
                fail("html.resource", exc, index=index)
    except Exception as exc:
        fail("html.read", exc)
    complete("html", records)

    records = []
    try:
        with ZipFile(directory / (BASENAME + ".docx")) as archive:
            document = ET.fromstring(archive.read("word/document.xml"))
            relroot = ET.fromstring(archive.read("word/_rels/document.xml.rels"))
            relationships = {r.get("Id"): r for r in relroot}
            paragraphs = document.findall(".//w:p", NS)
            for pi, paragraph in enumerate(paragraphs):
                drawings = paragraph.findall(".//w:drawing", NS)
                for drawing in drawings:
                    index = len(records)
                    blips = drawing.findall(".//a:blip", NS)
                    # Caption must be adjacent (blank paragraphs allowed), not a
                    # distant mention of the figure elsewhere in the document.
                    nearby = []
                    same = "".join(paragraph.itertext()).strip()
                    if _caption_number(same) is not None:
                        nearby.append(same)
                    for step in (1, -1):
                        for distance in range(1, 4):
                            ni = pi + step * distance
                            if not 0 <= ni < len(paragraphs):
                                break
                            other = paragraphs[ni]
                            if other.findall(".//w:drawing", NS):
                                break
                            text = "".join(t.text or "" for t in other.findall(".//w:t", NS)).strip()
                            if text:
                                if _caption_number(text) is not None:
                                    nearby.append(text)
                                break
                    # Following caption is preferred, matching the renderer.
                    caption = nearby[0] if nearby else ""
                    number = _caption_number(caption)
                    record = {"index": index, "figure": number, "caption": caption}
                    records.append(record)
                    if number not in FIGURES:
                        fail("docx.caption", "Drawing has no adjacent numbered caption", index=index)
                    extents = drawing.findall(".//wp:extent", NS)
                    if not extents or any(int(e.get("cx", "0")) <= 0 or int(e.get("cy", "0")) <= 0 for e in extents):
                        fail("docx.bounds", "Drawing extent must be nonzero", index=index)
                    if len(blips) != 1:
                        fail("docx.relationship", "Expected exactly one a:blip per drawing", index=index)
                        continue
                    rid = blips[0].get("{" + NS["r"] + "}embed")
                    record["relationship_id"] = rid
                    rel = relationships.get(rid)
                    if rel is None or rel.get("TargetMode") == "External" or not rel.get("Type", "").endswith("/image"):
                        fail("docx.relationship", "Missing or invalid internal image relationship", index=index, relationship_id=rid)
                        continue
                    target = rel.get("Target", "")
                    member = posixpath.normpath(target.lstrip("/") if target.startswith("/") else "word/" + target)
                    record["media"] = member
                    if not member.startswith("word/media/") or member not in archive.namelist():
                        fail("docx.media", "Relationship target is not valid embedded media", index=index, media=member)
                        continue
                    try:
                        image = _rgb(archive.read(member))
                        identity, detail = _identity(image, sources)
                        record.update({"source_figure": identity, **detail})
                        if identity != number or identity is None:
                            fail("docx.identity", "Media pixels do not match adjacent numbered caption", index=index, figure=number)
                    except Exception as exc:
                        fail("docx.media", exc, index=index)
    except Exception as exc:
        fail("docx.read", exc)
    complete("docx", records)

    records = []
    try:
        with fitz.open(directory / (BASENAME + ".pdf")) as pdf:
            for page_number, page in enumerate(pdf, 1):
                caption_blocks = []
                for block in page.get_text("blocks"):
                    if len(block) > 6 and block[6] != 0:
                        continue
                    text = block[4].strip()
                    number = _caption_number(text)
                    if number is not None:
                        caption_blocks.append((number, fitz.Rect(block[:4]), text))
                infos = page.get_image_info(xrefs=True)
                infos.sort(key=lambda item: (item["bbox"][1], item["bbox"][0]))
                for info in infos:
                    index = len(records)
                    rect = fitz.Rect(info["bbox"])
                    record = {"index": index, "figure": None, "page": page_number,
                              "rect": list(rect), "xref": info.get("xref", 0)}
                    records.append(record)
                    visible = rect & page.rect
                    if rect.is_empty or rect.is_infinite or visible.is_empty or any(abs(a - b) > 0.5 for a, b in zip(rect, visible)):
                        fail("pdf.bounds", "Displayed image is empty or clipped outside page", index=index, page=page_number)
                    try:
                        if not info.get("xref"):
                            # Inline images have no xref: retrieve their actual
                            # decoded stream from the corresponding image block.
                            blocks = page.get_text("dict")["blocks"]
                            candidates = [b for b in blocks if b.get("type") == 1 and all(abs(a-bb) < 0.1 for a,bb in zip(b["bbox"], rect))]
                            if len(candidates) != 1:
                                raise ValueError("Cannot uniquely resolve displayed inline image")
                            image = _rgb(candidates[0]["image"])
                        else:
                            extracted = pdf.extract_image(info["xref"])
                            image = _rgb(extracted["image"])
                            if extracted.get("smask"):
                                mask = _rgb(pdf.extract_image(extracted["smask"])["image"]).convert("L")
                                white = Image.new("RGB", image.size, "white")
                                white.paste(image, mask=mask)
                                image = white
                        identity, detail = _identity(image, sources, tolerant=True)
                        record.update({"figure": identity, "source_figure": identity, **detail})
                        if identity is None:
                            fail("pdf.identity", "Displayed image does not uniquely match a source figure", index=index, page=page_number)
                        if not _nonblank(image):
                            fail("pdf.nonblank", "Decoded PDF image is blank", index=index, page=page_number)
                        if not visible.is_empty:
                            pix = page.get_pixmap(matrix=fitz.Matrix(0.75, 0.75), clip=visible, alpha=False)
                            if not _nonblank(_rgb(pix.tobytes("png"))):
                                fail("pdf.visible", "Rendered image region is blank", index=index, page=page_number)
                        # Nearest geometrically adjacent caption on the same page.
                        candidates = []
                        for num, box, text in caption_blocks:
                            if min(rect.x1, box.x1) <= max(rect.x0, box.x0):
                                continue
                            gap = max(box.y0 - rect.y1, rect.y0 - box.y1, 0)
                            if gap <= 120:
                                candidates.append((gap, num, text))
                        candidates.sort(key=lambda item: item[0])
                        if not candidates or candidates[0][1] != identity:
                            fail("pdf.caption", "No matching adjacent numbered caption on image page", index=index, page=page_number, figure=identity)
                        else:
                            record["caption"] = candidates[0][2]
                            record["caption_figure"] = candidates[0][1]
                    except Exception as exc:
                        fail("pdf.decode", exc, index=index, page=page_number)
    except Exception as exc:
        fail("pdf.read", exc)
    complete("pdf", records)

    for number in sorted(FIGURES):
        source = sources.get(number)
        evidence = {"source": str(source["path"].relative_to(directory)) if source else None,
                    "pixel_sha256": source["pixel_sha256"] if source else None, "formats": {}}
        for fmt, data in result["formats"].items():
            occurrences = [r for r in data["occurrences"] if r.get("figure") == number]
            relevant = [e for e in result["errors"] if e["check"].startswith(fmt + ".") and
                        (e.get("figure") == number or any(e.get("index") == r["index"] for r in occurrences))]
            evidence["formats"][fmt] = {"count": len(occurrences),
                "embedded": len(occurrences) == 1 and occurrences[0].get("source_figure") == number and not relevant,
                "occurrence_indices": [r["index"] for r in occurrences]}
        pages = [r["page"] for r in records if r.get("figure") == number]
        evidence["pdf_pages"] = pages
        result["pdf_page_mapping"][str(number)] = pages
        result["per_figure"][str(number)] = evidence
    for fmt, data in result["formats"].items():
        data["ok"] = not any(e["check"].startswith(fmt + ".") for e in result["errors"])
    result["ok"] = not result["errors"]
    return result


def _rewrite_zip(path, transform):
    with ZipFile(path) as archive:
        entries = {name: archive.read(name) for name in archive.namelist()}
    transform(entries)
    with ZipFile(path, "w", ZIP_DEFLATED) as archive:
        for name, data in entries.items():
            archive.writestr(name, data)


def run_negative_tests(output_dir, expected_order=DEFAULT_ORDER):
    """Run seven targeted mutations on isolated copies, after a passing baseline."""
    directory = Path(output_dir).resolve()
    baseline = verify(directory, expected_order)
    report = {"ok": False, "baseline_ok": baseline["ok"], "cases": [],
              "fixture_policy": "Only temporary copies are mutated; input artifacts are read-only."}
    if not baseline["ok"]:
        report["error"] = "Negative controls require a passing baseline; no mutations executed."
        return report
    mutations = [("missing_embed", "markdown.count"), ("broken_path", "markdown.path"),
                 ("wrong_number", "markdown.number"), ("missing_docx_rel", "docx.relationship"),
                 ("missing_html_resource", "html.resource"), ("pdf_missing_figure", "pdf.count"),
                 ("wrong_image_mapping", "html.identity")]
    for name, expected in mutations:
        with tempfile.TemporaryDirectory(prefix="report-embedding-negative-") as temporary:
            root = Path(temporary)
            (root / "figures").mkdir()
            for source in (directory / "figures").glob("*.png"):
                shutil.copy2(source, root / "figures" / source.name)
            for suffix in ("md", "html", "docx", "pdf"):
                shutil.copy2(directory / f"{BASENAME}.{suffix}", root / f"{BASENAME}.{suffix}")
            if name in {"missing_embed", "broken_path", "wrong_number"}:
                path = root / (BASENAME + ".md")
                text = path.read_text(encoding="utf-8")
                match = MD_IMAGE.search(text)
                if name == "missing_embed":
                    replacement = ""
                elif name == "broken_path":
                    replacement = f"![{match.group(1)}](figures/fig11_missing.png)"
                else:
                    replacement = match.group(0).replace(match.group(1), re.sub(r"Figure\s+\d+", "Figure 99", match.group(1), count=1))
                path.write_text(text[:match.start()] + replacement + text[match.end():], encoding="utf-8")
            elif name == "missing_docx_rel":
                def remove_rel(entries):
                    doc = ET.fromstring(entries["word/document.xml"])
                    rid = doc.find(".//w:drawing//a:blip", NS).get("{" + NS["r"] + "}embed")
                    rels = ET.fromstring(entries["word/_rels/document.xml.rels"])
                    for rel in list(rels):
                        if rel.get("Id") == rid:
                            rels.remove(rel)
                    entries["word/_rels/document.xml.rels"] = ET.tostring(rels)
                _rewrite_zip(root / (BASENAME + ".docx"), remove_rel)
            elif name in {"missing_html_resource", "wrong_image_mapping"}:
                path = root / (BASENAME + ".html")
                text = path.read_text(encoding="utf-8")
                images = list(re.finditer(r"<img\b[^>]*>", text, flags=re.I))
                src = re.compile(r'''\bsrc\s*=\s*(["'])(.*?)\1''', re.S | re.I)
                first = images[0]
                replacement = "" if name == "missing_html_resource" else src.search(images[1].group()).group(2)
                tag = src.sub(lambda match: 'src="' + replacement + '"', first.group(), count=1)
                path.write_text(text[:first.start()] + tag + text[first.end():], encoding="utf-8")
            elif name == "pdf_missing_figure":
                path = root / (BASENAME + ".pdf")
                with fitz.open(path) as pdf:
                    for page in pdf:
                        info = page.get_image_info(xrefs=True)
                        if info:
                            page.add_redact_annot(fitz.Rect(info[0]["bbox"]))
                            page.apply_redactions(images=1)  # remove overlapping image
                            break
                    data = pdf.tobytes(garbage=4, deflate=True)
                path.write_bytes(data)
            outcome = verify(root, expected_order)
            checks = sorted({e["check"] for e in outcome["errors"]})
            report["cases"].append({"name": name, "expected_check": expected,
                                     "detected_checks": checks, "mutant_ok": outcome["ok"],
                                     "ok": not outcome["ok"] and expected in checks})
    report["ok"] = len(report["cases"]) == len(mutations) and all(c["ok"] for c in report["cases"])
    return report


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--directory", type=Path, default=Path("reports"))
    parser.add_argument("--negative-tests", action="store_true")
    parser.add_argument("--expected-order", default=",".join(map(str, DEFAULT_ORDER)),
                        help="Comma-separated permutation of 1..11; default follows the report narrative")
    args = parser.parse_args(argv)
    try:
        order = tuple(int(n) for n in args.expected_order.split(","))
        result = verify(args.directory, order)
        if args.negative_tests:
            result["negative_tests"] = run_negative_tests(args.directory, order)
            result["ok"] = result["ok"] and result["negative_tests"]["ok"]
    except (ValueError, OSError) as exc:
        result = {"ok": False, "errors": [{"check": "configuration", "message": str(exc)}]}
    print(json.dumps(result, indent=2))
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
