"""Baut das deutsche Wörterbuch der App mit englischen Bedeutungen.

Aufruf:  python german.py <Ordner mit de.sqlite3 und de-en.sqlite3>

Beide Dateien gibt es auf https://download.wikdict.com/dictionaries/sqlite/. Anders als bei den übrigen Sprachen
(build.py) stehen die gebeugten Formen vollständig in den Daten, auch die getrennten wie "gibt auf". en.dictionary muss
schon gebaut sein, denn es verrät die Wortart englischer Bedeutungen.
"""
import collections
import os
import re
import sqlite3
import sys
import unicodedata

from build import ENGLISH_GOOD, FEMININE, HERE, MASCULINE, NEUTER, PLURAL_ONLY, REFLEXIVE, VERB_PHRASE, tokens
from english import clean

NOUN, VERB, ADJECTIVE, ADVERB, NAME = 1, 2, 3, 4, 5
GENDERS = {"masculine": MASCULINE, "feminine": FEMININE, "neuter": NEUTER}
PRONOUNS = {"sich", "mich", "dich", "uns", "euch", "mir", "dir"}
# Platzhalter wie in "jemandem auf die Nerven gehen" stehen im Buch durch etwas anderes ersetzt.
PLACEHOLDERS = set("""jemand jemanden jemandem jemandes jmd jmdn jmdm jmds etwas etw einander irgendwo irgendwohin
irgendwas irgendwie""".split())
ARTICLES = set("der die das den dem des ein eine einen einem einer eines".split())
FUNCTION_WORDS = ARTICLES | set("""an auf aus bei durch für gegen hinter in ins im mit nach neben ohne über um unter von vom
vor vorm zu zum zur zwischen am ans aufs beim nicht es sein seine seinen seinem seiner seines und oder wie als so da ab
sein haben werden machen tun gehen kommen""".split())
# Nur im Plural gebräuchlich. Der Artikel ist "die", ein Geschlecht hat das Wort dann nicht.
PLURAL_WORDS = set("""Eltern Leute Ferien Geschwister Kosten Möbel Lebensmittel Großeltern Alimente Masern Röteln Pocken
Spesen Trümmer Gebrüder Eheleute Zinsen Spaghetti Wehen Ränke Einkünfte Finanzen Memoiren Streitkräfte Shorts Jeans
Unkosten Gliedmaßen Genitalien Eingeweide Habseligkeiten Umtriebe Machenschaften Personalien Naturalien Chemikalien
Schwiegereltern Pflegeeltern Adoptiveltern Urgroßeltern Hauptleute Landsleute Kaufleute Fachleute Seeleute Bergleute
Feuerwehrleute Zimmerleute Fuhrleute Edelleute Bettelleute Landleute Tropen Wirren Honoratioren Annalen Flitterwochen
Allüren Mätzchen Tantiemen Überreste Fisimatenten Niederlande""".split())

# Geläufige Wörter und Wendungen, zu denen in den Daten die englische Bedeutung fehlt oder daneben liegt.
EXTRA = """
das = the|that|which
dem = the|to the|whom
den = the|whom
des = of the
solcher = such
mancher = some|many a
sich freuen = be happy|be glad|be pleased|look forward to|rejoice
sich ärgern = be annoyed|get angry|be upset
sich erschrecken = be startled|be frightened|get a fright
sich fürchten = be afraid|fear|dread
sich wundern = be surprised|wonder|marvel
sich erinnern = remember|recall
sich fühlen = feel
sich entscheiden = decide
sich treffen = meet
sich umdrehen = turn around|turn round
sich befinden = be located|be
sich verlieben = fall in love
sich schämen = be ashamed
sich langweilen = be bored
sich waschen = wash|wash oneself
sich lohnen = be worth it|be worthwhile|pay off
sich weigern = refuse
sich wehren = defend oneself|fight back|resist
sich irren = be mistaken|be wrong
sich benehmen = behave
sich verbeugen = bow
sich räuspern = clear one's throat
sich ausruhen = rest|have a rest
sich ekeln = be disgusted
sich hinsetzen = sit down
sich anziehen = get dressed|dress
sich ausziehen = get undressed|undress
sich umsehen = look around|look round
sich unterhalten = talk|chat|converse
sich verirren = get lost
sich einbilden = imagine
sich leisten = afford
sich ansehen = look at|watch
sich anhören = sound|listen to
sich wenden = turn to|turn|address
sich aufregen = get upset|get worked up
sich öffnen = open
sich schließen = close
sich werfen = throw oneself
sich lehnen = lean
sich stützen = lean on|lean|be based on
sich legen = lie down|die down
sich erheben = rise|get up|stand up
sich halten = hold|keep|last
sich nähern = approach|come closer
sich geben = behave|act
sich lassen = can be|let oneself
sich verlassen = rely on|trust|count on
sich übernehmen = overdo it|take on too much
sich vergehen = commit an offence|violate
es gibt [es geben] = there is|there are
Angst haben = be afraid|be scared
Hunger haben = be hungry
Durst haben = be thirsty
recht haben = be right
unrecht haben = be wrong
Platz nehmen = take a seat|have a seat|sit down
Abschied nehmen = say goodbye|take one's leave
in Angriff nehmen = tackle
in Anspruch nehmen = make use of|take up
in Kauf nehmen = accept|put up with
leid tun = be sorry|feel sorry for
weh tun = hurt|ache
zur Verfügung stellen = provide|make available
Bescheid sagen = let know|tell
Bescheid wissen = know|be informed
im Stich lassen = let down|leave in the lurch|abandon
in Ruhe lassen = leave alone|leave in peace
Rücksicht nehmen = be considerate|show consideration
zu Hause = at home
nach Hause = home
auf einmal = suddenly|all at once
immer wieder = again and again|time and again
nach und nach = gradually|little by little
hin und her = back and forth|to and fro
hin und wieder = now and then|every now and then
auf und ab = up and down
nicht mehr = no longer|not anymore
noch nicht = not yet
noch nie = never before|never
gar nicht = not at all
überhaupt nicht = not at all
gar nichts = nothing at all
so gut wie = practically|as good as
von Zeit zu Zeit = from time to time
sich Sorgen machen = worry|be worried
eine Rolle spielen = play a role|matter
den Kopf schütteln = shake one's head
mit den Schultern zucken = shrug|shrug one's shoulders
mit den Achseln zucken = shrug|shrug one's shoulders
die Achseln zucken = shrug|shrug one's shoulders
die Stirn runzeln = frown
in der Nähe = nearby|near
aus Versehen = by mistake|accidentally
mit Absicht = on purpose|intentionally
auf jeden Fall = in any case|definitely
auf keinen Fall = under no circumstances|by no means
ums Leben kommen = die|lose one's life|be killed
zu Ende = over|finished
zu Fuß = on foot
am Leben = alive
zum ersten Mal = for the first time
zum letzten Mal = for the last time
vor kurzem = recently|a short time ago
seit langem = for a long time
ohne weiteres = easily|without further ado
spazieren gehen = go for a walk|take a walk|walk
kennen lernen = get to know|meet
schlafen gehen = go to bed|go to sleep
ins Bett gehen = go to bed
einen Blick werfen = take a look|glance
zur Welt kommen = be born
zur Welt bringen = give birth to
Schlange stehen = queue|stand in line
in Ohnmacht fallen = faint|pass out
in Frage kommen = be possible|be an option
in Frage stellen = question|call into question
aufs Spiel setzen = risk|put at risk
Lust haben = feel like|want
Glück haben = be lucky
Pech haben = be unlucky|have bad luck
Mitleid haben = feel sorry for|pity
eine Frage stellen = ask a question
im Begriff sein = be about to
dabei sein = be there|be present|be about to
den Laufpass geben = ditch|jilt|dump
ins Leben rufen = found|create|initiate
unter die Lupe nehmen = scrutinize|examine closely
unter Druck setzen = put pressure on|pressurize
rückgängig machen = undo|cancel|revoke
auf Nimmerwiedersehen = never to be seen again|for good
schweren Herzens = with a heavy heart|reluctantly
leichten Herzens = with a light heart
in den Schatten stellen = eclipse|overshadow|outshine
auf und davon = up and away|gone
sein Eigen nennen = own|call one's own
in Atem halten = keep on edge|keep busy
aus dem Rahmen fallen = be out of the ordinary|be unusual
in den Raum stellen = bring up|raise
im Ganzen = on the whole|altogether|whole
es faustdick hinter den Ohren haben = be sly|be crafty
am Boden zerstört sein = be devastated|be shattered
in den Clinch gehen = have an argument|have a fight
übers Ohr hauen = rip off|cheat|pull a fast one on
nicht der Rede wert sein = not be worth mentioning
schwedische Gardinen = prison bars
man hat schon Pferde kotzen sehen = anything can happen|stranger things have happened
von wannen = from where|whence
in die Wege leiten = arrange|get under way|initiate
straßauf, straßab = up and down the streets
türein, türaus = from door to door
aus Daffke = out of defiance|for fun
verantwortlich zeichnen = be responsible
gegangen werden = get fired|be fired
nicht ganz bei Trost sein = be out of one's mind
der springende Punkt = crucial point|crux
landauf, landab = all over the country
dicht an dicht = close together
dicht machen = close|close down
auf die Nerven gehen = get on someone's nerves|annoy|bother
das Maul halten = shut up
die Klappe halten = shut up
den Löffel abgeben = kick the bucket|die
ins Gras beißen = bite the dust|kick the bucket
"""

EXTRA_WORDS = {line.split(" = ")[0].split(" [")[0] for line in EXTRA.strip().splitlines()}

# In WikDict steht hier eine seltene Bedeutung vorn, "matter" für "ankommen".
USUAL = {
    "ankommen": "arrive", "vorstellen": "introduce", "aufhören": "stop", "ansehen": "look at", "nachdenken": "think",
    "anziehen": "put on",
}

# Zu diesen Wörtern fehlen in den Daten die gebeugten Formen.
PRONOUN_FORMS = """
ein:ein kein:kein mein:mein dein:dein sein:sein ihr:ihr unser:unser unsr:unser euer:euer eur:euer dies:dieser jen:jener
jed:jeder welch:welcher solch:solcher manch:mancher ander:anderer andr:anderer einig:einige mehrer:mehrere beid:beide
all:all viel:viel wenig:wenig derselb:derselbe
"""


def kind_of(name):
    if name in ("Substantiv",): return NOUN
    if name in ("Verb", "Hilfsverb"): return VERB
    if name in ("Adjektiv", "Partizip_I", "Partizip_II"): return ADJECTIVE
    if name.lower().endswith("adverb"): return ADVERB
    if name in ("Eigenname", "Toponym", "Nachname", "Vorname", "Straßenname"): return NAME
    return 0


SKIPPED = re.compile("fix|Gebundenes|grundwort|Abkürzung|Komparativ|Superlativ|Deklin|Konjug|Buchstabe|Schriftzeichen")


def lower(text):
    return unicodedata.normalize("NFC", text.lower())


def spellings(form):
    """Vor 1996 schrieb man "daß" und "Fluß", in der Schweiz schreibt man "Strasse"."""
    result = {form, re.sub(r"ss(?![aeiouäöüy])", "ß", form)}
    if "ß" in form: result.add(form.replace("ß", "ss"))
    return result


def read_forms(source, wanted):
    """Je Eintrag die Formen aus einem Wort und die getrennten wie ("gibt", "auf")."""
    single, separated, adjectival = collections.defaultdict(set), collections.defaultdict(set), set()
    reflexive = set()
    query = """select distinct lexentry, other_written from form
               where lexentry >= 'deu/' and lexentry < 'deu0' and other_written is not null
                 and length(other_written) < 50 and other_written not like '% % % %'"""
    for lexentry, written in source.execute(query):
        if lexentry not in wanted: continue
        word, kind = wanted[lexentry]
        parts = re.sub(r"[()…!]", " ", written).split()
        if not parts: continue
        if kind == VERB:
            # Überschriften der Tabelle wie "Präsens" und zusammengesetzte Zeiten wie "habe gegriffen"
            if any(p[0].isupper() or p[0].isdigit() for p in parts): continue
            if len(parts) == 2 and parts[1] == "sich" and parts[0] == word: reflexive.add(lexentry)
            rest = [p for p in parts if p not in PRONOUNS]
            if len(rest) == 1: single[lexentry].add(rest[0])
            elif len(rest) == 2 and word.startswith(rest[1]) and len(word) > len(rest[1]) + 2 and rest[0] != "zu":
                separated[lexentry].add((rest[0], rest[1]))
        else:
            if kind == NOUN and written == "ein " + word and word.endswith(("er", "es")): adjectival.add(lexentry)
            if parts[-1][0].isalpha() and " " not in word: single[lexentry].add(parts[-1])
    return single, separated, adjectival, reflexive


def without_fragments(items, kind, word, english_kinds):
    """Wiktionary verlinkt manche Bedeutung Wort für Wort: "be | annoyed" ist "be annoyed"."""
    if kind != VERB or not {"be", "get", "become"} & set(items) or word in ("sein", "werden", "bekommen", "kriegen"):
        return items
    describing = [t for t in items if english_kinds.get(t) and VERB not in english_kinds[t] and ADJECTIVE in english_kinds[t]]
    if not describing: return items
    return [("be " + t if t in describing else t) for t in items if t not in ("be", "get", "become", "of", "by", "at", "to")]


def phrase(word, kind, is_good, verbs):
    """Die Bestandteile einer Wendung, nach denen die App im Satz sucht, oder None. Ein Verb steht zuletzt."""
    parts, flags = tokens(word, "de"), 0
    if "sich" in parts and parts[-1] in verbs:
        parts = [t for t in parts if t != "sich"]
        flags |= REFLEXIVE
    parts = [t for t in parts if t not in PLACEHOLDERS]
    if not parts: return None, flags
    if parts[-1] in verbs and kind != NOUN and word.split()[-1][0].islower(): flags |= VERB_PHRASE
    if len(parts) == 1 and not flags & REFLEXIVE: return None, flags
    if word in EXTRA_WORDS: return parts, flags
    # "denken an" oder "mit jemandem gehen": Verb und Präposition stehen in vielen Sätzen nur zufällig beieinander.
    others = parts[:-1] if flags & VERB_PHRASE else parts[1:] if parts[0] in verbs and word[0].islower() else parts
    if others and all(t in FUNCTION_WORDS for t in others) and (len(parts) == 2 or not is_good): return None, flags
    meaningful = [t for t in parts if t not in FUNCTION_WORDS]
    if flags & VERB_PHRASE and not is_good and len(meaningful) < 2: return None, flags
    return parts, flags


def build(folder):
    source = sqlite3.connect(f"file:{folder}/de.sqlite3?mode=ro", uri=True)
    pair = sqlite3.connect(f"file:{folder}/de-en.sqlite3?mode=ro", uri=True)
    english = sqlite3.connect(f"file:{HERE}/../BookApp/Dictionaries/en.dictionary?mode=ro", uri=True)
    english_kinds = collections.defaultdict(set)
    for word, kind in english.execute("select word, kind from entry where tokens is null"): english_kinds[word].add(kind)

    importance = dict(source.execute("select written_rep, max(rel_score) from rep_importance group by 1"))
    kinds, genders = {}, collections.defaultdict(set)
    for lexentry, written in source.execute(
            "select lexentry, written_rep from entry where lexentry >= 'deu/' and lexentry < 'deu0'"):
        if not written or len(written) > 60 or re.search(r"[(#*]|^-|-$", written): continue
        name = lexentry.rsplit("__", 2)[1]
        if not SKIPPED.search(name) and not name.startswith("Partizip"): kinds[lexentry] = (written, kind_of(name))
    for lexentry, gender in source.execute(
            "select lexentry, gender from gender where gender is not null and lexentry >= 'deu/' and lexentry < 'deu0'"):
        genders[lexentry].add(gender)
    single, separated, adjectival, always_reflexive = read_forms(source, kinds)

    def key_of(lexentry):
        word, kind = kinds[lexentry]
        bits = sum(GENDERS[g] for g in genders.get(lexentry, ()) if g in GENDERS) if kind == NOUN else 0
        # "ein Angestellter", aber "der Angestellte". Mit dem Artikel davor zählt die zweite Form.
        if lexentry in adjectival and bits in (MASCULINE, NEUTER): word = word[:-1]
        return word, kind, bits

    entries, good = collections.defaultdict(collections.Counter), set()
    lexentries, reflexives = collections.defaultdict(set), collections.defaultdict(collections.Counter)
    by_word = collections.defaultdict(set)
    loose = []
    for lexentry, word, sense, translations, score, is_good in pair.execute(
            "select lexentry, written_rep, sense, trans_list, score, is_good from translation"):
        word = word.replace("\xad", "").strip()
        if not word or len(word) > 60 or re.search(r"[(#*]|^-|-$", word): continue
        if not lexentry:
            loose.append((word, translations, score or 1))
            continue
        if lexentry not in kinds: continue
        key = key_of(lexentry)
        items = [t for t in (clean(x, key[1]) for x in translations.split(" | ")) if t]
        items = without_fragments(items, key[1], word, english_kinds)
        lexentries[key].add(lexentry)
        by_word[key[0]].add(key)
        is_reflexive = key[1] == VERB and " " not in word and (
            lexentry in always_reflexive or re.match(r"(?:[^:]{0,60}\b)?reflexiv\b", sense or "") is not None)
        # Ist ein Verb nicht immer reflexiv, gehören diese Bedeutungen nur zu "sich vorstellen".
        targets = [reflexives[key]] if is_reflexive else []
        if not is_reflexive or lexentry in always_reflexive: targets.append(entries[key])
        # Die erste Bedeutung in jeder Zeile ist die üblichste. Sonst gewänne bei "fahren" das oft genannte "cart".
        for i, item in enumerate(items):
            for target in targets: target[item] += (score or 1) / (i + 1)
        if is_good and items: good.add(key)
    for key in reflexives:
        if not entries.get(key): entries[key] = collections.Counter(reflexives[key])

    unused = collections.defaultdict(set)
    for lexentry in kinds:
        key = key_of(lexentry)
        if key in entries: lexentries[key].add(lexentry)
        else: unused[kinds[lexentry][0]].add(lexentry)
    translated = {key[:2] for key, items in entries.items() if items}
    # Nachnamen wie "Schnecke" stehen als Nomen mit zwei Geschlechtern in den Daten.
    for lexentry in [l for ls in unused.values() for l in ls]:
        word, kind = kinds[lexentry]
        key = key_of(lexentry)
        if key[:2] in translated: unused[word].discard(lexentry)
        # Die häufigen Wörter ohne englische Übersetzung: Grundform und Artikel helfen trotzdem.
        elif kind in (NOUN, VERB, ADJECTIVE) and " " not in word and (importance.get(word) or 0) > LEAST_IMPORTANCE:
            entries[key] = collections.Counter()
            lexentries[key].add(lexentry)
            by_word[key[0]].add(key)

    # Rückwärts aus dem Englischen abgeleitet, ohne Wortart. Zählt wenig.
    for word, translations, score in loose:
        for item in translations.split(" | "):
            candidates = [k for k in by_word.get(word, ()) if (k[1] in (NOUN, NAME)) == word[0].isupper() or " " in word]
            meant = english_kinds.get(re.sub("^to ", "", item), set())
            fitting = [k for k in candidates if k[1] in meant] or candidates
            if not fitting:
                is_noun = word[0].isupper() and " " not in word
                is_verb = " " not in word and word[0].islower() and word.endswith("n") and VERB in meant
                key = (word, NOUN if is_noun else VERB if is_verb else 0, 0)
                own = [l for l in unused.get(word, ()) if (kinds[l][1] in (NOUN, NAME)) == word[0].isupper()]
                own = [l for l in own if kinds[l][1] in meant] or own
                if own and " " not in word:
                    key = key_of(own[0])
                    lexentries[key].add(own[0])
                by_word[word].add(key)
                fitting = [key]
            for key in fitting:
                text = clean(item, key[1])
                if text: entries[key][text] += min(score, 12) * 0.1

    def ranked(items, usual=None):
        result = []
        for text, _ in sorted(items.most_common(), key=lambda item: item[0] != usual):
            if text.lower() not in {t.lower() for t in result}: result.append(text)
        return "|".join(result[:8])

    extra = {}
    given_parts = {}
    for line in EXTRA.strip().splitlines():
        word, translations = line.split(" = ")
        if word.endswith("]"):
            word, parts = word[:-1].split(" [")
            given_parts[word] = parts.split()
        extra[word] = translations
        if word.startswith("sich ") and " " not in word[5:]:
            for key in [k for k in by_word.get(word[5:], ()) if k[1] == VERB]: reflexives[key][""] += 0
        elif not by_word.get(word) or " " not in word and word.islower():
            for key in by_word.pop(word, ()): entries.pop(key, None)
            key = (word, 0, 0)
            by_word[word].add(key)
            entries[key] = collections.Counter()

    # Zusammengesetzte Nomen beugt man wie ihren letzten Teil: "der Leuchtturmwärter" wie "der Wärter".
    heads = {}
    for (word, kind, bits), items in entries.items():
        if kind != NOUN or not bits or len(word) < 4 or " " in word: continue
        rank = sum(items.values())
        if rank > heads.get(lower(word), (0,))[0]: heads[lower(word)] = (rank, (word, kind, bits))
    inherited = {}
    for word, kind, bits in list(entries):
        if kind != NOUN or bits or " " in word or lexentries[word, kind, bits]: continue
        head = next((heads[lower(word[i:])] for i in range(3, len(word) - 3) if lower(word[i:]) in heads), None)
        if head: inherited[word, kind, bits] = head[1]

    verbs = {word for word, kind, _ in entries if kind == VERB and " " not in word}
    verb_names = {lower(v) for v in verbs}
    # (Wort, Wortart, Geschlecht, Merkmale, Bestandteile, Bedeutungen, Formen, getrennte Formen, Rang)
    rows = []
    # Männliche und weibliche Form lauten bei "der/die Angestellte" gleich.
    merged = set()
    for key in list(entries):
        word, kind, bits = key
        other = (word, kind, FEMININE)
        if bits == MASCULINE and other in entries and any(l in adjectival for l in lexentries[key]):
            both = (word, kind, MASCULINE | FEMININE)
            entries[both] = entries[key] + entries[other]
            lexentries[both] = lexentries[key] | lexentries[other]
            if key in good or other in good: good.add(both)
            merged |= {key, other}
    for key, items in entries.items():
        if key in merged: continue
        word, kind, bits = key
        parts = tokens(word, "de")
        if not parts: continue
        is_good, weight = key in good, importance.get(word) or 0
        meanings = extra.get(word) or ranked(items, USUAL.get(word))
        if word in extra: is_good = True
        flags = ENGLISH_GOOD if is_good else 0
        if len(parts) > 1:
            if not meanings: continue
            if word in given_parts: parts, more = given_parts[word], VERB_PHRASE
            else: parts, more = phrase(word, kind, is_good, verb_names)
            if not parts: continue
            rows.append((word, kind, 0, flags | more, parts, meanings, set(), set(), weight))
            continue
        # Seltenes und Unsicheres würde die App nur größer machen, etwa Nachnamen neben dem gleichen Nomen.
        if not is_good and any(k[1] == kind and k in good for k in by_word[word]): continue
        if not is_good and not lexentries[key] and weight < 0.1 and kind == 0: continue
        if kind == NOUN and (word in PLURAL_WORDS or not bits and word.endswith("leute")): flags, bits = flags | PLURAL_ONLY, 0
        forms = {word}
        for lexentry in lexentries[key]: forms |= single.get(lexentry, set())
        if key in inherited:
            head = inherited[key]
            bits, start = head[2], word[:len(word) - len(head[0])]
            forms |= {start + lower(f) for l in lexentries[head] for f in single.get(l, ())}
        pairs = set().union(*(separated.get(l, set()) for l in lexentries[key]))
        # Bei gleich geschriebenen Wörtern steht das mit den meisten Belegen vorn: "der Leiter" oder "die Leiter".
        weight += min(sum(items.values()), 5000) / 100000
        rows.append((word, kind, bits, flags, None, meanings, forms, pairs, weight))
        if kind == VERB and reflexives.get(key) is not None:
            name = "sich " + word
            meanings = extra.get(name) or ranked(reflexives[key])
            if meanings:
                rows.append((name, VERB, 0, ENGLISH_GOOD | REFLEXIVE | VERB_PHRASE, [lower(word)], meanings, set(), set(), weight))

    for stem, base in (x.split(":") for x in PRONOUN_FORMS.split()):
        found = [r for r in rows if r[0] == base and not r[4]]
        for row in [r for r in found if r[1] == 0] or found:
            row[6].update(stem + ending for ending in ("e", "em", "en", "er", "es"))

    # Dieselbe Wendung mit und ohne "jemandem" oder "etwas": eine genügt.
    best = {}
    for row in rows:
        if not row[4]: continue
        same, worth = (tuple(row[4]), row[3] & REFLEXIVE), (row[0] in extra, row[3] & ENGLISH_GOOD, row[8], -len(row[0]))
        if same not in best or worth > best[same][0]: best[same] = (worth, id(row))
    rows = [r for r in rows if not r[4] or best[tuple(r[4]), r[3] & REFLEXIVE][1] == id(r)]

    # Partizipien wie "die verlassene Stadt", wenn die Form nicht schon zu einem Adjektiv gehört.
    claimed = {lower(f) for row in rows for f in row[6]}
    for row in rows:
        if row[1] != VERB or row[4]: continue
        participles = {f for f in row[6] if f.endswith("end") or re.search("ge.*(t|en)$", f) or f.endswith("t")}
        if row[0].endswith("en") and row[0] in row[6]: participles.add(row[0])
        present = {row[0] + "d"} if row[0].endswith("n") else set()
        for base in participles | present:
            if not base.endswith(("nd", "t", "en")): continue
            row[6].update(f for f in (base + e for e in ("e", "em", "en", "er", "es")) if lower(f) not in claimed)
            if base in present and lower(base) not in claimed: row[6].add(base)

    path = f"{HERE}/../BookApp/Dictionaries/de.dictionary"
    if os.path.exists(path): os.remove(path)
    out = sqlite3.connect(path)
    out.executescript("""
        PRAGMA page_size = 4096;
        CREATE TABLE entry(id INTEGER PRIMARY KEY, word TEXT, kind INTEGER, gender INTEGER, flags INTEGER, rank REAL,
                           translations TEXT, tokens TEXT, english TEXT);
        CREATE TABLE form(form TEXT, entry INTEGER, PRIMARY KEY(form, entry)) WITHOUT ROWID;
        CREATE TABLE phrase(token TEXT, entry INTEGER, PRIMARY KEY(token, entry)) WITHOUT ROWID;
        CREATE TABLE separable(prefix TEXT, form TEXT, entry INTEGER, PRIMARY KEY(prefix, form, entry)) WITHOUT ROWID;
    """)
    rows.sort(key=lambda r: (r[0], r[1], r[2], r[3]))
    frequency = collections.Counter(t for r in rows if r[4] for t in set(r[4]))
    entry_rows, form_rows, phrase_rows, separable_rows = [], [], [], []
    for number, (word, kind, bits, flags, parts, meanings, forms, pairs, weight) in enumerate(rows, 1):
        joined = " ".join(parts) if parts else None
        entry_rows.append((number, word.replace("'", "’"), kind, bits, flags, round(weight, 3), "", joined, meanings))
        form_rows += [(f, number) for f in {s for x in forms for s in spellings(lower(x))}]
        separable_rows += [(p, f, number) for x, p in pairs for f in spellings(lower(x))]
        if parts: phrase_rows.append((min(parts, key=lambda t: (frequency[t], t)), number))
    out.executemany("insert into entry values(?,?,?,?,?,?,?,?,?)", entry_rows)
    out.executemany("insert or ignore into form values(?,?)", sorted(form_rows))
    out.executemany("insert or ignore into phrase values(?,?)", sorted(phrase_rows))
    out.executemany("insert or ignore into separable values(?,?,?)", sorted(separable_rows))
    out.commit()
    out.execute("VACUUM")
    out.close()
    words = sum(1 for r in rows if not r[4])
    print(f"de: {words} Wörter, {len(rows) - words} Wendungen, {len(form_rows)} Formen, "
          f"{len(separable_rows)} getrennte, {os.path.getsize(path) / 1e6:.1f} MB")
    for word in extra:
        if not any(r[0] == word for r in rows): print("fehlt:", word)


LEAST_IMPORTANCE = 0.3

if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    build(sys.argv[1])
