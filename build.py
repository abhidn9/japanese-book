#!/usr/bin/env python3
"""Build the website in site/ from the lesson files.

Each lesson is lessons/lessonNN.html (just the lesson content) and starts with:
    <!-- title: <lesson title> -->
    <!-- date: <YYYY-MM-DD> -->
Its Anki cards (optional) are anki/lessonNN.txt.

Output:
    site/index.html        index of lessons
    site/lessonNN.html     one page per lesson
    site/book.html         every lesson on one long page, with a contents list
    site/anki/*.txt        Anki card files
"""
import html
import json
import re
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
LESSONS = ROOT / "lessons"
ANKI = ROOT / "anki"
WEB = ROOT / "web"
SITE = ROOT / "site"

# Runs of Japanese characters (punctuation, kana, kanji, full-width forms).
JA_RUN = re.compile(r"[　-ヿ一-鿿＀-￯]+")
TAG = re.compile(r"(<[^>]+>)")


def mark_japanese(fragment: str) -> str:
    """Wrap Japanese text in <span class="ja"> so CSS can print it larger."""
    parts = TAG.split(fragment)
    for i, part in enumerate(parts):
        if part and not part.startswith("<"):
            parts[i] = JA_RUN.sub(lambda m: f'<span class="ja">{m.group(0)}</span>', part)
    return "".join(parts)


def read_lesson(path: Path) -> dict:
    text = path.read_text(encoding="utf-8")
    meta = {"title": path.stem, "date": ""}
    for key in meta:
        m = re.search(rf"<!--\s*{key}:\s*(.+?)\s*-->", text)
        if m:
            meta[key] = m.group(1)
    body = re.sub(r"<!--.*?-->", "", text, flags=re.S).strip()
    return {
        "num": int(path.stem[-2:]),
        "stem": path.stem,
        "title": meta["title"],
        "date": meta["date"],
        "body": mark_japanese(body),
        "anki": (ANKI / f"{path.stem}.txt").exists(),
    }


def page(title: str, content: str, body_class: str = "") -> str:
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{html.escape(title)}</title>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Noto+Sans+JP:wght@400;500;700&family=Noto+Serif+JP:wght@400;600&display=swap">
<link rel="stylesheet" href="style.css">
</head>
<body class="{body_class}">
{content}
</body>
</html>
"""


def lesson_header(lesson: dict, tag: str = "h1") -> str:
    return (
        f'<p class="kicker">Lesson {lesson["num"]}</p>'
        f'<{tag} class="lesson-title">{html.escape(lesson["title"])}</{tag}>'
    )


def anki_link(lesson: dict) -> str:
    if not lesson["anki"]:
        return ""
    return (
        f'<a class="anki" href="anki/{lesson["stem"]}.txt" '
        f'download="Japanese {lesson["stem"]}.txt">Anki cards</a>'
    )


def build_lesson_page(lesson: dict, prev: dict | None, nxt: dict | None) -> str:
    nav_prev = (
        f'<a href="{prev["stem"]}.html">← Lesson {prev["num"]}</a>' if prev else "<span></span>"
    )
    nav_next = (
        f'<a href="{nxt["stem"]}.html">Lesson {nxt["num"]} →</a>' if nxt else "<span></span>"
    )
    content = f"""<nav class="top"><a href="./">← Index</a>{anki_link(lesson)}</nav>
<main class="lesson">
{lesson_header(lesson)}
{lesson["body"]}
<nav class="pager">{nav_prev}{nav_next}</nav>
</main>"""
    return page(f'Lesson {lesson["num"]}: {lesson["title"]}', content)


def build_book(lessons: list[dict]) -> str:
    toc = "\n".join(
        f'<li><a href="#{l["stem"]}"><span class="num">{l["num"]:02d}</span>'
        f'{html.escape(l["title"])}</a></li>'
        for l in lessons
    )
    chapters = "\n".join(
        f"""<section class="chapter" id="{l["stem"]}">
{lesson_header(l, "h1")}
{l["body"]}
<p class="to-top"><a href="#contents">↑ Contents</a></p>
</section>"""
        for l in lessons
    )
    content = f"""<nav class="top"><a href="./">← Index</a></nav>
<main class="lesson book">
<header class="book-title"><h1 class="ja-title"><span class="ja">日本語ノート</span></h1><p>Japanese Notes</p></header>
<section id="contents">
<h2>Contents</h2>
<ol class="toc">{toc}</ol>
</section>
{chapters}
</main>"""
    return page("Japanese Notes: Full book", content)


def build_index(lessons: list[dict]) -> str:
    rows = "\n".join(
        f'<li><a class="lesson-link" href="{l["stem"]}.html">'
        f'<span class="num">{l["num"]:02d}</span>'
        f'<span class="title">{html.escape(l["title"])}</span>'
        f'<span class="date">{html.escape(l["date"])}</span></a>{anki_link(l)}</li>'
        for l in lessons
    )
    content = f"""<main class="index">
<header><h1 class="ja-title"><span class="ja">日本語ノート</span></h1><p class="sub">Japanese Notes</p></header>
<a class="book-link" href="book.html"><span>Full book</span><span>→</span></a>
<h2 class="label">Lessons</h2>
<ul class="lessons">
{rows}
</ul>
<section class="anki-box">
<button id="anki-sync" type="button">Send all cards to Anki</button>
<p id="anki-status" class="anki-status">Works on your laptop while Anki desktop is open, with the AnkiConnect add-on installed.
Adds new cards and updates changed ones. Safe to press any time.</p>
</section>
<p class="foot">Or add cards by hand: download a file, then in Anki use File → Import.
Your phone gets the cards through AnkiWeb sync.</p>
</main>
<script src="anki-sync.js"></script>"""
    return page("日本語ノート · Japanese Notes", content, "index-page")


def main() -> None:
    paths = sorted(LESSONS.glob("lesson[0-9][0-9].html"))
    if not paths:
        sys.exit("No lessons found")
    lessons = [read_lesson(p) for p in paths]

    shutil.rmtree(SITE, ignore_errors=True)
    (SITE / "anki").mkdir(parents=True)
    shutil.copy(WEB / "style.css", SITE / "style.css")
    shutil.copy(WEB / "anki-sync.js", SITE / "anki-sync.js")

    for i, lesson in enumerate(lessons):
        prev = lessons[i - 1] if i > 0 else None
        nxt = lessons[i + 1] if i + 1 < len(lessons) else None
        (SITE / f'{lesson["stem"]}.html').write_text(
            build_lesson_page(lesson, prev, nxt), encoding="utf-8"
        )
        if lesson["anki"]:
            shutil.copy(ANKI / f'{lesson["stem"]}.txt', SITE / "anki")
        print(f'built {lesson["stem"]}: {lesson["title"]}')

    # List of card files for the "Send all cards to Anki" button.
    anki_files = [f'{l["stem"]}.txt' for l in lessons if l["anki"]]
    (SITE / "anki" / "index.json").write_text(json.dumps(anki_files), encoding="utf-8")

    (SITE / "book.html").write_text(build_book(lessons), encoding="utf-8")
    (SITE / "index.html").write_text(build_index(lessons), encoding="utf-8")
    print(f"site ready: {len(lessons)} lessons")


if __name__ == "__main__":
    main()
