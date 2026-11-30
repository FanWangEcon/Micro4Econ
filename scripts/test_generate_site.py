import tempfile
import unittest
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
    def test_standalone_analytics_reuses_book_consent_configuration(self):
        with tempfile.TemporaryDirectory() as directory:
            book = Path(directory)
            (book / "index.html").write_text(
                '<script async src="https://www.googletagmanager.com/gtag/js?id=G-TEST"></script>'
                '<script type="text/plain" cookie-consent="tracking">gtag("config", "G-TEST");</script>'
                '<script>cookieconsent.run({});</script>', encoding="utf-8"
            )
            (book / "chapter.html").write_text(
                '<script async src="https://www.googletagmanager.com/gtag/js?id=G-TEST"></script>',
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
            for name in ("index.html", "chapter.html"):
                self.assertIn(
                    '<script type="text/plain" cookie-consent="tracking" async src=',
                    (book / name).read_text(encoding="utf-8")
                )
            for path, prefix in ((book / "standalone-index.html", "site_libs"),
                                 (page, "../../site_libs")):
                text = path.read_text(encoding="utf-8")
                self.assertEqual(text.count("cookieconsent.run("), 1)
                self.assertIn(f'{prefix}/cookie-consent/cookie-consent.js', text)
                self.assertIn('cookie-consent="tracking"', text)
                self.assertIn(
                    '<script type="text/plain" cookie-consent="tracking" async src=', text
                )
                self.assertIn("G-TEST", text)
                self.assertIn('id="open_preferences_center"', text)

    def test_standalone_analytics_rejects_missing_book_configuration(self):
        with tempfile.TemporaryDirectory() as directory:
            book = Path(directory)
            (book / "index.html").write_text("<html></html>", encoding="utf-8")
            with patch.object(generate_site, "BOOK", book):
                with self.assertRaisesRegex(ValueError, "cookie consent configuration"):
                    generate_site.inject_standalone_analytics([])

    def test_cookie_notice_describes_analytics_not_advertising(self):
        with tempfile.TemporaryDirectory() as directory:
            book = Path(directory)
            asset = book / "site_libs" / "cookie-consent" / "cookie-consent.js"
            asset.parent.mkdir(parents=True)
            language = (
                '{"nb_text":"old ad notice","pc_trck_text_4":"old tracking text",'
                '"pc_trgt_text_2":"old ads text","pc_trgt_text_3":"old ads details"}'
            )
            asset.write_text(language + language, encoding="utf-8")
            with patch.object(generate_site, "BOOK", book):
                generate_site.customize_cookie_notice()
            text = asset.read_text(encoding="utf-8")
            self.assertEqual(text.count("Analytics is enabled only if you agree"), 2)
            self.assertEqual(text.count("No advertising tags are configured"), 2)
            self.assertNotIn("old ad", text)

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

    def test_book_order_headings_and_unpublished_notes(self):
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
                ["first/z.qmd", "first/a.qmd", "risk/risk.qmd", "first/extra.qmd"],
            )
            self.assertEqual([item.get("section_number") for item in entries], ["1.1", "1.2", "2.1", None])
            self.assertEqual(entries[0]["title"], "Labor demand")
            self.assertEqual(entries[0]["chapter_title"], "Starting examples")
            self.assertEqual(entries[0]["summary"], "Topics include Profit functions; Choice sets.")
            self.assertEqual(entries[2]["part_number"], 2)
            self.assertEqual(entries[3]["summary"], "Topics include Further examples.")

    def test_page_includes_numbered_titles_and_separate_extras(self):
        with tempfile.TemporaryDirectory() as directory:
            book = Path(directory)
            entries = [
                {"part": "Introduction", "part_number": 1, "chapter_number": 1,
                 "chapter_title": "Starting examples", "section_number": "1.1",
                 "title": "Labor demand", "summary": "Topics include Profit functions.",
                 "html": "/htmlpdfq/first/z.html", "pdf": "/htmlpdfq/first/z.pdf",
                 "qmd": "/htmlpdfq/first/z.qmd"},
                {"part": "Introduction", "part_number": None, "chapter_number": None,
                 "chapter_title": None, "section_number": None, "title": "Extra note",
                 "summary": "", "html": "/htmlpdfq/first/extra.html",
                 "pdf": "/htmlpdfq/first/extra.pdf", "qmd": "/htmlpdfq/first/extra.qmd"},
            ]
            with patch.object(generate_site, "BOOK", book):
                generate_site.write_homepage(entries)
            text = (book / "standalone-index.html").read_text(encoding="utf-8")
            self.assertIn("Part I: Introduction", text)
            self.assertIn("1 Starting examples", text)
            self.assertIn("1.1 Labor demand", text)
            self.assertIn("Topics include Profit functions.", text)
            self.assertIn("Additional notes not in the book", text)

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
