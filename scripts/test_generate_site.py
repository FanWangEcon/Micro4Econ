import os
import subprocess
import tempfile
import unittest
from datetime import datetime
from html.parser import HTMLParser
from pathlib import Path
from unittest.mock import patch

import generate_site
import check_book


class BookHeadings(HTMLParser):
    def __init__(self):
        super().__init__()
        self.headings = {}
        self.number = None
        self.text = []

    def handle_starttag(self, tag, attrs):
        if tag == "h2" and dict(attrs).get("data-number"):
            self.number = dict(attrs)["data-number"]
            self.text = []

    def handle_data(self, data):
        if self.number is not None:
            self.text.append(data)

    def handle_endtag(self, tag):
        if tag == "h2" and self.number is not None:
            self.headings[self.number] = " ".join("".join(self.text).split())
            self.number = None


class SiteIndexTests(unittest.TestCase):
    def test_standalone_analytics_reuses_active_book_configuration(self):
        with tempfile.TemporaryDirectory() as directory:
            book = Path(directory)
            (book / "index.html").write_text(
                '<script async src="https://www.googletagmanager.com/gtag/js?id=G-TEST"></script>'
                "<script>gtag('config', 'G-TEST');</script>",
                encoding="utf-8"
            )
            (book / "standalone-index.html").write_text("<head></head><body></body>", encoding="utf-8")
            page = book / "htmlpdfq" / "chapter" / "section.html"
            page.parent.mkdir(parents=True)
            page.write_text("<head></head><body></body>", encoding="utf-8")
            entries = [{"html": "/htmlpdfq/chapter/section.html"}]
            with patch.object(generate_site, "BOOK", book):
                generate_site.inject_standalone_analytics(entries)
                generate_site.inject_standalone_analytics(entries)
            for path in (book / "standalone-index.html", page):
                text = path.read_text(encoding="utf-8")
                self.assertEqual(text.count("googletagmanager.com/gtag/js?id=G-TEST"), 1)
                self.assertEqual(text.count("gtag('config', 'G-TEST')"), 1)
                self.assertNotIn("cookie-consent", text)
                self.assertNotIn("cookieconsent", text)

    def test_standalone_analytics_rejects_missing_book_configuration(self):
        with tempfile.TemporaryDirectory() as directory:
            book = Path(directory)
            (book / "index.html").write_text("<html></html>", encoding="utf-8")
            with patch.object(generate_site, "BOOK", book):
                with self.assertRaisesRegex(ValueError, "Google Analytics configuration"):
                    generate_site.inject_standalone_analytics([])

    def test_standalone_analytics_rejects_conflicting_tag(self):
        with tempfile.TemporaryDirectory() as directory:
            book = Path(directory)
            (book / "index.html").write_text(
                '<script async src="https://www.googletagmanager.com/gtag/js?id=G-TEST"></script>'
                "<script>gtag('config', 'G-TEST');</script>", encoding="utf-8"
            )
            (book / "standalone-index.html").write_text(
                '<head><script src="https://www.googletagmanager.com/gtag/js?id=G-OTHER"></script>'
                '</head><body></body>', encoding="utf-8"
            )
            with patch.object(generate_site, "BOOK", book):
                with self.assertRaisesRegex(ValueError, "conflicting Google Analytics"):
                    generate_site.inject_standalone_analytics([])

    def test_pdf_index_page_matches_section_not_table_of_contents(self):
        self.assertTrue(check_book.labor_demand_page_matches(
            "     2\n\n1 Starting Examples\n\n1.1 Labor demand examples\n", "2"
        ))
        self.assertTrue(check_book.labor_demand_page_matches(
            "1 Starting Examples          2\n\n1.1 Labor demand examples\n", "2"
        ))
        self.assertFalse(check_book.labor_demand_page_matches(
            "Table of contents\n1.1 Labor demand examples . . . 2\n\f"
            "1 Starting Examples\n1.1 Labor demand examples\n", "2"
        ))

    def test_book_order_excludes_notes_not_in_book(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "_quarto.yml").write_text(
                'book:\n  chapters:\n'
                '    - part: "Introduction"\n      chapters:\n        - first/overview.qmd\n'
                '    - part: "Risk"\n      chapters:\n        - risk/overview.qmd\n',
                encoding="utf-8",
            )
            (root / "first").mkdir()
            (root / "risk").mkdir()
            (root / "first" / "overview.qmd").write_text(
                "# Starting examples\n\n{{< include z.qmd >}}\n"
                "<!-- {{< include extra.qmd >}} -->\n{{< include a.qmd >}}\n",
                encoding="utf-8",
            )
            (root / "risk" / "overview.qmd").write_text(
                "# Risk\n\n{{< include risk.qmd >}}\n", encoding="utf-8"
            )
            (root / "first" / "z.qmd").write_text(
                "## Labor demand\n\n### Profit functions\n\n### Choice sets\n", encoding="utf-8"
            )
            (root / "first" / "a.qmd").write_text("## Labor supply\n", encoding="utf-8")
            (root / "first" / "extra.qmd").write_text(
                "# Extra note\n\n## Further examples\n", encoding="utf-8"
            )
            (root / "risk" / "risk.qmd").write_text("## Risk premium\n", encoding="utf-8")

            with patch.object(generate_site, "ROOT", root):
                entries = generate_site.parse_quarto_chapters()

            self.assertEqual(
                [item["path"] for item in entries],
                ["first/z.qmd", "first/a.qmd", "risk/risk.qmd"],
            )
            self.assertEqual([item.get("section_number") for item in entries], ["1.1", "1.2", "2.1"])
            self.assertEqual(entries[0]["title"], "Labor demand")
            self.assertEqual(entries[0]["chapter_title"], "Starting examples")
            self.assertEqual(entries[0]["summary"], "Topics include Profit functions; Choice sets.")
            self.assertEqual(entries[2]["part_number"], 2)

    def test_page_includes_numbered_titles(self):
        with tempfile.TemporaryDirectory() as directory:
            book = Path(directory)
            entries = [
                {"part": "Introduction", "part_number": 1, "chapter_number": 1,
                 "chapter_title": "Starting examples", "section_number": "1.1",
                 "title": "Labor demand", "summary": "Topics include Profit functions.",
                 "html": "/htmlpdfq/first/z.html", "pdf": "/htmlpdfq/first/z.pdf",
                 "qmd": "/htmlpdfq/first/z.qmd"},
            ]
            with patch.object(generate_site, "BOOK", book):
                generate_site.write_homepage(entries)
            text = (book / "standalone-index.html").read_text(encoding="utf-8")
            self.assertIn("Part I: Introduction", text)
            self.assertIn("1 Starting examples", text)
            self.assertIn("1.1 Labor demand", text)
            self.assertIn("Topics include Profit functions.", text)
            self.assertNotIn("Additional notes not in the book", text)

    def test_section_date_uses_source_history_and_local_edits(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            def git(*args, env=None):
                return subprocess.run(
                    ["git", "-C", str(root), *args], check=True,
                    capture_output=True, text=True, env=env,
                )

            git("init")
            git("config", "user.name", "Test")
            git("config", "user.email", "test@example.com")
            section = root / "section.qmd"
            section.write_text("original", encoding="utf-8")
            git("add", "section.qmd")
            env = dict(os.environ, GIT_AUTHOR_DATE="2020-01-02T12:00:00+00:00",
                       GIT_COMMITTER_DATE="2020-01-02T12:00:00+00:00")
            git("commit", "-m", "Add section", env=env)
            other = root / "other.qmd"
            other.write_text("unrelated", encoding="utf-8")
            git("add", "other.qmd")
            env = dict(os.environ, GIT_AUTHOR_DATE="2021-03-04T12:00:00+00:00",
                       GIT_COMMITTER_DATE="2021-03-04T12:00:00+00:00")
            git("commit", "-m", "Add another section", env=env)

            with patch.dict(os.environ, {"MICRO4ECON_SOURCE_ROOT": str(root)}):
                self.assertEqual(generate_site.source_modification_date(Path("section.qmd")), "2020-01-02")
                section.write_text("edited", encoding="utf-8")
                timestamp = datetime(2022, 5, 6, 12).timestamp()
                os.utime(section, (timestamp, timestamp))
                self.assertEqual(generate_site.source_modification_date(Path("section.qmd")), "2022-05-06")
                git("add", "section.qmd")
                self.assertEqual(generate_site.source_modification_date(Path("section.qmd")), "2022-05-06")

    def test_existing_front_matter_date_is_updated(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source = root / "source" / "chapter" / "section.qmd"
            source.parent.mkdir(parents=True)
            source.write_text("---\ntitle: Section\ndate: today\n---\n\n## Section\n", encoding="utf-8")
            temp_source = root / "temp" / "chapter" / "section.qmd"
            temp_source.parent.mkdir(parents=True)
            temp_source.write_text(source.read_text(encoding="utf-8"), encoding="utf-8")
            chapter = {"path": "chapter/section.qmd", "source": source, "part": "Part",
                       "title": "Section", "summary": ""}

            def render(path, output_format, output_name):
                (path.parent / output_name).write_text("<html></html>", encoding="utf-8")
                if output_format == "html":
                    (path.parent / "section_files").mkdir()

            with patch.object(generate_site, "BOOK", root / "book"), \
                 patch.object(generate_site, "source_modification_date", return_value="2020-01-02"), \
                 patch.object(generate_site, "run_quarto_render", side_effect=render):
                generate_site.render_standalone_outputs([chapter], root / "temp")
            qmd = (root / "book" / "htmlpdfq" / "chapter" / "section.qmd").read_text(encoding="utf-8")
            self.assertIn('date: "2020-01-02"', qmd)
            self.assertIn("Date: 2020-01-02", qmd)
            self.assertNotIn("date: today", qmd)

    def test_numbers_and_titles_match_rendered_book(self):
        if not (generate_site.BOOK / "index.html").is_file():
            self.skipTest("Render the book before comparing its section headings.")
        pages = {}
        for entry in generate_site.parse_quarto_chapters():
            if "section_number" not in entry:
                continue
            page = generate_site.BOOK / Path(entry["path"]).parent / "overview.html"
            if page not in pages:
                headings = BookHeadings()
                headings.feed(page.read_text(encoding="utf-8"))
                pages[page] = headings.headings
            number = entry["section_number"]
            actual = pages[page].get(number, "").replace("’", "'")
            self.assertEqual(actual, f"{number} {entry['title']}", entry["path"])


if __name__ == "__main__":
    unittest.main()
