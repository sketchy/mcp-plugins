"""Write a legacy Anki package using Python's standard library only."""

from contextlib import closing
from hashlib import sha256
import json
import sqlite3
from time import time_ns
from zipfile import ZIP_DEFLATED, ZipFile


# Match genanki's existing GUID encoding so the same notes can be re-imported.
GUID_ALPHABET = "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789!#$%&()*+,-./:;<=>?@[]^_`{|}~"

SCHEMA = """
CREATE TABLE col (
    id INTEGER PRIMARY KEY, crt INTEGER NOT NULL, mod INTEGER NOT NULL,
    scm INTEGER NOT NULL, ver INTEGER NOT NULL, dty INTEGER NOT NULL,
    usn INTEGER NOT NULL, ls INTEGER NOT NULL, conf TEXT NOT NULL,
    models TEXT NOT NULL, decks TEXT NOT NULL, dconf TEXT NOT NULL, tags TEXT NOT NULL
);
CREATE TABLE notes (
    id INTEGER PRIMARY KEY, guid TEXT NOT NULL, mid INTEGER NOT NULL,
    mod INTEGER NOT NULL, usn INTEGER NOT NULL, tags TEXT NOT NULL,
    flds TEXT NOT NULL, sfld INTEGER NOT NULL, csum INTEGER NOT NULL,
    flags INTEGER NOT NULL, data TEXT NOT NULL
);
CREATE TABLE cards (
    id INTEGER PRIMARY KEY, nid INTEGER NOT NULL, did INTEGER NOT NULL,
    ord INTEGER NOT NULL, mod INTEGER NOT NULL, usn INTEGER NOT NULL,
    type INTEGER NOT NULL, queue INTEGER NOT NULL, due INTEGER NOT NULL,
    ivl INTEGER NOT NULL, factor INTEGER NOT NULL, reps INTEGER NOT NULL,
    lapses INTEGER NOT NULL, left INTEGER NOT NULL, odue INTEGER NOT NULL,
    odid INTEGER NOT NULL, flags INTEGER NOT NULL, data TEXT NOT NULL
);
CREATE TABLE revlog (
    id INTEGER PRIMARY KEY, cid INTEGER NOT NULL, usn INTEGER NOT NULL,
    ease INTEGER NOT NULL, ivl INTEGER NOT NULL, lastIvl INTEGER NOT NULL,
    factor INTEGER NOT NULL, time INTEGER NOT NULL, type INTEGER NOT NULL
);
CREATE TABLE graves (usn INTEGER NOT NULL, oid INTEGER NOT NULL, type INTEGER NOT NULL);
CREATE INDEX ix_notes_usn ON notes (usn);
CREATE INDEX ix_notes_csum ON notes (csum);
CREATE INDEX ix_cards_usn ON cards (usn);
CREATE INDEX ix_cards_nid ON cards (nid);
CREATE INDEX ix_cards_sched ON cards (did, queue, due);
CREATE INDEX ix_revlog_usn ON revlog (usn);
CREATE INDEX ix_revlog_cid ON revlog (cid);
"""

DECK_CONFIG = {
    "id": 1, "name": "Default", "mod": 0, "usn": 0, "dyn": False,
    "maxTaken": 60, "autoplay": True, "timer": 0, "replayq": True,
    "new": {"delays": [1, 10], "ints": [1, 4, 7], "initialFactor": 2500,
            "separate": True, "order": 1, "perDay": 20, "bury": True},
    "rev": {"perDay": 200, "ease4": 1.3, "ivlFct": 1, "maxIvl": 36500,
            "bury": True, "hardFactor": 1.2},
    "lapse": {"delays": [10], "mult": 0, "minInt": 1, "leechFails": 8, "leechAction": 0},
}


def guid_for(*parts):
    digest = sha256("__".join(parts).encode("utf-8")).digest()
    number = int.from_bytes(digest[:8], "big")
    digits = []
    while number:
        number, digit = divmod(number, len(GUID_ALPHABET))
        digits.append(GUID_ALPHABET[digit])
    return "".join(reversed(digits))


def deck_metadata(deck_id, name, stamp):
    return {
        "id": deck_id, "name": name, "mod": stamp, "usn": -1, "conf": 1, "dyn": 0,
        "desc": "", "collapsed": False, "browserCollapsed": False,
        "extendNew": 0, "extendRev": 0, "lrnToday": [0, 0],
        "newToday": [0, 0], "revToday": [0, 0], "timeToday": [0, 0],
    }


def model_metadata(model_id, model, deck_id, stamp):
    fields = [dict(field, ord=index, font="Liberation Sans", size=20, media=[],
                   rtl=False, sticky=False) for index, field in enumerate(model["fields"])]
    templates = [dict(template, ord=index, did=None, bqfmt="", bafmt="", bfont="", bsize=0)
                 for index, template in enumerate(model["templates"])]
    required = [1, 2, 3] if model["model_type"] else [2, 3, 4]
    return {
        "id": str(model_id), "name": model["name"], "type": model["model_type"],
        "css": model["css"], "did": deck_id, "mod": stamp, "usn": -1,
        "sortf": 0, "flds": fields, "tmpls": templates, "tags": [], "vers": [],
        "req": [[0, "any", required]], "latexsvg": False,
        "latexPre": "\\documentclass[12pt]{article}\n\\begin{document}\n",
        "latexPost": "\\end{document}",
    }


def write_apkg(path, models, decks, notes):
    """Write a collection.anki2 and its empty media map into an APKG ZIP."""
    milliseconds = time_ns() // 1_000_000
    stamp = milliseconds // 1000
    db_path = path.with_suffix(".anki2")
    deck_json = {did: deck_metadata(did, name, stamp) for did, name in decks.items()}
    deck_json.setdefault(1, deck_metadata(1, "Default", stamp))
    model_decks = {mid: did for did, mid, _, _, _, _ in notes}
    model_json = {mid: model_metadata(mid, models[mid], did, stamp) for mid, did in model_decks.items()}
    first_deck = next(iter(decks), 1)
    config = {"activeDecks": [first_deck], "curDeck": first_deck,
              "curModel": next(iter(model_json), None), "newSpread": 0,
              "nextPos": 1 + sum(len(ords) for _, _, _, _, _, ords in notes),
              "sortType": "noteFld", "sortBackwards": False, "addToCur": True}

    with closing(sqlite3.connect(db_path)) as db, db:
        db.executescript(SCHEMA)
        db.execute("INSERT INTO col VALUES (1, ?, ?, ?, 11, 0, 0, 0, ?, ?, ?, ?, '{}')",
                   (stamp, milliseconds, milliseconds, json.dumps(config), json.dumps(model_json),
                    json.dumps(deck_json), json.dumps({1: DECK_CONFIG})))
        next_id = milliseconds
        due = 1
        for did, mid, guid, fields, tag, ordinals in notes:
            note_id = next_id
            next_id += 1
            db.execute("INSERT INTO notes VALUES (?, ?, ?, ?, -1, ?, ?, ?, 0, 0, '')",
                       (note_id, guid, mid, stamp, f" {tag} ", "\x1f".join(fields), fields[0]))
            for ordinal in ordinals:
                db.execute("INSERT INTO cards VALUES (?, ?, ?, ?, ?, -1, 0, 0, ?, 0, 0, 0, 0, 0, 0, 0, 0, '')",
                           (next_id, note_id, did, ordinal, stamp, due))
                next_id += 1
                due += 1

    with ZipFile(path, "w", compression=ZIP_DEFLATED) as archive:
        archive.write(db_path, "collection.anki2")
        archive.writestr("media", "{}")
