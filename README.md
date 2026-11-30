# Micro4Econ

Production, Preferences, and Equilibrium: Theory and Applications, by Fan Wang.

The configured publication address is [fanwangecon.github.io/Micro4Econ](https://fanwangecon.github.io/Micro4Econ/).

## Building the book

The book uses Quarto, LuaLaTeX, and `makeindex`. Render the HTML and PDF together with `quarto render`; the output is written to `_book`. The GitHub Actions workflow renders and publishes both formats.

For local work in WSL2, activate the existing `wk_pyfan` Conda environment before rendering. The machine-specific `render_book.sh` stages the sources on the WSL filesystem and replaces the local `_book` directory with the completed render.

After rendering, run `python scripts/generate_site.py` to add standalone HTML/PDF/QMD files and a section-specific links page. The existing Quarto HTML homepage remains the complete-book homepage; it links to `standalone-index.html` and the complete PDF. Chapter overview pages also list subsection-specific formats.

Generated standalone outputs are published under `_book/htmlpdfq/<chapter>/`. The [standalone links page](https://fanwangecon.github.io/Micro4Econ/standalone-index.html) provides the TOC-style HTML/PDF/QMD index.
The links page follows the book's part and chapter order and the section order in each chapter's `overview.qmd`. Its short topic descriptions come from subsection headings; notes not included in the book appear separately without book numbering.

Google Analytics 4 and Quarto's express cookie consent are configured under `book` in `_quarto.yml`. The generator gates the Google tag until consent and reuses the rendered book's tracking and consent configuration for the standalone HTML pages and index. PDF files do not run analytics; download-link clicks can be measured by GA4's enhanced measurement.
The generator customizes Quarto's bundled consent notice in English to describe this site's analytics rather than advertising.

Run `python scripts/check_book.py` to check internal HTML links, standalone outputs, the bibliography, index links, and PDF index. The check requires `pdftotext` from Poppler or `mutool` from MuPDF.

## References and index

Scholarly works are recorded in `references.bib` and cited with Pandoc citation keys. Pandoc's default Chicago author-date style formats the references. The concept index is maintained in `book-index.lua`: each entry pairs an exact section heading and chapter folder with one or more index terms. When renaming a heading or moving a chapter, update its index entry as well. The filter uses the same entries for PDF page references and HTML links; Quarto runs `makeindex` during the PDF build.
