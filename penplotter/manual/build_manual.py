#!/usr/bin/env python3
"""Build the PDF of the assembly manual from the Markdown source.

Needs pandoc and Google Chrome. Run from anywhere:
    python3 penplotter/manual/build_manual.py          # the assembly manual
    python3 penplotter/manual/build_manual.py user     # the user manual
"""
import html as H, json, os, re, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
MANUALS = {                       # name on the command line: (file name, title)
    "assembly": ("pochitron2_assembly_manual", "pochitron2 組立マニュアル"),
    "user": ("pochitron2_user_manual", "pochitron2 取扱説明書"),
}
NAME, TITLE = MANUALS[sys.argv[1] if len(sys.argv) > 1 else "assembly"]
SRC = os.path.join(HERE, NAME + ".md")
BASE = os.path.join(HERE, NAME)
CSS = os.path.join(HERE, "manual.css")
CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
AUTHOR = "Kimiwo@pokibon"
PDFTOTEXT = "/opt/homebrew/bin/pdftotext"
COVER_MARK = "</section>"


def run(cmd):
    print("+", " ".join(cmd))
    subprocess.run(cmd, check=True, cwd=HERE)


def headings():
    """(id, text) of every level-2 heading, with pandoc's own identifiers."""
    doc = json.loads(subprocess.run(["pandoc", SRC, "-t", "json"], capture_output=True,
                                    check=True, cwd=HERE).stdout)

    def text(inl):
        out = []
        for x in inl:
            t = x["t"]
            if t == "Str": out.append(x["c"])
            elif t == "Space": out.append(" ")
            elif t in ("Emph", "Strong", "Span"): out.append(text(x["c"][-1] if t == "Span" else x["c"]))
            elif t == "Code": out.append(x["c"][1])
        return "".join(out)
    return [(b["c"][1][0], text(b["c"][2])) for b in doc["blocks"]
            if b["t"] == "Header" and b["c"][0] == 2]


def toc_html(heads, pages):
    items = "".join(
        f'<li><a href="#{i}"><span class="t">{H.escape(t)}</span>'
        f'<span class="p">{pages.get(i, "")}</span></a></li>' for i, t in heads)
    return ('<div style="page-break-before: always"></div>\n\n<nav class="toc"><div class="toc-title">目次</div><ul>' + items + "</ul></nav>\n")


def md_with_toc(heads, pages, out):
    src = open(SRC, encoding="utf-8").read().splitlines(keepends=True)
    k = next(n for n, l in enumerate(src) if COVER_MARK in l)
    src.insert(k + 1, "\n" + toc_html(heads, pages) + "\n")
    open(out, "w", encoding="utf-8").write("".join(src))


def find_pages(pdf, heads):
    """Page number of each heading, from the text of every page."""
    n = int(re.search(r"Pages:\s+(\d+)", subprocess.run(
        ["/opt/homebrew/bin/pdfinfo", pdf], capture_output=True, text=True).stdout).group(1))
    norm = lambda s: re.sub(r"\s+", "", s)
    def lines(p):
        ls = [norm(l) for l in subprocess.run([PDFTOTEXT, "-f", str(p), "-l", str(p), pdf, "-"],
                                              capture_output=True, text=True).stdout.splitlines()]
        # a long heading wraps onto two lines: also offer each line joined with the next
        return ls + [a + b for a, b in zip(ls, ls[1:])]
    texts = [lines(p) for p in range(1, n + 1)]
    # a heading is a whole line of the page text (so "配線" does not match "配線を確かめる")
    last = norm(heads[-1][1])     # the TOC ends on the first page that lists the last heading
    start = next(p for p in range(2, n + 1) if any(last in l for l in texts[p - 1])) + 1
    pages = {}
    for i, t in heads:
        key = norm(t)
        for p in range(start, n + 1):
            if key in texts[p - 1]:
                pages[i] = p; start = p; break
    return pages


def build_html(md, out):
    run(["pandoc", md, "-f", "markdown", "-s", "--embed-resources", f"--resource-path={HERE}", "-c", CSS,
         "--metadata", f"pagetitle={TITLE}", "--metadata", f"author={AUTHOR}", "-o", out])


def build_pdf(html, out):
    with tempfile.TemporaryDirectory() as prof:
        run([CHROME, "--headless=new", "--disable-gpu", f"--user-data-dir={prof}",
             "--no-pdf-header-footer", f"--print-to-pdf={out}", "file://" + html])


if __name__ == "__main__":
    heads = headings()
    pages = {}
    with tempfile.TemporaryDirectory() as d:
        md, html = os.path.join(HERE, "_build_tmp.md"), os.path.join(d, "manual.html")
        try:
            for _ in range(2):            # pass 1 finds the pages, pass 2 prints them in the TOC
                md_with_toc(heads, pages, md)
                build_html(md, html)
                build_pdf(html, BASE + ".pdf")
                pages = find_pages(BASE + ".pdf", heads)
        finally:
            os.remove(md)
