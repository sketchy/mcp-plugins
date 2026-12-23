# Quizlet and other flashcard apps

Quizlet's bulk import, like most other apps' imports, takes plain text only: no images, arrows, styling or reliable links. Build text cards from the same search data, with the same rules (meanings word for word, no invented symbols).

## Flag the limits first

As soon as the learner picks Quizlet or another app, before building, tell them in a few lines what they'll lose compared with Anki:
- Quizlet's bulk import takes text only, so there's no sketch image or arrow on the cards
- no italics or bold
- no lesson or case links on the cards (you'll list them in your reply instead)
- symbol cards can give away the answer without the image, so fill-in-the-blank is recommended

Then offer Anki as an option, and build whichever they choose. Keep it short and neutral: a heads-up, not a sales pitch.

## Which file to give

| App | File | How |
|---|---|---|
| Quizlet | `.txt`, tab-separated | `build_apkg.py input.json <lesson>.txt --format quizlet` |
| RemNote, Mochi and other apps that import Anki decks | `.apkg` | Build the Anki deck. Tell the learner the images should come through, but the close-up and arrow use a small script these apps may not run, so cards may show the full sketch without the arrow. |
| Brainscape, Notion and other apps that take CSV | `.csv` with `Front,Back` | `build_apkg.py input.json <lesson>.csv --format csv` |

If you're not sure what an app imports, give the CSV and mention the .apkg as an option to try.

Always give a file, not a code block: copying from a code block can turn tabs into spaces, which breaks the import, and long lessons make huge code blocks.

## Card formats (the script writes these)

Fill-in-the-blank (recommended):
```
<meaning with every occurrence of the key term replaced by ______>	<key term> (<symbol name>)
```

Symbol cards (if the learner insists):
```
<symbol name> (<lesson title>)	<meaning>
```
Tell the learner that symbol names can hint at the answer, and that the sketch itself is in the lesson.

## Importing

- **Quizlet:** create a new set → Import → upload or paste the .txt contents → choose "Tab" between term and definition and "New line" between cards.
- **Other apps:** use the app's CSV or Anki import, with "Front" and "Back" as the two fields.

## If you can't run code

Fall back to a code block in the formats above, one card per line. Before writing it:
- Turn any tab or line break inside a meaning into a space, so a card can't split in two.
- Replace every occurrence of the answer with ______, including inside longer words like "catalase-positive".
- Tell the learner to check that the tab between term and definition survived the copy, and to switch the import to "Comma" if it didn't (then write the block as CSV instead).

## In every case

- Use plain text: no HTML. Species names can't be italicized in plain text, so leave them as written.
- Don't put links on the cards. List the lesson link and related case link, as clickable links, once in your reply.
- Reply with the builder's LEARNER SUMMARY (SKILL.md step 5). It gives the counts, any skipped symbols with reasons, the lesson and case links, the import steps and the source note.
