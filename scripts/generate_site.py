"""Generate an indexed GitHub Pages homepage and standalone lecture outputs."""

from __future__ import annotations

import html
import json
import posixpath
import re
import shutil
import subprocess
import tempfile
from datetime import date
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import quote

try:
    import yaml
except ImportError:
    yaml = None


ROOT = Path(__file__).resolve().parent.parent
BOOK = ROOT / "_book"
SITE_URL = "https://fanwangecon.github.io/Micro4Econ/"
REPOSITORY_URL = "https://github.com/FanWangEcon/Micro4Econ"
BOOK_TITLE = "Production, Preferences, and Equilibrium: Theory and Applications"
BOOK_PDF = "Production-Preferences-and-Equilibrium-Theory-and-Applications.pdf"


def strip_quotes(value: str) -> str:
    value = value.strip()
    if len(value) >= 2 and value[0] == value[-1] and value[0] in "\"'":
        return value[1:-1]
    return value


def parse_quarto_chapters() -> list[dict]:
    overviews = []
    if yaml is not None:
        config = yaml.safe_load((ROOT / "_quarto.yml").read_text(encoding="utf-8"))
        for item in config.get("book", {}).get("chapters", []):
            if isinstance(item, dict) and "part" in item:
                part = item["part"]
                for chapter in item.get("chapters", []):
                    if isinstance(chapter, str) and Path(chapter).name == "overview.qmd":
                        overviews.append((part, chapter))
    else:
        text = (ROOT / "_quarto.yml").read_text(encoding="utf-8")
        current_part = "Book"
        for raw_line in text.splitlines():
            stripped = raw_line.strip()
            if stripped.startswith("- part:"):
                current_part = strip_quotes(stripped.split(":", 1)[1])
            elif stripped.startswith("- ") and stripped.endswith("/overview.qmd"):
                overviews.append((current_part, strip_quotes(stripped[2:])))

    chapters = []
    extras = []
    part_number = 0
    previous_part = None
    for chapter_number, (part, overview_path) in enumerate(overviews, 1):
        if part != previous_part:
            part_number += 1
            previous_part = part
        overview = ROOT / overview_path
        text = re.sub(r"<!--.*?-->", "", overview.read_text(encoding="utf-8"), flags=re.DOTALL)
        includes = re.findall(r"^\s*\{\{<\s*include\s+([^\s>]+)\s*>\}\}", text, re.MULTILINE)
        included_sources = set()
        for section_number, name in enumerate(includes, 1):
            source = overview.parent / name
            if not source.is_file():
                raise FileNotFoundError(f"Missing included section: {source}")
            included_sources.add(source.resolve())
            chapters.append({
                "part": part,
                "part_number": part_number,
                "chapter_number": chapter_number,
                "chapter_title": extract_title(overview),
                "section_number": f"{chapter_number}.{section_number}",
                "path": source.relative_to(ROOT).as_posix(),
                "title": extract_title(source),
                "summary": extract_summary(source),
                "source": source,
            })
        for source in sorted(overview.parent.glob("*.qmd")):
            if source != overview and source.resolve() not in included_sources:
                extras.append({
                    "part": part,
                    "path": source.relative_to(ROOT).as_posix(),
                    "title": extract_title(source),
                    "summary": extract_summary(source),
                    "source": source,
                })
    if not chapters:
        raise ValueError("No sections found in the configured book chapters.")
    chapters.extend(extras)
    return chapters


def extract_title(source: Path) -> str:
    text = source.read_text(encoding="utf-8")
    in_fence = False
    for line in text.splitlines():
        line = line.strip()
        if line.startswith("```"):
            in_fence = not in_fence
            continue
        if in_fence:
            continue
        match = re.match(r"^#{1,2}\s+(.+?)\s*$", line)
        if match:
            return re.sub(r"\s*\{[^}]*\}\s*$", "", match.group(1)).strip()
    return source.stem


def extract_summary(source: Path) -> str:
    topics = []
    in_fence = False
    title_depth = None
    for line in source.read_text(encoding="utf-8").splitlines():
        if line.strip().startswith("```"):
            in_fence = not in_fence
        elif not in_fence:
            match = re.match(r"^(#{1,6})\s+(.+?)\s*$", line)
            if match and title_depth is None:
                title_depth = len(match.group(1))
            elif match and len(match.group(1)) == title_depth + 1:
                topic = re.sub(r"\s*\{[^}]*\}\s*$", "", match.group(2))
                if "$" not in topic and "\\" not in topic:
                    topics.append(topic.rstrip("."))
            if len(topics) == 3:
                break
    return "Topics include " + "; ".join(topics) + "." if topics else ""


def prepare_standalone_project() -> Path:
    temp_dir = Path(tempfile.mkdtemp(prefix="micro4econ-site-"))
    for source in ROOT.rglob("*.qmd"):
        destination = temp_dir / source.relative_to(ROOT)
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source, destination)
    for image_dir in ROOT.rglob("_img"):
        if image_dir.is_dir():
            destination = temp_dir / image_dir.relative_to(ROOT)
            if not destination.exists():
                shutil.copytree(image_dir, destination)
    for name in ("references.bib", "book-index.lua"):
        source = ROOT / name
        if source.is_file():
            shutil.copy2(source, temp_dir / name)

    (temp_dir / "_quarto.yml").write_text(
        r"""project:
  type: default
execute:
  enabled: false
bibliography: references.bib
format:
  html:
    theme: cosmo
    toc: true
    toc-depth: 3
    number-sections: true
  pdf:
    documentclass: scrreprt
    pdf-engine: lualatex
    number-sections: true
    include-in-header:
      text: |
        \usepackage{amsmath}
        \usepackage{amssymb}
        \usepackage{tikz}
        \usetikzlibrary{positioning}
        \DeclareMathOperator*{\argmax}{arg\,max}
        \DeclareMathOperator*{\argmin}{arg\,min}
""",
        encoding="utf-8",
    )
    return temp_dir


def run_quarto_render(source: Path, output_format: str, output_name: str) -> None:
    command = [
        shutil.which("quarto") or "quarto",
        "render",
        str(source),
        "--to",
        output_format,
        "--output",
        output_name,
    ]
    result = subprocess.run(command, cwd=source.parent, capture_output=True, text=True)
    if result.returncode != 0:
        raise RuntimeError(
            f"Quarto standalone render failed for {source.name}\n"
            f"{result.stdout}\n{result.stderr}"
        )


class SectionAnchors(HTMLParser):
    def __init__(self):
        super().__init__()
        self.anchors = {}

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "section" and attrs.get("data-number") and attrs.get("id"):
            self.anchors[attrs["data-number"]] = attrs["id"]


def render_standalone_outputs(chapters: list[dict], temp_project: Path) -> list[dict]:
    output_root = BOOK / "htmlpdfq"
    output_root.mkdir(parents=True, exist_ok=True)
    manifest_entries = []
    section_anchors = {}

    for chapter in chapters:
        source_relative = Path(chapter["path"])
        temp_source = temp_project / source_relative
        target_dir = output_root / source_relative.parent
        target_dir.mkdir(parents=True, exist_ok=True)
        base_name = source_relative.stem
        html_name = f"{base_name}.html"
        pdf_name = f"{base_name}.pdf"
        chapter_folder = source_relative.parent.as_posix()
        section_url = f"{SITE_URL}{chapter_folder}/overview.html"
        section_number = chapter.get("section_number")
        if section_number:
            if chapter_folder not in section_anchors:
                page = BOOK / chapter_folder / "overview.html"
                parser = SectionAnchors()
                parser.feed(page.read_text(encoding="utf-8"))
                section_anchors[chapter_folder] = parser.anchors
            anchor = section_anchors[chapter_folder].get(section_number)
            if not anchor:
                raise ValueError(f"Missing book section {section_number} in {chapter_folder}")
            section_url += f"#{quote(anchor)}"
        html_url = f"{SITE_URL}htmlpdfq/{chapter_folder}/{html_name}"
        pdf_url = f"{SITE_URL}htmlpdfq/{chapter_folder}/{pdf_name}"
        qmd_url = f"{SITE_URL}htmlpdfq/{chapter_folder}/{base_name}.qmd"
        author_url = "https://fanwangecon.github.io/"
        publish_date = date.today().isoformat()
        title = extract_title(chapter["source"])
        publication_banner = (
            f"**Part of [{BOOK_TITLE}]({SITE_URL}).**  \n"
            f"[Main Micro4Econ site]({SITE_URL}) | "
            f"[View this section in the book]({section_url}) | "
            f"[Author: Fan Wang]({author_url})  \n"
            f"Date: {publish_date} | "
            f"[HTML]({html_url}) | [PDF]({pdf_url}) | [QMD]({qmd_url})\n\n"
        )

        temp_text = temp_source.read_text(encoding="utf-8")
        if not temp_text.startswith("---"):
            standalone_header = r"""---
title: "__TITLE__"
author:
  - name: "Fan Wang"
    affiliation: "Department of Economics, University of Houston"
    url: "__AUTHOR_URL__"
date: "__DATE__"
execute:
  enabled: false
format:
  html:
    toc: true
  pdf:
    documentclass: scrartcl
    classoption: [DIV=11]
    include-in-header:
      text: |
        \usepackage{amsmath}
        \usepackage{amssymb}
        \usepackage{tikz}
        \usetikzlibrary{positioning}
        \DeclareMathOperator*{\argmax}{arg\,max}
        \DeclareMathOperator*{\argmin}{arg\,min}
---

"""
            standalone_header = (
                standalone_header.replace("__TITLE__", title)
                .replace("__AUTHOR_URL__", author_url)
                .replace("__DATE__", publish_date)
            )
            temp_source.write_text(standalone_header + publication_banner + temp_text, encoding="utf-8")
        else:
            match = re.match(r"\A---\s*\n.*?\n---\s*\n", temp_text, re.DOTALL)
            if not match:
                raise ValueError(f"Invalid front matter in {source_relative}")
            temp_source.write_text(temp_text[:match.end()] + "\n" + publication_banner + temp_text[match.end():], encoding="utf-8")

        run_quarto_render(temp_source, "html", html_name)
        run_quarto_render(temp_source, "pdf", pdf_name)

        generated_html = temp_source.parent / html_name
        generated_pdf = temp_source.parent / pdf_name
        if not generated_html.is_file():
            raise RuntimeError(f"Quarto did not generate standalone HTML: {generated_html}")
        if not generated_pdf.is_file():
            raise RuntimeError(f"Quarto did not generate standalone PDF: {generated_pdf}")

        standalone_html = generated_html.read_text(encoding="utf-8")
        standalone_html = standalone_html.replace(
            "../producer_curvature/overview.html",
            "../../producer_curvature/overview.html",
        )
        standalone_html = re.sub(
            r'(<div class="quarto-alternate-formats".*?<a href=")'
            + re.escape(html_name) + r'(")',
            lambda match: match.group(1) + pdf_name + match.group(2),
            standalone_html,
            count=1,
            flags=re.DOTALL,
        )
        (target_dir / html_name).write_text(standalone_html, encoding="utf-8")
        generated_assets = temp_source.parent / f"{base_name}_files"
        if not generated_assets.is_dir():
            raise RuntimeError(f"Quarto did not generate HTML assets: {generated_assets}")
        shutil.copytree(generated_assets, target_dir / generated_assets.name, dirs_exist_ok=True)
        shutil.copy2(generated_pdf, target_dir / pdf_name)

        source_qmd = target_dir / f"{base_name}.qmd"
        source_text = chapter["source"].read_text(encoding="utf-8")
        qmd_header = rf"""---
title: "{title}"
author:
  - name: "Fan Wang"
    affiliation: "Department of Economics, University of Houston"
    url: "{author_url}"
date: "{publish_date}"
---

"""
        if source_text.startswith("---"):
            source_qmd.write_text(temp_source.read_text(encoding="utf-8"), encoding="utf-8")
        else:
            source_qmd.write_text(qmd_header + publication_banner + source_text, encoding="utf-8")

        source_image_dir = chapter["source"].parent / "_img"
        if source_image_dir.is_dir():
            target_image_dir = target_dir / "_img"
            if not target_image_dir.exists():
                shutil.copytree(source_image_dir, target_image_dir)

        relative_output = source_relative.parent / base_name
        manifest_entries.append(
            {
                "part": chapter["part"],
                "title": chapter["title"],
                "part_number": chapter.get("part_number"),
                "chapter_number": chapter.get("chapter_number"),
                "chapter_title": chapter.get("chapter_title"),
                "section_number": chapter.get("section_number"),
                "summary": chapter["summary"],
                "path": str(relative_output).replace("\\", "/"),
                "html": f"/htmlpdfq/{source_relative.parent.as_posix()}/{html_name}",
                "pdf": f"/htmlpdfq/{source_relative.parent.as_posix()}/{pdf_name}",
                "qmd": f"/htmlpdfq/{source_relative.parent.as_posix()}/{base_name}.qmd",
                "source": f"{REPOSITORY_URL}/blob/main/{quote(chapter['path'])}",
            }
        )
    return manifest_entries


def write_homepage(entries: list[dict]) -> None:
    sections = []
    previous_part = None
    previous_chapter = None
    for entry in entries:
        part = entry["part_number"]
        chapter = entry["chapter_number"]
        if part is None:
            if previous_part != "extras":
                sections.append("<h2>Additional notes not in the book</h2>")
                previous_part = "extras"
        else:
            if part != previous_part:
                roman = ("I", "II", "III", "IV", "V", "VI", "VII", "VIII", "IX", "X")
                if part > len(roman):
                    raise ValueError(f"Unsupported book part number: {part}")
                sections.append(f"<h2>Part {roman[part - 1]}: {html.escape(entry['part'])}</h2>")
                previous_part = part
                previous_chapter = None
            if chapter != previous_chapter:
                sections.append(
                    f"<h3>{chapter} {html.escape(entry['chapter_title'])}</h3>"
                )
                previous_chapter = chapter
        number = f"{entry['section_number']} " if entry["section_number"] else ""
        summary = (
            f'<p class="summary">{html.escape(entry["summary"])}</p>'
            if entry["summary"] else ""
        )
        sections.append(
            f"""<div class="lesson">
      <a class="lesson-title" href="./{html.escape(entry['html'].lstrip('/'))}">{html.escape(number + entry['title'])}</a>:
      <span class="formats"><a href="./{html.escape(entry['qmd'].lstrip('/'))}">qmd</a>
      | <a href="./{html.escape(entry['pdf'].lstrip('/'))}">pdf</a>
      | <a href="./{html.escape(entry['html'].lstrip('/'))}">html</a></span>
      {summary}
    </div>"""
        )

    links_page = f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Lecture Subsections - {html.escape(BOOK_TITLE)}</title>
  <meta name="description" content="Standalone HTML, PDF, and QMD links for microeconomic theory lecture subsections.">
  <link rel="canonical" href="{SITE_URL}standalone-index.html">
  <style>
    body {{ max-width: 980px; margin: 0 auto; padding: 2rem 1.25rem; color: #222; font-family: Georgia, "Times New Roman", serif; line-height: 1.55; }}
    h1, h2 {{ font-family: system-ui, sans-serif; line-height: 1.2; }}
    h1 {{ margin-bottom: .35rem; }}
    .subtitle {{ color: #555; font-size: 1.1rem; margin-top: 0; }}
    .book-links {{ border: 1px solid #ddd; border-radius: 8px; padding: 1rem 1.25rem; background: #f8f8f8; }}
    section {{ margin-top: 1.8rem; }}
    li {{ margin: .35rem 0; }}
    a {{ color: #005b96; }}
    .lesson-title {{ font-weight: 600; }}
    .formats {{ white-space: nowrap; color: #555; font-family: system-ui, sans-serif; font-size: .9rem; }}
    .lesson {{ margin: .65rem 0 1rem 1rem; }}
    .summary {{ margin: .15rem 0 0 1.25rem; color: #444; }}
  </style>
</head>
<body>
  <main>
    <p><a href="./index.html">&larr; Return to the complete HTML book</a></p>
    <h1>Lecture Subsections</h1>
    <p class="subtitle">Standalone HTML, PDF, and QMD files</p>
    <div class="book-links">
      <strong>Complete book:</strong>
      <a href="./index.html">HTML book</a>
      |
      <a href="./{BOOK_PDF}">PDF book</a>
      |
      <a href="{REPOSITORY_URL}">GitHub repository</a>
    </div>
    <h2>Lecture subsections</h2>
    {"".join(sections)}
  </main>
</body>
</html>
"""
    (BOOK / "standalone-index.html").write_text(links_page, encoding="utf-8")
    (BOOK / "manifest.json").write_text(
        json.dumps({"site": SITE_URL, "entries": entries}, indent=2),
        encoding="utf-8",
    )


def inject_book_navigation(entries: list[dict]) -> None:
    nav_css = """
<style>
.micro4econ-format-nav { max-width: 980px; margin: 1rem auto 0; padding: .65rem 1rem; border: 1px solid #ddd; border-radius: 6px; background: #f8f8f8; font-family: system-ui, sans-serif; }
.micro4econ-format-nav a { margin-right: .55rem; }
.micro4econ-section-nav { margin: 1rem 0 1.25rem; padding: .75rem 1rem; border-left: 4px solid #005b96; background: #f8f8f8; }
.micro4econ-section-nav ul { margin: .35rem 0 0; padding-left: 1.25rem; }
</style>
"""
    root_index = BOOK / "index.html"
    if root_index.is_file():
        text = root_index.read_text(encoding="utf-8")
        banner = (
            nav_css
            + '<nav class="micro4econ-format-nav" aria-label="Publication formats">'
            + '<strong>Micro4Econ:</strong> '
            + '<a href="./standalone-index.html">Section-specific HTML/PDF/QMD pages</a>'
            + f'<a href="./{BOOK_PDF}">Download the complete PDF</a>'
            + "</nav>"
        )
        if "micro4econ-format-nav" not in text:
            text = re.sub(r"(<body[^>]*>)", r"\1" + banner, text, count=1)
            root_index.write_text(text, encoding="utf-8")

    by_folder = {}
    for entry in entries:
        folder = str(Path(entry["path"]).parent).replace("\\", "/")
        by_folder.setdefault(folder, []).append(entry)

    for folder, folder_entries in by_folder.items():
        overview = BOOK / folder / "overview.html"
        if not overview.is_file():
            continue
        items = []
        for entry in folder_entries:
            relative_html = str(Path(entry["html"].lstrip("/"))).replace("\\", "/")
            relative_pdf = str(Path(entry["pdf"].lstrip("/"))).replace("\\", "/")
            relative_qmd = str(Path(entry["qmd"].lstrip("/"))).replace("\\", "/")
            items.append(
                f'<li><a href="../{html.escape(relative_html)}">{html.escape(entry["title"])}</a>'
                f' [<a href="../{html.escape(relative_html)}">html</a>'
                f' | <a href="../{html.escape(relative_pdf)}">pdf</a>'
                f' | <a href="../{html.escape(relative_qmd)}">qmd</a>]</li>'
            )
        section_nav = (
            nav_css
            + '<aside class="micro4econ-section-nav">'
            + "<strong>Section-specific files</strong><ul>"
            + "".join(items)
            + "</ul></aside>"
        )
        text = overview.read_text(encoding="utf-8")
        if "micro4econ-section-nav" not in text:
            text = re.sub(r"(<body[^>]*>)", r"\1" + section_nav, text, count=1)
            overview.write_text(text, encoding="utf-8")

    standalone_root = BOOK / "htmlpdfq"
    standalone_nav_css = nav_css
    for entry in entries:
        standalone_html = BOOK / entry["html"].lstrip("/")
        if not standalone_html.is_file():
            continue
        text = standalone_html.read_text(encoding="utf-8")
        if "micro4econ-format-nav" not in text:
            banner = (
                standalone_nav_css
                + '<nav class="micro4econ-format-nav" aria-label="Publication formats">'
                + '<a href="../../index.html">Complete HTML book</a>'
                + f'<a href="../../{BOOK_PDF}">Complete PDF book</a>'
                + '<a href="../../standalone-index.html">All section-specific pages</a>'
                + "</nav>"
            )
            text = re.sub(r"(<body[^>]*>)", r"\1" + banner, text, count=1)
            standalone_html.write_text(text, encoding="utf-8")


def inject_standalone_analytics(entries: list[dict]) -> None:
    book_html = (BOOK / "index.html").read_text(encoding="utf-8")
    scripts = re.findall(r"<script\b[^>]*>.*?</script>", book_html, flags=re.DOTALL)
    google = [script for script in scripts if "googletagmanager.com/gtag/js?id=" in script]
    tracking = [
        script for script in scripts
        if 'cookie-consent="tracking"' in script and "gtag(" in script
    ]
    consent = [script for script in scripts if "cookieconsent.run(" in script]
    if any(len(matches) != 1 for matches in (google, tracking, consent)):
        raise ValueError("Expected one Quarto Google Analytics and cookie consent configuration.")

    google_script = google[0]
    if 'cookie-consent="tracking"' not in google_script:
        google_script = google_script.replace(
            "<script", '<script type="text/plain" cookie-consent="tracking"', 1
        )
        for page in BOOK.rglob("*.html"):
            if "site_libs" in page.relative_to(BOOK).parts:
                continue
            text = page.read_text(encoding="utf-8")
            if google[0] in text:
                page.write_text(text.replace(google[0], google_script), encoding="utf-8")

    for relative in ["standalone-index.html", *(entry["html"].lstrip("/") for entry in entries)]:
        page = BOOK / relative
        text = page.read_text(encoding="utf-8")
        if "cookieconsent.run(" in text:
            continue
        assets = posixpath.relpath("site_libs/cookie-consent", posixpath.dirname(relative) or ".")
        markup = (
            f'<script src="{assets}/cookie-consent.js"></script>\n'
            f'<link href="{assets}/cookie-consent.css" rel="stylesheet">\n'
            + "\n".join((google_script, tracking[0], consent[0]))
        )
        if "</head>" not in text or "</body>" not in text:
            raise ValueError(f"Missing HTML head or body in {page}.")
        text = text.replace("</head>", markup + "\n</head>", 1)
        text = text.replace(
            "</body>",
            '<div class="cookie-consent-footer"><a href="#" id="open_preferences_center">'
            "Cookie Preferences</a></div>\n</body>",
            1,
        )
        page.write_text(text, encoding="utf-8")


def customize_cookie_notice() -> None:
    asset = BOOK / "site_libs" / "cookie-consent" / "cookie-consent.js"
    text = asset.read_text(encoding="utf-8")
    messages = {
        "nb_text": (
            "This site uses Google Analytics to understand how readers use the book. "
            "Analytics is enabled only if you agree. You can change your choice at any time."
        ),
        "pc_trck_text_4": (
            "Google Analytics may use identifiers to recognize visits when you allow tracking."
        ),
        "pc_trgt_text_2": "No advertising tags are configured on this website.",
        "pc_trgt_text_3": "The tracking preference controls Google Analytics.",
    }
    counts = []
    for key, message in messages.items():
        pattern = rf'("{key}":")(?:\\.|[^"\\])*(")'
        text, count = re.subn(pattern, lambda match: match.group(1) + message + match.group(2), text)
        counts.append(count)
    if not counts[0] or len(set(counts)) != 1:
        raise ValueError(f"Could not customize all Quarto cookie consent translations: {counts}")
    asset.write_text(text, encoding="utf-8")


def update_discovery(entries: list[dict]) -> None:
    sitemap = BOOK / "sitemap.xml"
    urls = [
        SITE_URL,
        f"{SITE_URL}standalone-index.html",
        f"{SITE_URL}{BOOK_PDF}",
    ]
    for entry in entries:
        urls.extend(
            [
                f"{SITE_URL}{entry['html'].lstrip('/')}",
                f"{SITE_URL}{entry['pdf'].lstrip('/')}",
            ]
        )

    if sitemap.is_file():
        text = sitemap.read_text(encoding="utf-8")
        if "</urlset>" in text:
            existing = set()
            for url in urls:
                if f"<loc>{url}</loc>" not in text:
                    existing.add(url)
            additions = "".join(
                f"  <url><loc>{html.escape(url)}</loc></url>\n" for url in sorted(existing)
            )
            sitemap.write_text(text.replace("</urlset>", additions + "</urlset>"), encoding="utf-8")
    else:
        sitemap.write_text(
            '<?xml version="1.0" encoding="UTF-8"?>\n'
            '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
            + "".join(
                f"  <url><loc>{html.escape(url)}</loc></url>\n" for url in sorted(set(urls))
            )
            + "</urlset>\n",
            encoding="utf-8",
        )

    (BOOK / "robots.txt").write_text(
        "User-agent: *\nAllow: /\n\nSitemap: https://fanwangecon.github.io/Micro4Econ/sitemap.xml\n",
        encoding="utf-8",
    )


def main() -> None:
    if not BOOK.is_dir():
        raise RuntimeError("Run quarto render before generating the publication site.")

    chapters = parse_quarto_chapters()
    temp_project = prepare_standalone_project()
    try:
        entries = render_standalone_outputs(chapters, temp_project)
    finally:
        shutil.rmtree(temp_project, ignore_errors=True)
    write_homepage(entries)
    inject_book_navigation(entries)
    inject_standalone_analytics(entries)
    customize_cookie_notice()
    update_discovery(entries)
    print(f"Generated {len(entries)} standalone lecture subsections.")


if __name__ == "__main__":
    main()
