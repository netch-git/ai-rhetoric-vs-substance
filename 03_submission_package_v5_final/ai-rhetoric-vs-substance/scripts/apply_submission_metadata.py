#!/usr/bin/env python3
"""
scripts/apply_submission_metadata.py — Stdlib-only pre-submission metadata injector.

Replaces submission placeholders across:
  - manuscript/manuscript_scientometrics.tex
  - manuscript/manuscript_scientometrics.docx (paragraph-safe XML run handling)
  - manuscript/cover_letter_scientometrics.md
  - CITATION.cff

No third-party dependencies required (uses Python stdlib only).
"""

from __future__ import annotations

import argparse
import re
import shutil
import sys
import tempfile
import xml.etree.ElementTree as ET
import xml.sax.saxutils as saxutils
import zipfile
from pathlib import Path
from typing import Dict, List, Tuple

REPO_ROOT = Path(__file__).resolve().parents[1]
W_NS = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
XML_SPACE = "{http://www.w3.org/XML/1998/namespace}space"


def build_replacements(email: str, orcid: str, repo_url: str, preprint_doi: str) -> List[Tuple[str, str]]:
    orcid_url = orcid if orcid.startswith("http") else f"https://orcid.org/{orcid}"
    return [
        ("{{AUTHOR_EMAIL}}", email),
        ("{{AUTHOR_ORCID}}", orcid_url),
        ("{{REPO_URL}}", repo_url),
        ("{{PREPRINT_DOI}}", preprint_doi),
        ("[replace-with-personal-email@example.com]", email),
        ("[register at https://orcid.org/ before submission]", orcid_url),
        ("[Register free at https://orcid.org/ before submission]", orcid_url),
        ("[GitHub / Zenodo URL to be inserted upon preprint release]", repo_url),
        ("[GitHub / Zenodo DOI — insert prior to submission]", repo_url),
        ("[OSF Preprints / SSRN — insert DOI prior to submission]", preprint_doi),
    ]


def replace_in_text(text: str, pairs: List[Tuple[str, str]]) -> Tuple[str, int]:
    count = 0
    for old, new in pairs:
        if old != new and old in text:
            n = text.count(old)
            text = text.replace(old, new)
            count += n
    return text, count


def patch_text_file(path: Path, pairs: List[Tuple[str, str]], dry_run: bool = False) -> int:
    if not path.exists():
        return 0
    orig = path.read_text(encoding="utf-8")
    updated, count = replace_in_text(orig, pairs)
    # Remove LaTeX reminder comment if present
    if path.suffix == ".tex":
        cleaned = re.sub(
            r"% NOTE: Use a non-employer personal email and register a free ORCID iD.*\n?",
            "",
            updated,
        )
        if cleaned != updated:
            updated = cleaned
            count += 1
    if count and not dry_run:
        path.write_text(updated, encoding="utf-8")
    return count


def _register_xml_namespaces(xml_str: str) -> None:
    doc_open = re.search(r"<w:document\b[^>]*>", xml_str)
    if doc_open:
        for prefix, uri in re.findall(r'xmlns:([A-Za-z0-9_-]+)=["\']([^"\']+)["\']', doc_open.group(0)):
            ET.register_namespace(prefix, uri)
    else:
        ET.register_namespace("w", W_NS)


def _iter_non_br_t_spans(p_el: ET.Element) -> List[List[ET.Element]]:
    spans: List[List[ET.Element]] = []
    current: List[ET.Element] = []
    t_tag = f"{{{W_NS}}}t"
    br_tag = f"{{{W_NS}}}br"
    for elem in p_el.iter():
        if elem.tag == br_tag:
            if current:
                spans.append(current)
                current = []
        elif elem.tag == t_tag:
            current.append(elem)
    if current:
        spans.append(current)
    return spans


def patch_docx_file(path: Path, pairs: List[Tuple[str, str]], dry_run: bool = False) -> int:
    """Safely replace placeholders while preserving <w:br /> breaks and XML namespaces."""
    if not path.exists():
        return 0
    total_hits = 0

    with zipfile.ZipFile(path, "r") as zin:
        doc_xml_bytes = zin.read("word/document.xml")
        doc_xml_str = doc_xml_bytes.decode("utf-8")

        t_pattern = re.compile(r"(<w:t(?:\s+[^>]*?)?(?<!/)>)([^<]*)(</w:t>)")

        def _replace_single_t(match: re.Match[str]) -> str:
            nonlocal total_hits
            open_tag, inner_xml, close_tag = match.groups()
            inner_text = saxutils.unescape(inner_xml)
            new_text, hits = replace_in_text(inner_text, pairs)
            if not hits:
                return match.group(0)
            total_hits += hits
            if (new_text[:1].isspace() or new_text[-1:].isspace()) and "xml:space=" not in open_tag:
                open_tag = open_tag[:-1] + ' xml:space="preserve">'
            return f"{open_tag}{saxutils.escape(new_text)}{close_tag}"

        updated_xml_str = t_pattern.sub(_replace_single_t, doc_xml_str)
        new_doc_xml: bytes = updated_xml_str.encode("utf-8")

        # Fallback for split XML runs only if placeholders remain across multiple <w:t> elements
        root = ET.fromstring(new_doc_xml)
        has_split_placeholder = False
        for p_el in root.iter(f"{{{W_NS}}}p"):
            for span in _iter_non_br_t_spans(p_el):
                span_text = "".join(t.text or "" for t in span)
                _, hits = replace_in_text(span_text, pairs)
                if hits:
                    has_split_placeholder = True
                    break
            if has_split_placeholder:
                break

        if has_split_placeholder:
            _register_xml_namespaces(updated_xml_str)
            root = ET.fromstring(new_doc_xml)
            for p_el in root.iter(f"{{{W_NS}}}p"):
                for span in _iter_non_br_t_spans(p_el):
                    full_text = "".join(t.text or "" for t in span)
                    new_text, hits = replace_in_text(full_text, pairs)
                    if hits:
                        total_hits += hits
                        span[0].text = new_text
                        span[0].set(XML_SPACE, "preserve")
                        for t_extra in span[1:]:
                            t_extra.text = ""
            new_doc_xml = ET.tostring(root, encoding="utf-8", xml_declaration=True)
            ET.fromstring(new_doc_xml)

        if total_hits and not dry_run:
            with tempfile.NamedTemporaryFile(delete=False, suffix=".docx") as tmp:
                tmp_path = Path(tmp.name)
            with zipfile.ZipFile(tmp_path, "w", compression=zipfile.ZIP_DEFLATED) as zout:
                for item in zin.infolist():
                    if item.filename == "word/document.xml":
                        zout.writestr(item, new_doc_xml)
                    else:
                        zout.writestr(item, zin.read(item.filename))
            shutil.move(str(tmp_path), str(path))

    return total_hits


def patch_citation_cff(path: Path, orcid: str, repo_url: str, dry_run: bool = False) -> int:
    if not path.exists():
        return 0
    orcid_url = orcid if orcid.startswith("http") else f"https://orcid.org/{orcid}"
    lines = path.read_text(encoding="utf-8").splitlines()
    changed = 0

    if not any("orcid:" in ln for ln in lines):
        out = []
        for ln in lines:
            out.append(ln)
            if 'affiliation: "Independent Researcher, Japan"' in ln:
                out.append(f'    orcid: "{orcid_url}"')
                changed += 1
        lines = out

    if not any(ln.startswith("repository-code:") for ln in lines):
        lines.append(f'repository-code: "{repo_url}"')
        changed += 1

    if changed and not dry_run:
        path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return changed


def parse_args(argv: List[str] | None = None) -> argparse.Namespace:
    p = argparse.ArgumentParser(description="Inject personal email, ORCID, repo URL, and preprint DOI before submission.")
    p.add_argument("--email", required=True, help="Personal (non-employer) corresponding email address.")
    p.add_argument("--orcid", required=True, help="ORCID iD (e.g., 0000-0000-0000-0000 or full URL).")
    p.add_argument("--repo-url", required=True, help="Public GitHub or Zenodo repository URL/DOI.")
    p.add_argument("--preprint-doi", required=True, help="Preprint DOI/URL (or 'not yet posted' if submitting directly).")
    p.add_argument("--repo-root", type=Path, default=REPO_ROOT, help="Path to repository root.")
    p.add_argument("--dry-run", action="store_true", help="Report replacement counts without modifying files.")
    return p.parse_args(argv)


def main(argv: List[str] | None = None) -> int:
    args = parse_args(argv)
    pairs = build_replacements(args.email, args.orcid, args.repo_url, args.preprint_doi)
    root: Path = args.repo_root

    tex_n = patch_text_file(root / "manuscript" / "manuscript_scientometrics.tex", pairs, args.dry_run)
    cov_n = patch_text_file(root / "manuscript" / "cover_letter_scientometrics.md", pairs, args.dry_run)
    doc_n = patch_docx_file(root / "manuscript" / "manuscript_scientometrics.docx", pairs, args.dry_run)
    cff_n = patch_citation_cff(root / "CITATION.cff", args.orcid, args.repo_url, args.dry_run)

    mode = "DRY-RUN" if args.dry_run else "APPLIED"
    print(f"[{mode}] Replacements -> .tex: {tex_n}, cover_letter: {cov_n}, .docx: {doc_n}, CITATION.cff: {cff_n}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
