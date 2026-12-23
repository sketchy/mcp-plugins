# Fallback: plain-text import (when the assistant can't run code)

Without code execution you can't make an .apkg. Give the learner a tab-separated text block instead, which Anki imports as Basic cards. The close-up and arrow aren't possible here; the front shows the full sketch and describes where the symbol is.

1. Describe each symbol's position in words from its (x, y): left/center/right from x (<33, 33–66, >66), top/middle/bottom from y. Mention a nearby symbol if helpful, using names only from the results. Do not use the symbol's own name.
2. Turn any tab or line break inside a meaning into a space, so a card can't split in two. Then output a code block, one line per symbol, with a tab between the fields:

```
#separator:tab
#html:true
#tags column:3
<img src="SKETCH_IMAGE_URL"><br>What does the symbol at the POSITION of the sketch represent?	<b>SYMBOL NAME</b><br>MEANING<br><a href="LESSON_URL">Watch the LESSON_TITLE video</a>	Sketchy::Program::Course::Chapter::Lesson
```

3. Tell the learner: copy the block into a .txt file (check that the tabs survived the copy; some apps turn them into spaces), then in Anki use File → Import, choose the Basic note type and the deck, and import.

Meanings stay word for word from the search results, the same as the .apkg path.
