"""Ergänzt die fertigen Wörterbücher um das, was die App braucht, um ein Wort im übersetzten Satz wiederzufinden.

Aufruf:  python context.py [Ordner mit den .dictionary-Dateien]

Läuft als Letztes, nach build.py, english.py und german.py, und braucht nur deren Ergebnis:

- Spalten "more" und "more_english": weitere mögliche Bedeutungen, gefunden über den Umweg einer dritten Sprache.
  "quinte" ist auf Deutsch nur als "Quinte" eingetragen, auf Englisch auch als "coughing fit", und "fit" ist ein
  "Anfall". Viele davon passen nicht. Darum zeigt die App sie nur, wenn sie wirklich im übersetzten Satz stehen.
- Tabelle "word": Wortart und Geschlecht der Wörter in den Zielsprachen, für den Artikel und die Großschreibung und um
  Wörter zu erkennen, die es gar nicht gibt. Bei unregelmäßigen deutschen Formen steht dort auch die Grundform.
- Fehlende regelmäßige Formen wie "secoué" oder "gruñó".
- Übersetzungen in der falschen Wortart: Zu "renfler" gehört "ansteigen" und nicht "Ansteigen".
"""
import collections
import multiprocessing
import os
import re
import shutil
import sqlite3
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
OTHER, NOUN, VERB, ADJECTIVE, ADVERB, PROPER = range(6)
GOOD, SPECIAL_ARTICLE, PLURAL_ONLY = 1, 8, 16
LANGUAGES = ["fr", "es", "it", "en", "de"]
MOST = 10

# Bei diesen Wörtern ist ein zweites Geschlecht veraltet, landschaftlich oder ein ganz anderes, seltenes Wort.
USUAL_GENDER = {
    1: """Mensch Zimt Zug Tag Freitag Hund König Bauer Kaffee Gang Junge Fisch Tee Wolf Fuchs Bruch Hirsch Mund Koks Keks
Bulle Sommer Morgen Ort Sonntag Spargel Grad Mars Chor Kamin Moment Meter Kilometer Zentimeter Liter Quadratmeter Kunde Müller
Golf Bereich Dschungel Funke Graf Flur Service Joghurt Lachs Igel Schmidt Abszess Ziegel Lift Zement Couscous Zufall Mumps
Abscheu Koch Diamant Ekel Mast Titan Pyjama Wirrwarr Lauch Lavendel Tsunami Tank Transit Ausschank Filter Kredit Embryo
Laptop Bariton Pool Stör Husten Fluor Phosphor Drops Radler Äon Kristall Comic Vorsatz Pole Graben Gemahl Gefallen Curry
Braten Dotter Hektar Kehricht Otter Aspik Schock Treff Graph Wecken Bumerang Extrakt Schäfer Kader Gummi Zimmermann Puff
Stift Kater Hasch Salbei Mohair""",
    2: """Welle Wahl Hummel Hefe Fackel Moldau Weise Zwiebel Dame E-Mail Schar Schote Alternative Geisel Bar Kappe Hisbollah
Faust Trüffel Trance Cola Hasel Zucchini Ballerina App Germ Kaki Ersparnis Inka Guerilla Krake Couch Vesper Verwandtschaft
Bedrängnis Beschwernis Mahd Tram Sangria Haspel Rallye Hantel Mühsal Goldammer Gischt Polenta Art Sellerie Paprika""",
    4: """Messer Tor Loch Schild Radio Ding Maß Gehalt Gift Kondom Militär Schmalz Bonbon Lob Plastik Foto Viertel Euter
Heroin Schnitzel Poker Logo Pfand Gangrän Kaugummi Ohm Zepter Taxi Drittel Müsli Pony Mosaik Barometer Sandwich Riff
Thermometer Apfelmus Modul Marzipan Model Koma Radar Kajak Biotop Bauteil Zubehör Sekret Kilo Hinterteil Mus Knäuel Virus
Taxameter Chronometer Monopol Silvester Halfter Level""",
}
USUAL_GENDER = {word: bit for bit, words in USUAL_GENDER.items() for word in words.split()}

# Bei diesen Nomen nennt Wiktionary kein Geschlecht oder WikDict hat es verloren.
MISSING_GENDER = {
    1: """Monat Teller Ellenbogen Bogen Teer Efeu Puder Krill Podcast Suizid Siphon Klick Broccoli Brokkoli Kommerz BH Download
Wrap Cheat Sergeant Auftragnehmer Sauger Greifer Ocker Trafo Thymus Bonito Oktopus Kiefer Unterkiefer Oberkiefer Radiergummi
Asbest Brösel Kundenservice Millimeter Dezimeter Gewahrsam Arbeitsbereich Tätigkeitsbereich Pier Lackmus Häckerling Häcksel
Clickbait Hoodie Kaffeefilter Bauerntrampel Barock Bison Tragant Mostrich Hiob Abnäher Tümmler Prasser Rückprall Zögerer
Reitsattel Bändiger Batholith Dreikönigstag Schlegel Yams Niesel Tartan Rave Getreidebrand Prügel Batzen Adipozyt""",
    2: """SMS Strieme Schleie Phiole Engelwurz Faktura Stirne Zwetschke Brennessel Cellulose Partikel Trachea Klade DNS DNA
Radierung Krakauer Tempera Salsa Diäresis Queue Umkehr Entmutigung Weisheit Alchimie Enzyklopädie""",
    4: """Silo Biskuit Menuett Pogrom Tabernakel Infrarot Cobalt Kobalt Sulfur Bussi Juwel Zölibat Coronavirus Computervirus
Terminal Dekor Atemvolumen Einzelteil Beachvolleyball Spezimen Ketschup Schampon Aldosteron Adenosin Astatin Alkali Lexikon
Türkisch Gequieke Getäfel Weidwerk Equilibrium Makeup Make-up Walrat Estrogen""",
}
MISSING_GENDER = {word: bit for bit, words in MISSING_GENDER.items() for word in words.split()}
ENDINGS = [
    (2, "keit heit schaft tät ung ion enz anz thek".split()), (4, "chen lein ment tum".split()),
    (1, "ismus ling eur ant loge".split()),
]


def bare(text):
    return re.sub(r"^(to|the|an?) ", "", text.strip()).lower()


def split(text):
    return [t for t in (text or "").split("|") if t]


class Data:
    """Alle Einträge aller Wörterbücher, wie sie vor diesem Schritt waren."""

    def __init__(self, folder):
        self.folder = folder
        self.entries = {}
        for language in LANGUAGES:
            db = sqlite3.connect(f"file:{folder}/{language}.dictionary?mode=ro", uri=True)
            columns = [row[1] for row in db.execute("pragma table_info(entry)")]
            english = "english" if "english" in columns else "''"
            self.entries[language] = db.execute(
                f"select id, word, kind, gender, flags, rank, translations, {english}, tokens from entry order by id"
            ).fetchall()
            db.close()
        # Von einem englischen oder deutschen Wort in die andere Sprache, je mit Wortart, Platz und Häufigkeit
        self.to_german, self.to_english = collections.defaultdict(list), collections.defaultdict(list)
        for _, word, kind, _, _, rank, german, _, _ in self.entries["en"]:
            for place, item in enumerate(split(german)):
                self.to_german[bare(word)].append((kind, item, 1 / (1 + 0.3 * place)))
                self.to_english[item.lower()].append((kind, word, 0.8 / (1 + 0.3 * place) * (0.4 + min(rank, 1.5))))
        for _, word, kind, _, _, rank, _, english, _ in self.entries["de"]:
            for place, item in enumerate(split(english)):
                self.to_german[bare(item)].append((kind, word, 0.8 / (1 + 0.3 * place) * (0.4 + min(rank, 1.5))))
                self.to_english[word.lower()].append((kind, item, 1 / (1 + 0.3 * place)))
        self.singular = {}
        self.english_of = collections.defaultdict(set)
        for _, word, kind, _, _, _, _, english, _ in self.entries["de"]:
            if kind == NOUN: self.english_of[word] |= {bare(e) for e in split(english)}
        self.german = self.lexicon()

    def lexicon(self):
        """Deutsche Wörter: Wortarten, Geschlecht, nur Mehrzahl"""
        kinds, genders, plurals = collections.defaultdict(set), collections.defaultdict(dict), set()
        for _, word, kind, gender, flags, _, _, english, tokens in self.entries["de"]:
            if " " in word: continue
            # Orte und Nachnamen sind dort auch Nomen: "das Wels" in Oberösterreich
            is_name = kind == NOUN and all(e == word or not e[:1].islower() for e in split(english)) and split(english)
            kinds[word].add(PROPER if is_name else kind)
            if kind != NOUN or not gender:
                if kind == NOUN and flags & PLURAL_ONLY: plurals.add(word)
                continue
            count = 0.5 if is_name else len(split(english)) or 0.5
            genders[word][gender] = max(genders[word].get(gender, 0), count)
        result = {}
        for word in kinds:
            found = genders.get(word, {})
            most = max(found.values(), default=0)
            bits = 0
            for gender, count in found.items():
                if count * 3 > most: bits |= gender
            if word in USUAL_GENDER and bits & USUAL_GENDER[word]: bits = USUAL_GENDER[word]
            if NOUN in kinds[word] and not bits and word not in plurals: bits = missing_gender(word, kinds)
            result[word] = (kinds[word], bits, word in plurals and not bits)
        # Auch was in den Übersetzungen steht, sind deutsche Wörter.
        for language in ("fr", "es", "it", "en"):
            for _, _, kind, _, _, _, german, _, _ in self.entries[language]:
                for item in split(german):
                    if re.fullmatch(r"[^\W\d_]{3,}", item) and item not in result:
                        kind = NOUN if item[0].isupper() else kind if kind in (VERB, ADJECTIVE, ADVERB) else OTHER
                        result[item] = ({kind}, missing_gender(item, kinds) if kind == NOUN else 0, False)
        self.mark_plurals(result)
        return result

    def mark_plurals(self, result):
        """Eine Mehrzahl ohne eigenes Geschlecht wie "Nachrichten" bekommt "die" und ihre Einzahl als Grundform."""
        bare = {word.lower(): word for word, (kinds, gender, _) in result.items() if NOUN in kinds and not gender}
        db = sqlite3.connect(f"file:{self.folder}/de.dictionary?mode=ro", uri=True)
        for form, word in db.execute("select form, word from form join entry on id = entry where kind = 1 and gender > 0"):
            plural = bare.get(form)
            # "Fremder" ist keine Mehrzahl von "Fremde", sondern dasselbe ohne Artikel.
            if plural and plural != word and not form.endswith("s") and result.get(word, (0, 0))[1] not in (0, 3):
                kinds, _, _ = result[plural]
                result[plural] = (kinds, 0, True)
                self.singular[plural] = word
        db.close()


def missing_gender(word, kinds):
    if word in MISSING_GENDER: return MISSING_GENDER[word]
    for gender, endings in ENDINGS:
        if word.endswith(tuple(endings)) and len(word) > 6: return gender
    # "das Zögern"
    small = word[0].lower() + word[1:]
    return 4 if small.endswith("n") and VERB in kinds.get(small, ()) else 0


def is_same_kind(kind, other):
    return not kind or not other or kind == other or {kind, other} <= {ADJECTIVE, ADVERB}


def fits_german(kind, other, item):
    """Zu Verben gehören keine Nomen und umgekehrt."""
    if kind == OTHER: return True
    if " " in item: return other in (kind, OTHER)
    return item[0].isupper() == (kind in (NOUN, PROPER))


def detour(kind, items, table, is_german):
    scores = collections.Counter()
    for place, item in enumerate(items):
        weight = 1 / (1 + 0.35 * place)
        words = bare(item).split() if is_german else []
        # "coughing fit": Das letzte Wort sagt, was es ist.
        keys = [(bare(item) if is_german else item.lower(), 1)]
        if kind == NOUN and len(words) == 2: keys.append((words[1], 0.3))
        for key, share in keys:
            for other, word, score in table.get(key, ()):
                if is_same_kind(kind, other) and (not is_german or fits_german(kind, other or kind, word)):
                    scores[word] += weight * share * score
    return scores


def more(data, language, word, kind, german, english):
    """Zusätzliche Bedeutungen auf Deutsch und Englisch, die wahrscheinlichsten zuerst"""
    into_german = detour(kind, [word] if language == "en" else english, data.to_german, True)
    into_english = detour(kind, [word] if language == "de" else german, data.to_english, False)

    def best(scores, known):
        known = {bare(t) for t in known}
        found = [t for t, s in scores.most_common(MOST * 2) if s > 0.15 and bare(t) not in known and "|" not in t]
        return found[:MOST]

    return (
        [] if language == "de" else best(into_german, german),
        [] if language == "en" else best(into_english, english),
    )


def readable(item, lexicon):
    """Schreibt ein Nomen so, wie es mit Artikel steht: "der Fremde" statt "Fremder", "der Fuß" statt "Fuss"."""
    if item in lexicon and lexicon[item][1]: return item
    if "ss" in item or "ß" in item:
        for other in (item.replace("ss", "ß"), item.replace("ß", "ss")):
            if other in lexicon and lexicon[other][1]: return other
    if item.endswith(("er", "es")) and len(item) > 4:
        kinds, gender, _ = lexicon.get(item[:-1], ((), 0, False))
        is_adjective = ADJECTIVE in lexicon.get(item[:-2].lower(), ((),))[0]
        # "Junges" ist nicht "der Junge".
        if NOUN in kinds and (gender == 3 or is_adjective and gender in (0, 3 if item.endswith("er") else 4)):
            if not gender: lexicon[item[:-1]] = (kinds, 3 if item.endswith("er") else 4, False)
            return item[:-1]
    return item


def corrected(kind, items, english, data, can_drop):
    """Bringt die Übersetzungen in die richtige Wortart: "Ansteigen" zu "ansteigen" für ein Verb.

    `can_drop` sagt, ob das Wort noch andere Bedeutungen hat. Nur dann fällt weg, was nicht passt.
    """
    lexicon = data.german
    if kind == NOUN:
        # "Lehrer/Lehrerin" sind zwei Wörter.
        parts = [p for i in items for p in (i.split("/") if " " not in i and all(i.split("/")) else [i])]
        items = [readable(p, lexicon) if re.fullmatch(r"[^\W\d_]+", p) and p[0].isupper() else p for p in parts]
    if kind not in (NOUN, VERB, ADJECTIVE, ADVERB): return items
    result, doubtful = [], []
    for item in items:
        if " " in item or not item[0].isalpha() or item[0].isupper() == (kind == NOUN):
            result.append(item)
            continue
        kinds = lexicon.get(item.lower(), ((),))[0]
        if kind == NOUN:
            other = item[0].upper() + item[1:]
            is_noun = NOUN in lexicon.get(other, ((),))[0]
            # "vier" und "hier" bleiben klein. "alt" ist nicht der "Alt", aber "orange" auch die "Orange".
            if OTHER in kinds or ADVERB in kinds and not data.english_of[other] & english: doubtful.append(item)
            elif is_noun and (not kinds or data.english_of[other] & english): result.append(other)
            else: doubtful.append(item)
        elif any(is_same_kind(kind, k) for k in kinds if k): result.append(item.lower())
        else: doubtful.append(item)
    if not result and not can_drop: result = doubtful
    return list(dict.fromkeys(result))


# ---------------------------------------------------------------- Formen

def french_forms(verb):
    if not verb.endswith("er") or verb == "aller" or len(verb) < 5: return []
    stem = verb[:-2]
    soft = stem[:-1] + "ç" if stem.endswith("c") else stem + "e" if stem.endswith("g") else stem
    return [stem + e for e in "ions iez èrent é ée és ées ez".split()] + [
        soft + e for e in "ons ais ait aient ant ai as a âmes âtes ât".split()
    ]


def spanish_forms(verb):
    if len(verb) < 5: return []
    stem, ending = verb[:-2], verb[-2:]
    if ending == "ar":
        # "buscar" wird zu "busqué", "llegar" zu "llegué"
        first = {"c": stem[:-1] + "qu", "g": stem + "u", "z": stem[:-1] + "c"}.get(stem[-1], stem)
        return [first + "é"] + [
            stem + e for e in "aste ó amos asteis aron aba abas ábamos abais aban ando ado ada ados adas".split()
        ]
    if ending not in ("er", "ir", "ír") or stem[-1] in "aeiouáéíóú": return []
    middle = "" if stem.endswith(("ñ", "ll")) else "i"
    return [stem + middle + e for e in "ó eron endo".split()] + [
        stem + e for e in "í iste imos isteis ía ías íamos íais ían ido ida idos idas".split()
    ]


FORMS = {"fr": french_forms, "es": spanish_forms}

# Dieselben Regeln wie in TargetWords.swift. Was sie nicht schaffen, steht in der Tabelle "word".
NOUN_ENDINGS = "|n|e|en|s|es|er|ern|se|sen|nen".split("|")
VERB_ENDINGS = "|t|te|ten|tet|test|st|est|et|ete|eten|e|en|end|ende|enden|ender|endes|er|es|em".split("|")
WITHOUT_UMLAUT = str.maketrans("äöüÄÖÜ", "aouAOU")


def stems(form, endings, shortest):
    for ending in endings:
        if form.endswith(ending) and len(form) - len(ending) >= shortest: yield form[:len(form) - len(ending)]


def is_regular_verb(form, base, verbs):
    for start in ("", "ge"):
        if not form.startswith(start): continue
        for stem in stems(form[len(start):], VERB_ENDINGS, 2):
            found = next((stem + e for e in ("en", "n") if stem + e in verbs), None)
            if found: return found == base
    return False


def is_regular_noun(form, base, nouns):
    for stem in stems(form, NOUN_ENDINGS, 3):
        for word in (stem, stem.translate(WITHOUT_UMLAUT)):
            if word in nouns: return word == base
    return False


PREFIXES = """zusammen zurück zurecht wieder weiter nieder auseinander aneinander entgegen entlang heraus herum herbei hinaus
hinein hindurch herein herab hinab hinauf herauf hinunter herunter hinüber herüber vorbei vorüber voraus voran davon dazu empor
durch hinter miss über unter hoch fort fest nach auf aus bei ein ent emp her hin los mit ver vor weg zer ab an be er um zu
""".split()


def irregular_forms(path, lexicon):
    """Formen wie "schnitt" oder "Kakteen", die sich nicht an der Endung erkennen lassen, mit ihrer Grundform.

    Bei "abgeschnitten" und "zerschnitt" genügt "geschnitten" und "schnitt", die Vorsilbe nimmt die App selbst ab.
    """
    verbs = {w for w, (kinds, _, _) in lexicon.items() if VERB in kinds}
    nouns = {w for w, (kinds, _, _) in lexicon.items() if NOUN in kinds}

    def is_prefixed(word):
        return any(word.startswith(p) and word[len(p):] in verbs for p in PREFIXES)

    db = sqlite3.connect(f"file:{path}?mode=ro", uri=True)
    result = {}
    for form, word, kind in db.execute(
            "select form, word, kind from form join entry on id = entry "
            "where kind in (1, 2) and rank > 0.3 and tokens is null order by rank desc"):
        if not form.isalpha() or not word.isalpha(): continue
        if kind == VERB:
            stem = word[:-2] if word.endswith("en") else word[:-1]
            # "schnittestem" steht zwar in der Formentabelle, ist aber keine Form, die jemand schreibt.
            if form in result or form.startswith((stem, "ge" + stem)) or re.search("st(e[mnrs]?)$|[dt]e[mrs]$", form): continue
            if word not in verbs or is_prefixed(word) or is_regular_verb(form, word, verbs): continue
            result[form] = word
        else:
            form = form[:1].upper() + form[1:]
            if form in result or form in nouns or word not in nouns or "ß" in form and "ß" not in word: continue
            if not is_regular_noun(form, word, nouns): result[form] = word
    db.close()
    # Davon gibt es nur wenige, und sie enden wie die ausgelassenen Formen.
    for form in "musste wusste".split(): result[form] = {"m": "müssen", "w": "wissen"}[form[0]]
    return result


# ---------------------------------------------------------------- Schreiben

def nouns(data, language):
    """Nomen einer Sprache mit Artikel: Geschlecht und Merkmale wie in `entry`"""
    found = {}
    for _, word, kind, gender, flags, rank, _, _, tokens in data.entries[language]:
        if kind != NOUN or not gender or tokens or " " in word: continue
        known = found.get(word.lower())
        if known is None or rank > known[2]: found[word.lower()] = (gender, flags & (SPECIAL_ARTICLE | PLURAL_ONLY), rank)
    return found


def add(args):
    folder, language = args
    data = Data(folder)
    # Erst wenn alle gelesen haben, wird ersetzt, siehe unten.
    path = f"{folder}/{language}.neu"
    shutil.copyfile(f"{folder}/{language}.dictionary", path)
    db = sqlite3.connect(path)
    columns = [row[1] for row in db.execute("pragma table_info(entry)")]
    for name in ("english", "more", "more_english"):
        if name not in columns: db.execute(f"ALTER TABLE entry ADD COLUMN {name} TEXT NOT NULL DEFAULT ''")
    changes, count = [], collections.Counter()
    # Welche Wortarten eines Wortes eine deutsche Übersetzung haben
    translated = collections.defaultdict(set)
    for number, word, _, _, _, _, german, _, _ in data.entries[language]:
        if german: translated[word.lower()].add(number)
    for number, word, kind, _, flags, rank, german, english, tokens in data.entries[language]:
        items = split(german)
        into_german, into_english = more(data, language, word, kind, items, split(english))
        if language != "de":
            glosses = {bare(word)} if language == "en" else {bare(e) for e in split(english)}
            fixed = corrected(kind, items, glosses, data, bool(translated[word.lower()] - {number}))
            count["berichtigt"] += fixed != items
            items = fixed
            into_german = [t for t in into_german if t.lower() not in {i.lower() for i in items}]
        # Seltene Wendungen und Namen brauchen das nicht, das spart Platz.
        if kind == PROPER or tokens and kind == OTHER and not items: into_german = into_english = []
        count["mehr"] += bool(into_german)
        count["mehr englisch"] += bool(into_english)
        changes.append(("|".join(items), "|".join(into_german), "|".join(into_english), number))
    db.executemany("update entry set translations = ?, more = ?, more_english = ? where id = ?", changes)
    if language == "de":
        missing = [
            (data.german[word][1], number) for number, word, kind, gender, flags, _, _, _, tokens in data.entries["de"]
            if kind == NOUN and not gender and not tokens and not flags & PLURAL_ONLY and data.german.get(word, (0, 0))[1]
        ]
        db.executemany("update entry set gender = ? where id = ?", missing)
        count["Artikel"] = len(missing)

    if language in FORMS:
        known = {form for form, in db.execute("select form from form")}
        rows = set()
        for number, word, kind, _, _, _, _, _, tokens in data.entries[language]:
            if kind == VERB and not tokens and " " not in word:
                rows |= {(form, number) for form in FORMS[language](word.lower())}
        count["neue Formen"] = len({form for form, _ in rows} - known)
        db.executemany("insert or ignore into form values(?,?)", sorted(rows))

    db.executescript("""
        DROP TABLE IF EXISTS word;
        CREATE TABLE word(language TEXT, word TEXT, kinds INTEGER, gender INTEGER, flags INTEGER,
                          base TEXT, PRIMARY KEY(language, word)) WITHOUT ROWID;
    """)
    rows = []
    if language != "de":
        irregular = irregular_forms(f"{folder}/de.dictionary", data.german)
        for word, (kinds, gender, is_plural) in data.german.items():
            base = irregular.pop(word, None) or data.singular.get(word)
            rows.append(("de", word, sum(1 << k for k in kinds), gender, PLURAL_ONLY if is_plural else 0, base))
        rows += [("de", form, 0, 0, 0, base) for form, base in irregular.items()]
        count["unregelmäßig"] = len(irregular)
    for other in ("fr", "es", "it"):
        if other == language: continue
        rows += [(other, word, 1 << NOUN, gender, flags, None) for word, (gender, flags, _) in nouns(data, other).items()]
    db.executemany("insert into word values(?,?,?,?,?,?)", sorted(rows, key=lambda row: row[:2]))
    db.commit()
    db.execute("VACUUM")
    db.close()
    return f"{language}: {dict(count)}, {len(rows)} Wörter, {os.path.getsize(path) / 1e6:.1f} MB"


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    folder = sys.argv[1] if len(sys.argv) > 1 else f"{HERE}/../BookApp/Dictionaries"
    with multiprocessing.Pool(len(LANGUAGES)) as pool:
        for line in pool.imap_unordered(add, [(folder, l) for l in LANGUAGES]): print(line, flush=True)
    for language in LANGUAGES: os.replace(f"{folder}/{language}.neu", f"{folder}/{language}.dictionary")
