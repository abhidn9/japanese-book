# 日本語ノート · Japanese Notes

Japanese lessons as a LaTeX book, published as a small website.

- `lessons/lessonNN.tex`: one file per lesson. The first lines hold `% title:` and `% date:`.
- `anki/lessonNN.txt`: Anki sentence cards for that lesson (import with File → Import).
- `preamble.tex`: shared layout. `\ruby{漢字}{かんじ}` prints the reading above the kanji.
- `web/`: the index page template, the in-browser PDF viewer, and styles.
- `build.py`: compiles every lesson and the full book with XeLaTeX and writes the website to `site/`.

Every push to `main` rebuilds everything and publishes it with GitHub Pages.

Build locally (needs XeLaTeX and the Noto CJK fonts):

```
python3 build.py
```
