#!/usr/bin/env python3
"""List every lesson in one or more Sketchy chapters, from a saved `list_catalog` result.

Usage (run this file by its full path inside the skill folder):
    python chapter_lessons.py catalog.txt "Biostatistics & Data"
    python chapter_lessons.py catalog.txt "Cell Wall & Membrane-Active Antibiotics" "Inhibitors of Bacterial Protein Synthesis"
    python chapter_lessons.py catalog.txt "Vasculature" --course "Anatomy"
    python chapter_lessons.py catalog.txt "Biostatistics & Data" --json

catalog.txt is the full text `list_catalog` returned (lesson rows look like
"- [Title](lesson URL) | img: cover URL" under "## Course" and "### Chapter" headings).

Prints each chapter as "Course › Chapter: N lessons" followed by every lesson as a Markdown link, in catalog
order, ready to paste into the confirmation message. When a chapter name appears under more than one course,
every match is printed so the right one can be chosen (or narrowed with --course). When a name matches no
chapter, prints the closest chapter names and exits with status 1.
"""
import argparse
import json
import re
import sys

ROW = re.compile(r"^- \[(.+?)\]\((\S+?)\)(?:\s*\|\s*img:\s*(\S+))?")


def parse(path):
    chapters = []                      # (course, chapter, [lesson dicts]) in catalog order
    course = None
    in_lessons = False
    with open(path, encoding="utf-8") as f:
        for line in f:
            line = line.rstrip("\n")
            if line.startswith("# "):
                in_lessons = line.upper().startswith("# LESSONS")
                continue
            if not in_lessons:
                continue
            if line.startswith("## "):
                course = line[3:].strip()
            elif line.startswith("### "):
                chapters.append((course, line[4:].strip(), []))
            else:
                m = ROW.match(line.strip())
                if m and chapters:
                    chapters[-1][2].append({"title": m.group(1), "url": m.group(2), "cover": m.group(3) or ""})
    return chapters


def norm(text):
    return re.sub(r"\s+", " ", text).strip().casefold()


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("catalog")
    ap.add_argument("chapters", nargs="+")
    ap.add_argument("--course", help="Only chapters under this course")
    ap.add_argument("--json", action="store_true", help="Print JSON instead of Markdown")
    args = ap.parse_args()

    chapters = parse(args.catalog)
    if not chapters:
        sys.exit("No lesson chapters found. Pass the full list_catalog text, including its '# LESSONS' heading.")
    found, missing = [], []
    for wanted in args.chapters:
        hits = [c for c in chapters if norm(c[1]) == norm(wanted)
                and (not args.course or norm(c[0] or "") == norm(args.course))]
        if hits:
            found.extend(hits)
        else:
            missing.append(wanted)

    if missing:
        for wanted in missing:
            words = set(norm(wanted).split())
            close = sorted({f"{c[0]} › {c[1]}" for c in chapters
                            if norm(wanted) in norm(c[1]) or words & set(norm(c[1]).split())})
            print(f'No chapter named "{wanted}". Closest chapters:' if close else f'No chapter named "{wanted}".')
            for name in close[:15]:
                print("  - " + name)
        sys.exit(1)

    if args.json:
        print(json.dumps([{"course": c, "chapter": ch, "lessons": ls} for c, ch, ls in found], ensure_ascii=False, indent=1))
        return
    names = [norm(ch) for _, ch, _ in found]
    for course, chapter, lessons in found:
        if names.count(norm(chapter)) > 1:
            print(f"(\"{chapter}\" appears under more than one course; use the one the learner means.)")
        print(f"{course} › {chapter}: {len(lessons)} lesson{'s' if len(lessons) != 1 else ''}")
        for lesson in lessons:
            print(f"- [{lesson['title']}]({lesson['url']})")
        print()
    if len(found) > 1:
        print(f"Total: {sum(len(ls) for _, _, ls in found)} lessons in {len(found)} chapters")


if __name__ == "__main__":
    main()
