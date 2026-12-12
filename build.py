#!/usr/bin/env python3
"""Build every lesson PDF, the full book PDF, and the website in site/.

Each lesson lives in lessons/lessonNN.tex and starts with:
    % title: <lesson title>
    % date: <YYYY-MM-DD>
Its Anki cards (optional) live in anki/lessonNN.txt.
"""
import html
from urllib.parse import quote
import re
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
LESSONS = ROOT / "lessons"
ANKI = ROOT / "anki"
WEB = ROOT / "web"
BUILD = ROOT / "build"
SITE = ROOT / "site"


def read_meta(tex: Path) -> dict:
    meta = {"title": tex.stem, "date": ""}
    for line in tex.read_text(encoding="utf-8").splitlines()[:5]:
        m = re.match(r"%\s*(title|date):\s*(.+)", line)
        if m:
            meta[m.group(1)] = m.group(2).strip()
    return meta


def xelatex(main: Path, runs: int = 1) -> Path:
    for _ in range(runs):
        result = subprocess.run(
            ["xelatex", "-interaction=nonstopmode", "-halt-on-error", main.name],
            cwd=main.parent, capture_output=True, text=True,
        )
        if result.returncode != 0:
            print(result.stdout[-4000:])
            sys.exit(f"LaTeX failed for {main.name}")
    return main.with_suffix(".pdf")


def main() -> None:
    lessons = sorted(LESSONS.glob("lesson[0-9][0-9].tex"))
    if not lessons:
        sys.exit("No lessons found")

    shutil.rmtree(BUILD, ignore_errors=True)
    shutil.rmtree(SITE, ignore_errors=True)
    BUILD.mkdir()
    (SITE / "pdf").mkdir(parents=True)
    (SITE / "anki").mkdir()

    entries = []
    for tex in lessons:
        num = int(tex.stem[-2:])
        meta = read_meta(tex)
        wrapper = BUILD / f"{tex.stem}.tex"
        wrapper.write_text(
            "\\documentclass[11pt]{report}\n"
            f"\\input{{{(ROOT / 'preamble.tex').as_posix()}}}\n"
            "\\begin{document}\n"
            f"\\setcounter{{chapter}}{{{num - 1}}}\n"
            f"\\input{{{tex.as_posix()}}}\n"
            "\\end{document}\n",
            encoding="utf-8",
        )
        pdf = xelatex(wrapper)
        shutil.copy(pdf, SITE / "pdf" / pdf.name)

        anki = ANKI / f"{tex.stem}.txt"
        has_anki = anki.exists()
        if has_anki:
            shutil.copy(anki, SITE / "anki" / anki.name)
        entries.append((num, tex.stem, meta, has_anki))
        print(f"built {tex.stem}: {meta['title']}")

    # Full book with every lesson.
    book = BUILD / "book.tex"
    book.write_text(
        "\\documentclass[11pt,oneside]{book}\n"
        f"\\input{{{(ROOT / 'preamble.tex').as_posix()}}}\n"
        "\\title{\\sffamily\\bfseries\\Huge\\color{accent}日本語ノート\\\\[6pt]"
        "\\Large\\color{black}Japanese Notes}\n"
        "\\author{Abhishek}\\date{}\n"
        "\\begin{document}\n\\maketitle\n\\tableofcontents\n"
        + "".join(f"\\input{{{t.as_posix()}}}\n" for t in lessons)
        + "\\end{document}\n",
        encoding="utf-8",
    )
    shutil.copy(xelatex(book, runs=2), SITE / "pdf" / "book.pdf")

    # Website.
    for f in WEB.iterdir():
        if f.name != "index.template.html":
            shutil.copy(f, SITE / f.name)
    rows = []
    for num, stem, meta, has_anki in entries:
        anki_link = (
            f'<a class="anki" href="anki/{stem}.txt" download="Japanese {stem}.txt">'
            "Anki cards</a>" if has_anki else ""
        )
        rows.append(
            f'<li><a class="lesson" href="viewer.html?file=pdf/{stem}.pdf&amp;title='
            f'{html.escape(quote("Lesson " + str(num) + ": " + meta["title"]))}">'
            f'<span class="num">{num:02d}</span>'
            f'<span class="title">{html.escape(meta["title"])}</span>'
            f'<span class="date">{html.escape(meta["date"])}</span></a>{anki_link}</li>'
        )
    template = (WEB / "index.template.html").read_text(encoding="utf-8")
    (SITE / "index.html").write_text(
        template.replace("{{LESSONS}}", "\n".join(rows)), encoding="utf-8"
    )
    print(f"site ready: {len(entries)} lessons")


if __name__ == "__main__":
    main()
