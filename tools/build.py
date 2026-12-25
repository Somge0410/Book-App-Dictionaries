"""Baut aus den WikDict-Dateien die kleinen Wörterbücher der App.

Aufruf:  python build.py <Ordner mit den WikDict-Dateien> [fr en es it]

Benötigt je Sprache zwei Dateien von https://download.wikdict.com/dictionaries/sqlite/, etwa fr.sqlite3 und
fr-de.sqlite3. Danach trägt english.py die englischen Bedeutungen ein. Die Daten stammen aus Wiktionary und stehen
unter CC BY-SA.
"""
import collections
import multiprocessing
import os
import re
import sqlite3
import sys
import unicodedata

from formen import forms

HERE = os.path.dirname(os.path.abspath(__file__))
CODE = {"fr": "fra", "en": "eng", "es": "spa", "it": "ita"}

# Müssen zu DictionaryEntry.swift passen.
KINDS = {"noun": 1, "verb": 2, "adjective": 3, "adverb": 4}
MASCULINE, FEMININE, NEUTER = 1, 2, 4
GOOD, VERB_PHRASE, REFLEXIVE, SPECIAL_ARTICLE, PLURAL_ONLY, ENGLISH_GOOD = 1, 2, 4, 8, 16, 32

# Französisch: h aspiré und andere Wörter ohne Apostroph. Spanisch: weibliche Wörter mit "el".
SPECIAL = {
    "fr": """hache hachis hachette haie haillon haillons haine haineux hall halle halles hallebarde halo halte hamac hameau hampe
hamster hanche hand-ball handball handicap handicapé hangar hanneton hantise haras harcèlement hardiesse harem hareng
hargne haricot harnais harpe harpie harpon hasard hâte hausse haut haut-parleur hauteur hautbois havre heaume hennissement
hérisson hernie héron héros herse hêtre heurt hibou hic hideur hiérarchie hippie hobby hochet hockey homard hongrois honte
hoquet horde hors-d’œuvre hors-d'œuvre hotte houblon houe houille houle houppe housse houx hublot huche huée huguenot huit
huitaine huitième hululement hurlement hurluberlu hussard hutte hâle hocquet hold-up hot-dog hit hooligan houspiller havresac
onze onzième oui ouistiti yaourt yacht yoga yéti yen yack uhlan""",
    "es": "agua águila ala alba alga alma ama ancla ansia arca área arma arpa asa asma aspa asta aula ave haba habla hacha hada hambre hampa haya alza arma ánima",
    "en": "", "it": "",
}
PLURAL_WORDS = {
    "fr": """vacances gens mœurs fiançailles funérailles obsèques ténèbres environs alentours honoraires ciseaux lunettes parages
décombres arrhes annales entrailles représailles pourparlers mathématiques condoléances retrouvailles fringues victuailles
broussailles semailles prémices affres confins dépens catacombes cisailles menottes tenailles oreillons épousailles accordailles
vivres frais agissements appointements archives""",
    "es": "vacaciones gafas tijeras afueras alrededores víveres celos cosquillas nupcias enseres modales tinieblas añicos ambages exequias andurriales honorarios",
    "it": "pantaloni occhiali forbici nozze dintorni mutande viveri ferie tenebre esequie redini calzoni bretelle",
    "en": "",
}
# Artikel allein machen aus einem Wort noch keine Wendung.
ARTICLES = {"fr": "le la les l' un une des", "es": "el la los las un una", "it": "il lo la i gli le l' un uno una un'", "en": "the a an"}
# Platzhalter wie in "faire peur à quelqu'un" stehen im Buch durch etwas anderes ersetzt.
PLACEHOLDERS = {
    "fr": "quelqu'un quelqu’un quelque_chose qqn qqch qqn. qqch. … ...",
    "es": "alguien algo … ...", "it": "qualcuno qualcosa qc qn … ...",
    "en": "someone somebody something sb sth … ... someone's somebody's",
}
# Ein Verb mit bloß einem solchen Wort wie "sortir de" ist nur bei gesicherter Übersetzung eine Wendung.
FUNCTION_WORDS = {
    "fr": "à de en d' au aux du des par pour sur sous dans avec sans y ne pas que qu' ce c' s' se l' le la les un une et ou où".split(),
    "es": "a de en con por para sin sobre que no se lo la el los las un una y o al del".split(),
    "it": "a di da in con su per tra fra che non si lo la il i gli le un una e o al del ci ne".split(),
    "en": "the a an of to be it that for with into from at on in by as".split(),
}
# "mon cœur" heißt im Buch meistens "mein Herz". Unsichere Einträge mit diesen Wörtern bleiben draußen.
POSSESSIVES = {
    "fr": "mon ma mes ton ta tes son sa ses notre nos votre vos leur leurs".split(),
    "es": "mi mis tu tus su sus nuestro nuestra nuestros nuestras".split(),
    "it": "mio mia miei mie tuo tua tuoi tue suo sua suoi sue nostro nostra vostro vostra loro".split(),
    "en": "my your his her its our their".split(),
}
REFLEXIVE_WORDS = {"fr": ("se", "s'"), "es": ("se",), "it": ("si", "s'"), "en": ("oneself",)}
JOINED = {"aujourd'hui", "quelqu'un", "quelqu'une", "prud'homme", "presqu'île", "entr'acte", "grand'mère"}
WORD = re.compile(r"[^\W_]+(?:[-\u2010][^\W_]+)*'?")


def tokens(text, language):
    """Zerlegt wie TextToken.swift: "l'été" ergibt im Französischen und Italienischen "l'" und "été"."""
    text = unicodedata.normalize("NFC", text.lower()).replace("’", "'").replace("\u2010", "-")
    if language == "en":
        return re.findall(r"[^\W_]+(?:[-'][^\W_]+)*", text)
    if language == "de":
        return re.findall(r"[^\W_]+(?:-[^\W_]+)*", text)
    # Ein Apostroph ohne Wort dahinter ist ein Anführungszeichen.
    out = [m.group() if text[m.end():m.end() + 1].isalpha() else m.group().rstrip("'") for m in WORD.finditer(text)]
    result = []
    for token in out:
        if result and result[-1].endswith("'") and result[-1] + token in JOINED:
            result[-1] += token
        else:
            result.append(token)
    return result


def clean(translation):
    text = re.sub(r"[\xad\u200b\u200e\u200f]", "", translation)
    text = re.sub(r"\s+", " ", text).strip(" ;,.")
    if not text or len(text) > 60 or text[0] in "-–=[" or not re.search(r"\w", text): return None
    if re.search(r"[\[\]{}<>|=]", text) or not re.search(r"[A-Za-zÄÖÜäöüß]", text): return None
    return text


def phrase(word, language, flags, is_noun, is_good, verbs):
    """Die Bestandteile einer Wendung, nach denen die App im Satz sucht, oder None, wenn sie nichts taugt."""
    parts = tokens(word, language)
    reflexive = [t for t in parts if t in REFLEXIVE_WORDS[language]]
    if parts[0] in REFLEXIVE_WORDS[language] or (language == "en" and reflexive):
        parts = [t for t in parts if t not in REFLEXIVE_WORDS[language]]
        flags |= REFLEXIVE
    if language == "en" and parts[:1] == ["to"]: parts = parts[1:]
    for ending, base in {"es": (("se", ""),), "it": (("si", "e"),)}.get(language, ()):
        if parts and parts[0].endswith("r" + ending) and (parts[0][: -len(ending)] + base) in verbs:
            parts[0] = parts[0][: -len(ending)] + base
            flags |= REFLEXIVE
    placeholders, articles = PLACEHOLDERS[language].split(), ARTICLES[language].split()
    parts = [t for t in parts if t not in placeholders]
    content = [t for t in parts if t not in articles]
    if not content or (len(content) == 1 and not flags & REFLEXIVE): return None, flags
    if not is_good and len(parts) == 2 and parts[0] in POSSESSIVES[language]: return None, flags
    # Englische Nomen sehen oft wie Verben aus: "front of house".
    if flags & REFLEXIVE or (parts[0] in verbs and not is_noun): flags |= VERB_PHRASE
    meaningful = [t for t in content if t not in FUNCTION_WORDS[language]]
    if not meaningful or (flags & VERB_PHRASE and len(meaningful) == 1 and not (is_good or flags & REFLEXIVE)):
        return None, flags
    return parts, flags


def build(args):
    folder, language = args
    code = CODE[language]
    single = sqlite3.connect(f"file:{folder}/{language}.sqlite3?mode=ro", uri=True)
    pair = sqlite3.connect(f"file:{folder}/{language}-de.sqlite3?mode=ro", uri=True)

    kinds, genders, votes, attested = {}, collections.defaultdict(set), collections.defaultdict(collections.Counter), set()
    proper = set()
    for lexentry, written, kind in single.execute("select lexentry, written_rep, part_of_speech from entry"):
        if not written: continue
        attested.add(written)
        if lexentry.startswith(code + "/"):
            kinds[lexentry] = (written, kind)
            if kind == "properNoun": proper.add(written)
            if "masculino" in lexentry: genders[lexentry].add("masculine")
            if "femenino" in lexentry: genders[lexentry].add("feminine")
    for lexentry, written, kind, gender in single.execute(
            "select e.lexentry, e.written_rep, e.part_of_speech, g.gender from gender g join entry e using(lexentry) "
            "where g.gender is not null and e.part_of_speech = 'noun'"):
        if lexentry.startswith(code + "/"): genders[lexentry].add(gender)
        else: votes[written][gender] += 1
    importance = dict(single.execute("select written_rep, max(rel_score) from rep_importance group by 1"))

    def gender_bits(lexentry, word):
        found = genders.get(lexentry) or set()
        if not found and votes.get(word):
            total = sum(votes[word].values())
            found = {g for g, n in votes[word].items() if n / total >= 0.35}
        return sum(bit for name, bit in (("masculine", MASCULINE), ("feminine", FEMININE), ("neuter", NEUTER)) if name in found)

    # (Wort, Wortart, Geschlecht) -> Übersetzungen mit Punkten
    entries = collections.defaultdict(collections.Counter)
    good = set()
    loose = collections.defaultdict(collections.Counter)
    for lexentry, word, translations, score, is_good in pair.execute(
            "select lexentry, written_rep, trans_list, score, is_good from translation"):
        word = word.replace("\xad", "").strip()
        if not word or len(word) > 60 or "(" in word or "#" in word: continue
        items = [t for t in (clean(x) for x in translations.split(" | ")) if t and t.lower() != "u."]
        if not items: continue
        if not lexentry:
            for i, item in enumerate(items): loose[word][item] += (score or 1) - i * 0.01
            continue
        kind = kinds.get(lexentry, (word, None))[1]
        bits = gender_bits(lexentry, word) if kind == "noun" and language != "en" else 0
        key = (word, KINDS.get(kind, 0) if kind != "properNoun" else 5, bits)
        # Die erste Bedeutung in jeder Zeile ist die üblichste.
        for i, item in enumerate(items): entries[key][item] += (score or 1) * (1 - i * 0.05)
        if is_good: good.add(key)

    native = collections.defaultdict(set)
    for written, kind in kinds.values(): native[written].add(KINDS.get(kind, 0))
    by_word = collections.defaultdict(list)
    for key in entries: by_word[key[0]].append(key)
    for word, items in loose.items():
        for item, score in items.items():
            is_noun = item[:1].isupper() and " " not in item
            keys = by_word.get(word, [])
            fitting = [k for k in keys if (k[1] in (1, 5)) == is_noun] or (keys if " " in word else [])
            if not fitting:
                if is_noun: kind = 0 if " " in word else 5 if word in proper else 1
                else: kind = next((k for k in (2, 3, 4) if k in native.get(word, ())), 0)
                key = (word, kind, gender_bits("", word) if kind == 1 and language != "en" else 0)
                by_word[word].append(key)
                fitting = [key]
            for key in fitting: entries[key][item] += min(score, 12) * 0.1

    # Häufige Wörter ohne deutsche Übersetzung: Grundform und Artikel helfen trotzdem.
    known = {(w, k) for w, k, _ in entries}
    for lexentry, (word, kind) in kinds.items():
        number = KINDS.get(kind)
        if number and (word, number) not in known and " " not in word and (importance.get(word) or 0) > 0.55 and word[:1].islower():
            entries[(word, number, gender_bits(lexentry, word) if number == 1 and language != "en" else 0)] = collections.Counter()

    verbs = {w for (w, k) in kinds.values() if k == "verb"}
    given_forms = collections.defaultdict(set)
    if language == "fr":
        for lexentry, form in single.execute("select lexentry, other_written from form where other_written is not null"):
            if lexentry in kinds and " " not in form: given_forms[kinds[lexentry]].add(form)

    special, plurals = set(SPECIAL[language].split()), set(PLURAL_WORDS[language].split())
    path = f"{HERE}/../BookApp/Dictionaries/{language}.dictionary"
    os.makedirs(os.path.dirname(path), exist_ok=True)
    if os.path.exists(path): os.remove(path)
    out = sqlite3.connect(path)
    out.executescript("""
        PRAGMA page_size = 4096;
        CREATE TABLE entry(id INTEGER PRIMARY KEY, word TEXT, kind INTEGER, gender INTEGER, flags INTEGER, rank REAL,
                           translations TEXT, tokens TEXT);
        CREATE TABLE form(form TEXT, entry INTEGER, PRIMARY KEY(form, entry)) WITHOUT ROWID;
        CREATE TABLE phrase(token TEXT, entry INTEGER, PRIMARY KEY(token, entry)) WITHOUT ROWID;
    """)
    names = {v: k for k, v in KINDS.items()}
    count = collections.Counter()
    form_rows, phrases, entry_rows = [], {}, []
    for number, (key, items) in enumerate(sorted(entries.items(), key=lambda kv: kv[0]), 1):
        word, kind, bits = key
        parts = tokens(word, language)
        if not parts: continue
        flags = GOOD if key in good else 0
        translations = []
        for text, _ in items.most_common():
            if text.lower() not in {t.lower() for t in translations}: translations.append(text)
        # Zu Verben gehören keine Nomen wie "Sein" und umgekehrt.
        same_kind = [t for t in translations if " " in t or t[0].isupper() == (kind in (1, 5))]
        if kind and kind <= 5 and same_kind: translations = same_kind
        translations = translations[:8]
        joined = None
        if len(parts) > 1:
            if not translations: continue
            is_noun = kind == 1 or (language == "en" and all(" " not in t and t[0].isupper() for t in translations))
            parts, flags = phrase(word, language, flags, is_noun, bool(flags & GOOD), verbs)
            if not parts: continue
            joined = " ".join(parts)
            phrases[number] = parts
            count["Wendungen"] += 1
        else:
            if word in special: flags |= SPECIAL_ARTICLE
            if word in plurals: flags |= PLURAL_ONLY
            name = names.get(kind)
            found = {f for f in forms(language, word, name) if f in attested}
            if name: found |= given_forms.get((word, name), set())
            found.add(word)
            form_rows += [(f, number) for f in {unicodedata.normalize("NFC", x.lower()).replace("’", "'") for x in found}]
            count["Wörter"] += 1
        entry_rows.append((number, word.replace("'", "’"), kind, bits, flags, round(importance.get(word) or 0, 3), "|".join(translations), joined))
    # Jede Wendung steht nur unter ihrem seltensten Wort. Unter "de" stünden sonst zwölftausend.
    frequency = collections.Counter(t for parts in phrases.values() for t in set(parts))
    phrase_rows = [(min(parts, key=lambda t: (frequency[t], t)), number) for number, parts in phrases.items()]
    out.executemany("insert into entry values(?,?,?,?,?,?,?,?)", entry_rows)
    out.executemany("insert or ignore into form values(?,?)", sorted(form_rows))
    out.executemany("insert or ignore into phrase values(?,?)", sorted(phrase_rows))
    out.commit()
    out.execute("VACUUM")
    out.close()
    return f"{language}: {dict(count)}, {len(form_rows)} Formen, {os.path.getsize(path) / 1e6:.1f} MB"


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    languages = sys.argv[2:] or list(CODE)
    with multiprocessing.Pool(len(languages)) as pool:
        for line in pool.imap_unordered(build, [(sys.argv[1], l) for l in languages]): print(line, flush=True)
