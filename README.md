# 日本語ノート · Japanese Notes

Japanese lessons as a small website: https://abhidn9.github.io/japanese-book/

- `lessons/lessonNN.html`: one file per lesson, holding only the lesson content.
  The first lines hold `<!-- title: ... -->` and `<!-- date: ... -->`.
  Furigana use plain HTML: `<ruby>漢字<rt>かんじ</rt></ruby>`.
- `anki/lessonNN.txt`: Anki sentence cards for that lesson (import with File → Import).
- `web/style.css`: the look of every page.
- `build.py`: builds `site/` with the index, one page per lesson, and `book.html`
  (every lesson on one page). Japanese text is wrapped automatically so it prints larger.

Every push to `main` rebuilds the site and publishes it with GitHub Pages.

Build locally (only needs Python 3):

```
python3 build.py
```
