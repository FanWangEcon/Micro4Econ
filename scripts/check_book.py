"""Check the rendered book's references and index."""

from collections import Counter
from html.parser import HTMLParser
from pathlib import Path
import re
import shutil
import subprocess
import sys
from urllib.parse import unquote, urlsplit


ROOT = Path(__file__).resolve().parent.parent
BOOK = ROOT / "_book"


class Page(HTMLParser):
    def __init__(self, path):
        super().__init__(convert_charrefs=True)
        self.ids = Counter()
        self.links = []
        self.assets = []
        self.feed(path.read_text(encoding="utf-8"))

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if "id" in attrs:
            self.ids[attrs["id"]] += 1
        if tag == "a" and "href" in attrs:
            self.links.append(attrs["href"])
        if tag == "script" and "src" in attrs:
            self.assets.append(attrs["src"])
        if tag == "link" and "stylesheet" in attrs.get("rel", "").split() and "href" in attrs:
            self.assets.append(attrs["href"])


def labor_demand_page_matches(text, page_number):
    return any(
        re.search(r"(?im)^\s*1\.1\s+labor demand examples\s*$", page)
        and re.search(rf"(?m)^[ \t]*(?:.*\S[ \t]{{2,}})?{page_number}[ \t]*$", page)
        for page in text.split("\f")
    )


def check():
    errors = []
    manifest_path = BOOK / "manifest.json"
    if not manifest_path.is_file():
        errors.append("Standalone site manifest was not generated.")
    else:
        import json

        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        entries = manifest.get("entries", [])
        if len(entries) < 30:
            errors.append(f"Only {len(entries)} standalone lecture subsections were generated.")
        for entry in entries:
            for field in ("html", "pdf", "qmd"):
                relative = entry.get(field, "").lstrip("/")
                if not (BOOK / relative).is_file():
                    errors.append(f"Missing standalone {field.upper()}: {relative}")
            html_page = BOOK / entry["html"].lstrip("/")
            if html_page.is_file():
                html_text = html_page.read_text(encoding="utf-8")
                for required in ("Micro4Econ", "Author: Fan Wang", "HTML", "PDF", "QMD", "Date:"):
                    if required not in html_text:
                        errors.append(f"Standalone HTML metadata is missing {required}: {entry['html']}")
                for asset in Page(html_page).assets:
                    target = urlsplit(asset)
                    if not target.scheme and not target.netloc:
                        asset_path = (html_page.parent / unquote(target.path)).resolve()
                        if not asset_path.is_relative_to(BOOK.resolve()) or not asset_path.is_file():
                            errors.append(f"Missing standalone HTML asset in {entry['html']}: {asset}")
            qmd_page = BOOK / entry["qmd"].lstrip("/")
            if qmd_page.is_file():
                qmd_text = qmd_page.read_text(encoding="utf-8")
                for required in ("Fan Wang", "Main Micro4Econ site", "[HTML]", "[PDF]", "[QMD]", "date:"):
                    if required not in qmd_text:
                        errors.append(f"Standalone QMD metadata is missing {required}: {entry['qmd']}")
        if not (BOOK / "index.html").is_file():
            errors.append("Complete Quarto HTML book index.html is missing.")
        if not (BOOK / "standalone-index.html").is_file():
            errors.append("Standalone subsection links page is missing.")

    index = Page(BOOK / "book-index.html")
    links = [link for link in index.links if "#concept-index-" in link]
    pages = {}
    chapters = set()
    if len(links) < 40:
        errors.append(f"Only {len(links)} concept-index links were generated.")
    for link in links:
        target = urlsplit(link)
        path = (BOOK / unquote(target.path)).resolve()
        if not path.is_relative_to(BOOK.resolve()) or not path.is_file():
            errors.append(f"Missing index destination: {link}")
            continue
        chapters.add(path.parent.name)
        if path not in pages:
            pages[path] = Page(path)
        count = pages[path].ids[unquote(target.fragment)]
        if count != 1:
            errors.append(f"Index target occurs {count} times: {link}")
    if len(chapters) != 14:
        errors.append(f"Index covers {len(chapters)} chapters rather than 14.")

    for path in BOOK.rglob("*.html"):
        page = pages.setdefault(path.resolve(), Page(path))
        for link in page.links:
            target = urlsplit(link)
            if target.scheme or target.netloc or target.path.startswith("/"):
                continue
            destination = (path.parent / unquote(target.path)).resolve() if target.path else path.resolve()
            if destination.is_dir():
                destination = destination / "index.html"
            if not destination.is_relative_to(BOOK.resolve()) or not destination.is_file():
                errors.append(f"Missing link destination in {path.relative_to(BOOK)}: {link}")
            elif target.fragment and destination.suffix == ".html":
                if destination not in pages:
                    pages[destination] = Page(destination)
                if pages[destination].ids[unquote(target.fragment)] == 0:
                    errors.append(f"Missing link target in {path.relative_to(BOOK)}: {link}")

    references = Page(BOOK / "references.html")
    bib = (ROOT / "references.bib").read_text(encoding="utf-8")
    keys = re.findall(r"(?m)^@\w+\s*\{\s*([^,\s]+)", bib)
    if not keys:
        errors.append("No bibliography entries found.")
    for key in keys:
        if references.ids[f"ref-{key}"] != 1:
            errors.append(f"Missing or duplicated bibliography entry: {key}")

    pdfs = list(BOOK.glob("*.pdf"))
    if len(pdfs) != 1:
        errors.append(f"Expected one book PDF, found {len(pdfs)}.")
    else:
        if shutil.which("pdftotext"):
            command = ["pdftotext", "-layout", str(pdfs[0]), "-"]
        elif shutil.which("mutool"):
            command = ["mutool", "draw", "-F", "txt", "-o", "-", str(pdfs[0])]
        else:
            raise OSError("Install pdftotext or mutool to check the PDF index.")
        result = subprocess.run(
            command,
            check=True,
            capture_output=True,
            text=True,
        )
        text = result.stdout
        headings = list(re.finditer(r"(?m)^\s*Index\s*$", text))
        if not headings:
            errors.append("PDF index heading not found.")
        else:
            index_text = text[headings[0].start():]
            for term in ("Adverse selection", "Labor demand", "Walrasian equilibrium"):
                if not re.search(re.escape(term) + r"\s*,?\s*\d+", index_text):
                    errors.append(f"PDF index is missing page references for {term}.")
            labor = re.search(r"Labor demand\s*,?\s*(\d+)", index_text)
            if labor:
                page_number = labor.group(1)
                if not labor_demand_page_matches(text, page_number):
                    errors.append("PDF index page for Labor demand does not match the section.")

    if errors:
        raise ValueError("\n".join(errors))
    print(f"Checked {len(links)} index links across {len(chapters)} chapters and {len(keys)} references.")


if __name__ == "__main__":
    try:
        check()
    except (OSError, ValueError, subprocess.CalledProcessError) as error:
        print(f"Book check failed: {error}", file=sys.stderr)
        sys.exit(1)
