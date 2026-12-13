// "Send cards to Anki" button.
// Talks to the AnkiConnect add-on, which runs inside Anki desktop on this computer.
// It adds new cards, updates cards whose back has changed, and skips the rest,
// so pressing it many times never creates duplicates.
(function () {
  const ANKI_URL = "http://127.0.0.1:8765";
  const DECK = "Japanese";
  const MODEL = "Basic";

  const button = document.getElementById("anki-sync");
  const status = document.getElementById("anki-status");
  if (!button) return;

  function show(text, kind) {
    status.textContent = text;
    status.className = "anki-status " + (kind || "");
  }

  async function anki(action, params) {
    const res = await fetch(ANKI_URL, {
      method: "POST",
      body: JSON.stringify({ action, version: 6, params: params || {} }),
    });
    const data = await res.json();
    if (data.error) throw new Error(action + ": " + data.error);
    return data.result;
  }

  // Card files are tab-separated: front, back, tag. Lines starting with # are settings.
  function parseCards(text) {
    return text.split("\n")
      .filter(line => line.trim() && !line.startsWith("#"))
      .map(line => {
        const [front, back, tag] = line.split("\t");
        return { front: front.trim(), back: (back || "").trim(), tag: (tag || "").trim() };
      })
      .filter(card => card.front);
  }

  // Quote a value for Anki's search syntax.
  function searchValue(text) {
    return text.replace(/\\/g, "\\\\").replace(/"/g, '\\"').replace(/\*/g, "\\*").replace(/_/g, "\\_");
  }

  async function sync() {
    button.disabled = true;
    show("Connecting to Anki…");
    try {
      try {
        const perm = await anki("requestPermission");
        if (perm.permission !== "granted") {
          show("Anki refused the connection. Press the button again and click Yes in Anki's popup.", "error");
          return;
        }
      } catch (e) {
        show("Couldn't reach Anki. Open Anki desktop on this computer (with the AnkiConnect add-on installed) and try again.", "error");
        return;
      }

      show("Loading cards…");
      const files = await (await fetch("anki/index.json?v=" + Date.now())).json();
      let cards = [];
      for (const f of files) {
        const text = await (await fetch("anki/" + f + "?v=" + Date.now())).text();
        cards = cards.concat(parseCards(text));
      }

      await anki("createDeck", { deck: DECK });

      let added = 0, updated = 0, unchanged = 0;
      for (let i = 0; i < cards.length; i++) {
        const card = cards[i];
        show(`Sending cards… ${i + 1} / ${cards.length}`);
        const ids = await anki("findNotes", { query: `"Front:${searchValue(card.front)}"` });
        if (ids.length === 0) {
          await anki("addNote", {
            note: {
              deckName: DECK,
              modelName: MODEL,
              fields: { Front: card.front, Back: card.back },
              tags: card.tag ? card.tag.split(/\s+/) : [],
              options: { allowDuplicate: false },
            },
          });
          added++;
        } else {
          const [info] = await anki("notesInfo", { notes: [ids[0]] });
          if (info.fields.Back && info.fields.Back.value !== card.back) {
            await anki("updateNoteFields", { note: { id: ids[0], fields: { Back: card.back } } });
            updated++;
          } else {
            unchanged++;
          }
        }
      }
      show(`Done. ${added} new, ${updated} updated, ${unchanged} already up to date. New cards are in the "${DECK}" deck.`, "ok");
    } catch (e) {
      show("Something went wrong: " + e.message, "error");
    } finally {
      button.disabled = false;
    }
  }

  button.addEventListener("click", sync);
})();
