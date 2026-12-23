#!/usr/bin/env python3
"""Build Sketchy symbol flashcards from lesson data returned by the Sketchy MCP `search` tool.

Usage (run this file by its full path inside the skill folder):
    python -S build_apkg.py input.json output.apkg --stdlib-only # Anki deck; no install needed
    python build_apkg.py input.json output.txt --format quizlet # Quizlet: tab-separated text
    python build_apkg.py input.json output.csv --format csv     # other apps: Front,Back CSV

input.json:
{
  "program": "medical",
  "style": "symbol",            # "symbol", "cloze" or "both" (= symbol + cloze)
  "lessons": [
    {
      "title": "Staphylococcus aureus",
      "display_title": "<i>Staphylococcus aureus</i>",   # optional: title with species italicized
      "breadcrumb": "Medical · Microbiology · Gram-Positive Cocci",
      "url": "https://app.sketchy.com/study/medical/chapter/gram-positive-cocci/lesson/staphylococcus-aureus",
      "image": "https://d1nndbvgj86vz.cloudfront.net/....webp",
      "video_length": "11 min",
      "cases": [{"title": "Skin abscess in a 19-year-old woman", "url": "https://app.sketchy.com/cases/..."}],
      "follow_up_searches": [],    # the follow-up queries run when the title search returned 40 symbols
      "legend_count": 23,          # only for a learner-requested subset: the lesson's full symbol count
      "symbols": [
        {"name": "Catalase cat", "meaning": "...", "x": 49.79, "y": 84.81,
         "lesson": "Staphylococcus aureus",       # the symbol's "From lesson" line, when shown
         "cloze": "Staphylococcus aureus produces {{c1::catalase}}, an enzyme that ...",
         "lookup": "Catalase cat Staphylococcus aureus"}   # only when the meaning was missing (see below)
      ]
    }
  ]
}

Every value must come from search results. The script:
- stops if a symbol has a position but no meaning and no "lookup": search once for the symbol's exact
  name plus the lesson title, copy the meaning if the result matches both, and record the query in "lookup"
- stops if a lesson has exactly 40 symbols (one search's limit) and no "follow_up_searches"
- skips symbols with no meaning after their lookup, no position, or whose "lesson" is a different lesson
- skips Sketchy fill-in-the-blank text that doesn't match the meaning word for word, or that would
  blank the whole meaning (a meaning that is only the term itself leaves nothing to recall from)
- blanks every repeat of a fill-in-the-blank answer, so it can't give the answer away
- turns tabs and line breaks inside any text into spaces, so one card can't split into two
and prints what it skipped, grouped by reason, then a LEARNER SUMMARY to paste into the reply.
"""
import argparse
import csv
import html
import json
import math
import os
from pathlib import Path
import re
import sys
from tempfile import TemporaryDirectory
import zlib

from anki_package import guid_for, write_apkg

HERE = os.path.dirname(os.path.abspath(__file__))
ASSETS = os.path.join(HERE, "..", "assets")

# Fixed IDs so every deck built by this skill shares one note type, and re-imports update cards.
MODEL_ID = 1849027311
CLOZE_MODEL_ID = 1849027323
STETH = '<svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="#0B84FF" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M6 4H5a2 2 0 0 0-2 2v3.5a5.5 5.5 0 0 0 11 0V6a2 2 0 0 0-2-2h-1"/><path d="M8.5 15a5 5 0 0 0 10 0v-2"/><circle cx="18.5" cy="11" r="2"/></svg>'

CLOZE_RE = re.compile(r"\{\{c(\d+)::(.+?)(?:::[^}]*)?\}\}")
TAG_RE = re.compile(r"<[^>]+>")


def read(name):
    with open(os.path.join(ASSETS, name), encoding="utf-8") as f:
        return f.read()


def stable_id(text):
    return zlib.crc32(text.encode("utf-8")) or 1


def clean(text):
    """Turn tabs, line breaks and runs of spaces into single spaces."""
    return re.sub(r"\s+", " ", str(text or "")).strip()


def plain(text):
    """Text with HTML tags removed and entities decoded."""
    return clean(html.unescape(TAG_RE.sub("", text or "")))


def unclozed(text):
    """Cloze text with the {{c1::...}} markup removed, as plain text."""
    return plain(CLOZE_RE.sub(lambda m: m.group(2), text or ""))


def valid_cloze(text):
    return bool(CLOZE_RE.search(text or ""))


def blank_repeats(text):
    """Wrap every unblanked repeat of each cloze answer in the same cloze, so the answer can't leak."""
    answers = {}
    for num, term in CLOZE_RE.findall(text):
        answers.setdefault(term, num)
    for term, num in answers.items():
        parts = re.split(r"(\{\{c\d+::.+?\}\}|<[^>]+>)", text)
        pat = re.compile(r"(?<![A-Za-z])" + re.escape(term) + r"(?![A-Za-z])", re.IGNORECASE)
        for i, part in enumerate(parts):
            if i % 2 == 0:
                parts[i] = pat.sub(lambda m: "{{c%s::%s}}" % (num, m.group(0)), part)
        text = "".join(parts)
    return text


def styles_of(data):
    style = data.get("style", "symbol")
    styles = set(style if isinstance(style, list) else [style])
    if "both" in styles:
        styles = (styles - {"both"}) | {"symbol", "cloze"}
    unknown = styles - {"symbol", "cloze"}
    if unknown:
        sys.exit(f"Unknown style(s): {', '.join(sorted(unknown))}. Use symbol, cloze or both.")
    return styles


SKIP_TEXT = {
    "no_meaning": "no meaning in Sketchy's search results, even after searching for it by name",
    "no_position": "no position on the sketch in Sketchy's search results",
    "bad_position": "an invalid position on the sketch in Sketchy's search results",
    "cloze_whole": "its meaning is only the term itself, so its Symbol card covers it",
    "cloze_invalid": "a term couldn't be blanked without changing Sketchy's wording",
}


def _has_position(s):
    try:
        return math.isfinite(float(s.get("x"))) and math.isfinite(float(s.get("y")))
    except (TypeError, ValueError):
        return False


def check_inputs(data):
    """Stop before building when a required search step was skipped."""
    problems = []
    for lesson in data["lessons"]:
        owned = [s for s in lesson["symbols"]
                 if not s.get("lesson") or plain(s["lesson"]) == plain(lesson["title"])]
        if len(owned) == 40 and "follow_up_searches" not in lesson:
            problems.append(
                f'{lesson["title"]} has exactly 40 symbols, the most one search returns, so its legend is '
                'probably longer. Run the follow-up searches in SKILL.md step 3.2, add the new symbols, and list '
                'the queries in "follow_up_searches" (an empty list if the follow-ups found nothing new).')
        for s in owned:
            if not clean(s.get("meaning")) and _has_position(s) and not clean(s.get("lookup")):
                problems.append(
                    f'{lesson["title"]}: "{clean(s.get("name"))}" has a position but no meaning. Search once for '
                    f'"{plain(s.get("name"))} {plain(lesson["title"])}", copy the meaning if the result matches '
                    'both the symbol and the lesson, and record that query in "lookup" (leave the meaning empty '
                    'if the search did not return it).')
    if problems:
        print("Stopped before building. Fix these and run the builder again:")
        for p in problems:
            print("  - " + p)
        sys.exit(2)


def collect(data):
    """Validate every symbol once. Returns (cards, skipped, notes) for all output formats.

    cards: list of (kind, lesson, symbol, x, y, text) where text is the cloze text, if any.
    skipped: dict of reason -> list of "Lesson: Symbol" (for the build log).
    notes: per-lesson details for the learner summary, keyed by id(lesson).
    """
    styles = styles_of(data)
    cards = []
    skipped = {
        "No meaning after one lookup": [],
        "No position in the search results": [],
        "Invalid position in the search results": [],
        "Duplicate symbol in the same lesson": [],
        "Belongs to a different lesson": [],
        "Fill-in-the-blank missing or not valid": [],
        "Fill-in-the-blank changes Sketchy's wording": [],
        "Fill-in-the-blank would blank the whole meaning (the Symbol card covers it)": [],
    }
    notes = {}
    seen = set()
    for lesson in data["lessons"]:
        info = notes.setdefault(id(lesson), {"symbols": 0, "symbol": 0, "cloze": 0, "skipped": [],
                                             "no_cloze": [], "recovered": []})
        names = set()
        for s in lesson["symbols"]:
            label = f'{lesson["title"]}: {clean(s.get("name", "?"))}'
            name = plain(s.get("name", "?"))
            owner = s.get("lesson")
            if owner and plain(owner) != plain(lesson["title"]):
                skipped["Belongs to a different lesson"].append(f'{label} (from {owner})')
                continue
            if name not in names:
                names.add(name)
                info["symbols"] += 1
            if s.get("x") is None or s.get("y") is None or str(s.get("x")).strip() == "" or str(s.get("y")).strip() == "":
                skipped["No position in the search results"].append(label)
                info["skipped"].append((name, "no_position"))
                continue
            if not _has_position(s):
                skipped["Invalid position in the search results"].append(label)
                info["skipped"].append((name, "bad_position"))
                continue
            if not clean(s.get("meaning")):
                skipped["No meaning after one lookup"].append(f'{label} (searched: {clean(s.get("lookup"))})')
                info["skipped"].append((name, "no_meaning"))
                continue
            if clean(s.get("lookup")):
                info["recovered"].append(name)
            x, y = float(s["x"]), float(s["y"])
            x, y = min(100, max(0, x)), min(100, max(0, y))
            key = (lesson["url"], name)
            if key in seen:
                skipped["Duplicate symbol in the same lesson"].append(label)
                continue
            seen.add(key)
            if "symbol" in styles:
                cards.append(("symbol", lesson, s, x, y, None))
                info["symbol"] += 1
            if "cloze" in styles:
                text = clean(s.get("cloze"))
                if not valid_cloze(text):
                    skipped["Fill-in-the-blank missing or not valid"].append(label)
                    info["no_cloze"].append((name, "cloze_invalid"))
                elif unclozed(text) != plain(s["meaning"]):
                    skipped["Fill-in-the-blank changes Sketchy's wording"].append(label)
                    info["no_cloze"].append((name, "cloze_invalid"))
                elif not re.search(r"\w", plain(CLOZE_RE.sub("", text))):
                    skipped["Fill-in-the-blank would blank the whole meaning (the Symbol card covers it)"].append(label)
                    info["no_cloze"].append((name, "cloze_whole"))
                else:
                    cards.append(("cloze", lesson, s, x, y, blank_repeats(text)))
                    info["cloze"] += 1
    return cards, {k: v for k, v in skipped.items() if v}, notes


def _names(items):
    items = list(items)
    return items[0] if len(items) == 1 else ", ".join(items[:-1]) + " and " + items[-1]


def learner_summary(data, notes, fmt, out_name):
    """Learner-facing lines built from what was actually written, so every reply reports the same facts."""
    styles = styles_of(data)
    unit = "cards" if fmt == "apkg" else "rows"
    out = [f"**{out_name}**", ""]
    covers = []
    for lesson in data["lessons"]:
        info = notes[id(lesson)]
        title, url = clean(lesson["title"]), clean(lesson["url"])
        length = clean(lesson.get("video_length"))
        head = f"[{title}]({url})" + (f" ({length} video)" if length else "")
        built = []
        if "symbol" in styles:
            built.append(f'{info["symbol"]} Symbol {unit}')
        if "cloze" in styles:
            built.append(f'{info["cloze"]} Fill-in-the-blank {unit}')
        legend = lesson.get("legend_count")
        if legend:
            line = f"- {head}: you picked {info['symbols']} of the sketch's {legend} symbols, giving {' and '.join(built)}."
        else:
            line = f"- {head}: Sketchy returned {info['symbols']} symbols, giving {' and '.join(built)}."
        follow = lesson.get("follow_up_searches")
        total = info["symbols"]
        if follow is not None and (follow or total >= 40) and not legend:
            more = max(0, total - 40)
            n = len(follow)
            line += (f" The first search hit Sketchy's 40-symbol limit, so {n} follow-up search{'es' if n != 1 else ''} "
                     f"found {more} more. A sketch this big may still have a few symbols the searches didn't return.")
        if info["recovered"]:
            line += f" Found by searching for each name: {_names(info['recovered'])}."
        if info["skipped"]:
            line += " Skipped: " + "; ".join(f"{n} ({SKIP_TEXT[r]})" for n, r in info["skipped"]) + "."
        if info["no_cloze"]:
            line += " No Fill-in-the-blank card for " + "; ".join(f"{n} ({SKIP_TEXT[r]})" for n, r in info["no_cloze"]) + "."
        if not info["skipped"] and not legend:
            line += " None were skipped."
        out.append(line)
        cases = lesson.get("cases", [])[:2]
        if cases:
            label = "Related case" if len(cases) == 1 else "Related cases"
            out.append(f"  {label}: " + ", ".join(f"[{clean(c['title'])}]({clean(c['url'])})" for c in cases))
        if lesson.get("image") and len(covers) < 3:
            covers.append(f"![{title}]({clean(lesson['image'])})")
    out.append("")
    out.extend(covers)
    out.append("")
    if fmt == "apkg":
        out.append("Each lesson has its own subdeck under Sketchy, so these cards sit alongside any decks you already have.")
        if "cloze" in styles:
            out.append("In the Fill-in-the-blank cards, I chose which term to blank. You can edit it in Anki.")
        out.append("Open the `.apkg` or use File → Import in Anki. The sketch images need an internet connection.")
        out.append("To drop cards you don't want, select them in Anki's Browse window and choose Cards → Toggle Suspend.")
    elif fmt == "quizlet":
        if "cloze" in styles:
            out.append("In the fill-in-the-blank rows, I chose which term to blank. You can edit it in Quizlet after importing.")
        if "symbol" in styles:
            out.append("Without the sketch, a symbol's name can hint at the answer.")
        out.append('To import: in Quizlet, create a new set and choose Import. Upload the file or paste its contents, '
                   'then set "Tab" between term and definition and "New line" between cards.')
    else:
        out.append('Import the CSV into your app with "Front" and "Back" as the two fields.')
    out.append("")
    out.append("These cards use Sketchy's symbol descriptions word for word. They aren't checked against other "
               "sources, so if something looks off, check the lesson or your course materials.")
    return "\n".join(out)


def anki_models():
    js = "<script>\n" + read("card.js") + "</script>"
    css = read("style.css")
    common = ["SketchImage", "X", "Y"]
    tail = ["Breadcrumb", "LessonURL", "Cases", "LessonTitle", "VideoLength"]
    return {
        MODEL_ID: dict(
            name="Sketchy Symbol", model_type=0, css=css,
            fields=[{"name": n} for n in ["Symbol", "Meaning"] + common + tail],
            templates=[{"name": "Symbol → Meaning", "qfmt": read("front.html") + js,
                        "afmt": read("back.html") + js}]),
        CLOZE_MODEL_ID: dict(
            name="Sketchy Symbol Cloze", model_type=1, css=css,
            fields=[{"name": n} for n in ["Text"] + common + ["Symbol"] + tail],
            templates=[{"name": "Cloze", "qfmt": read("cloze_front.html") + js,
                        "afmt": read("cloze_back.html") + js}]),
    }


def installed_genanki():
    try:
        import genanki
    except ImportError:
        return None
    return genanki


def build_apkg(data, cards, out_path, *, stdlib_only=False):
    models = anki_models()
    lesson_decks = {}
    for lesson in data["lessons"]:
        crumb = clean(lesson["breadcrumb"])
        name = "Sketchy::" + "::".join(p.strip() for p in crumb.split("·")) + "::" + clean(lesson["title"])
        lesson_decks[id(lesson)] = (stable_id(name), name)

    notes = []
    for kind, lesson, s, x, y, text in cards:
        crumb = clean(lesson["breadcrumb"])
        tag = "Sketchy::" + "::".join(p.strip().replace(" ", "_") for p in crumb.split("·") + [clean(lesson["title"])])
        cases = "".join(
            '<a class="tile" href="{}"><span class="ic">{}</span><span class="t"><span class="tt">Try a case: {}</span></span></a>'
            .format(c["url"], STETH, clean(c["title"])) for c in lesson.get("cases", [])[:2])
        name, meaning = clean(s["name"]), clean(s["meaning"])
        pos = [lesson["image"], f"{x:.2f}", f"{y:.2f}"]
        rest = [crumb, lesson["url"], cases, clean(lesson.get("display_title", lesson["title"])),
                clean(lesson.get("video_length", ""))]
        key = (data["program"], lesson["url"], s["name"])
        if kind == "symbol":
            model_id = MODEL_ID
            fields = [name, meaning] + pos + rest
            guid = guid_for("sketchy-anki", *key)
            ordinals = (0,)
        else:
            model_id = CLOZE_MODEL_ID
            fields = [text] + pos + [name] + rest
            guid = guid_for("sketchy-anki-cloze", *key)
            ordinals = sorted({int(n) - 1 for n, _ in CLOZE_RE.findall(text) if int(n) > 0}) or (0,)
        deck_id, _ = lesson_decks[id(lesson)]
        notes.append((deck_id, model_id, guid, fields, tag, ordinals))

    decks = dict(lesson_decks.values())
    out_path = Path(out_path)
    with TemporaryDirectory(dir=out_path.parent) as tmp:
        package = Path(tmp) / "deck.apkg"
        genanki = None if stdlib_only else installed_genanki()
        if genanki is None:
            write_apkg(package, models, decks, notes)
            print("Anki writer: Python standard library.")
        else:
            library_models = {mid: genanki.Model(mid, **model) for mid, model in models.items()}
            library_decks = {did: genanki.Deck(did, name) for did, name in decks.items()}
            for did, mid, guid, fields, tag, _ in notes:
                library_decks[did].add_note(genanki.Note(model=library_models[mid], fields=fields,
                                                        tags=[tag], guid=guid))
            genanki.Package(list(library_decks.values())).write_to_file(package)
            print("Anki writer: genanki.")
        os.replace(package, out_path)



def text_rows(cards):
    """Front/back pairs in plain text for Quizlet and other apps."""
    rows = []
    for kind, lesson, s, x, y, text in cards:
        name, meaning = plain(s["name"]), plain(s["meaning"])
        if kind == "symbol":
            rows.append((f"{name} ({plain(lesson['title'])})", meaning))
            continue
        answer = plain(CLOZE_RE.search(text).group(2))
        front = plain(CLOZE_RE.sub("______", text))
        rows.append((front, f"{answer} ({name})"))
    return rows


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("input")
    ap.add_argument("output")
    ap.add_argument("--format", choices=["apkg", "quizlet", "csv"])
    ap.add_argument("--stdlib-only", action="store_true", help="Use only the bundled Anki writer.")
    args = ap.parse_args()
    fmt = args.format or {".txt": "quizlet", ".csv": "csv"}.get(os.path.splitext(args.output)[1].lower(), "apkg")

    with open(args.input, encoding="utf-8") as f:
        data = json.load(f)
    check_inputs(data)
    cards, skipped, notes = collect(data)

    if fmt == "apkg":
        build_apkg(data, cards, args.output, stdlib_only=args.stdlib_only)
    elif fmt == "quizlet":
        with open(args.output, "w", encoding="utf-8", newline="\n") as f:
            for front, back in text_rows(cards):
                f.write(f"{front}\t{back}\n")
    else:
        with open(args.output, "w", encoding="utf-8", newline="") as f:
            w = csv.writer(f, quoting=csv.QUOTE_ALL)
            w.writerow(["Front", "Back"])
            w.writerows(text_rows(cards))

    lessons = len(data["lessons"])
    print(f"Wrote {args.output} ({fmt}): {len(cards)} cards from {lessons} lesson(s).")
    for reason, items in skipped.items():
        print(f"Skipped ({len(items)}): {reason}")
        for item in items:
            print("  - " + item)
    print()
    print("LEARNER SUMMARY (paste into the reply under the download link; with several files, keep the lesson")
    print("lines from each and the closing lines once):")
    print(learner_summary(data, notes, fmt, os.path.basename(args.output)))


if __name__ == "__main__":
    main()
