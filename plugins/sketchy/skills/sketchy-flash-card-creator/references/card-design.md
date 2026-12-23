# Card design: what and why

Decisions from Sketchy Skills-a-thon research (learner survey, #anki-sketchy, and review of the Pepper, Nicolet, "Zis Is Not From Uni" and AnKing decks).

| Element | Choice | Why |
|---|---|---|
| One card per symbol, one subdeck per lesson | Yes | Learners asked for "a card for each symbol" and "a deck for every video" |
| Front (symbol cards) | 3× close-up of the real sketch around the symbol's (x, y), blue arrow, "What does this represent?" | Learners know the crop-and-recall format from Pepper-style decks. The arrow shows which symbol is meant in a crowded crop without covering it. |
| No symbol name or lesson title on front | Yes | Names often give away the answer (e.g. "Catalase cat", "Coagulated river") |
| Arrow | Horizontal, from the left, on front and back. Symbols in the leftmost 15% of the sketch get the arrow from the right instead. The head is kept inside the frame at the top and bottom edges. | Predictable for learners; same on both sides; no clipped arrows at the edges |
| Back | Symbol name, meaning (verbatim; source formatting kept), full sketch with the same arrow | Learners asked for the labeled image on the back. The full sketch restores spatial context. The close-up is not repeated. |
| Lesson tile | ▶ "Watch the [lesson] video (length)" > breadcrumb | A path back to the lesson; length helps learners plan a rewatch |
| Case tile | Stethoscope icon + "Try a case: [case title]", up to two. The section heading reads "Go deeper: lesson + related case" only when there is a case, otherwise "Go deeper: lesson" | A next step when a card keeps failing. Cases are lesson-level, not symbol-level. Not a learner ask; untested. |
| © Sketchy | Small overlay on both images | Placeholder wording; confirm with legal |
| Fill-in-the-blank | Cloze card: crop + arrow as cue, meaning with one key term blanked (every repeat of that term blanked too) | Familiar from AnKing; offered as an option, symbol cards stay the default. Blanking repeats stops later mentions (e.g. "the coagulase test") from giving the answer away. |
| Ring around the point | Rejected | The arrow alone keeps the symbol uncovered and reads the same on every sketch. |
| Spotlight, dot marker and tight crops | Rejected | The MCP gives a point, not a symbol size: spotlights were too big for small symbols and too small for large ones; dots covered small symbols; tight crops made large symbols unrecognizable. |
| Board-fact questions on the front | Not included | AnKing already covers facts. Learners asked for symbol → meaning. |

## Known issues and eng questions

- Search returns at most 40 symbols per query, ranked by shared query words, and never says the list was cut. COPD & Emphysema returns 40 for its title; subtopic follow-ups (chronic bronchitis, AAT deficiency, early and late course, neutrophil elastase, alveolar sac, O2 supplementation) reach all 54 symbols that Sketchy's player lists. Filter every result by “From lesson”. Engineering request: return a lesson's full legend and total symbol count by its link, or page past 40.
- Some sketch images have black bars on the sides (padding in the image file). Is unpadded art available?
- The MCP returns meanings as plain text; Sketchy's legend bolds key terms. Can the MCP return formatting? (It would also pick the cloze blank.)
- No case thumbnails in MCP results.
- Two-part symbols with multi-fact meanings (e.g. Accordion + bowtie) make single-blank cloze cards a judgment call.
- Overlapping symbols (e.g. Golden staff and "A" bound to IgG) can be ambiguous on the front. The back resolves it.
- Images load from Sketchy's servers, so cards need internet. Layout uses a small script; check AnkiMobile and AnkiDroid, and expect apps that import .apkg files (RemNote, Mochi) to show the full sketch without the crop or arrow.
- The layout script must not draw the arrow or position the crop until the image reports real dimensions (`naturalWidth`), and must re-run on the image's `load` event, on a short poll, and on window `resize`. A slow sketch image otherwise leaves the crop empty with the arrow stranded over blank space, and front and back can point at different spots. Keep the arrow suppressed until the image is ready rather than drawing it over a not-yet-loaded frame.
- Card apps ship their own image rules, and Anki's reviewer sets `img{max-width:100%;max-height:95vh}`. Lift both caps on the close-up and the full sketch, in the stylesheet and inline with `!important`, and place the crop and the arrow from the size the image was actually drawn at. Otherwise the 3x close-up is squashed whenever the review window is shorter than it (most laptops, and any zoom above 100%): the image stops short of the frame, leaving a grey strip, and the arrow points off its symbol. The arrow SVG is sized to the image and placed at the image's own offset inside its box, so arrow and symbol always share one frame.
- The arrow's tip stops just short of the symbol's exact (x, y), the same point Sketchy's player centres its numbered marker on. Never move a point.
- Changing the note type after learners import makes Anki skip re-imported cards. Keep note type IDs fixed once shipped, or change card IDs along with them.

## Removed

- **AI-generated fill-in-the-blank cards** were tried and removed, so every card stays in Sketchy's own words.
