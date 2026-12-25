"""Trägt englische Bedeutungen in die Wörterbücher der App ein, die build.py gebaut hat.

Aufruf:  python english.py <Ordner mit den WikDict-Dateien> [fr es it]

Benötigt je Sprache eine Datei von https://download.wikdict.com/dictionaries/sqlite/, etwa fr-en.sqlite3. Dazu kommen
Wörter und Wendungen, die es nur mit englischer Übersetzung gibt.
"""
import collections
import multiprocessing
import os
import re
import sqlite3
import sys
import unicodedata

from build import ENGLISH_GOOD, FEMININE, HERE, MASCULINE, PLURAL_ONLY, PLURAL_WORDS, SPECIAL, SPECIAL_ARTICLE
from build import phrase, tokens
from formen import forms

NAMES = {1: "noun", 2: "verb", 3: "adjective", 4: "adverb"}

# Gleich geschriebene französische Nomen: das Geschlecht zu jeder Nummer im Wiktionary, 1 männlich, 2 weiblich, 3 beides.
FRENCH_GENDERS = """
mort 1:2 2:1, livre 1:1 2:2, tour 1:2 2:1 3:1, faux 1:1 2:2, merci 1:2 2:1, chèvre 1:2 2:1, aide 1:2 2:3, prêtre 1:3 2:1,
mousse 1:2 2:1, vague 1:1 3:2, page 1:2 2:1, ombre 1:2 2:1, politique 1:2 2:3, manche 1:2 2:1, critique 1:2 2:3,
voile 1:2 2:1, garde 1:3 2:2 3:2, poste 1:2 2:1 3:1, moule 1:2 2:1, aurore 1:2 3:1, œuvre 1:2 2:1, mémoire 1:2 2:1,
mode 1:2 2:1, vapeur 1:2 2:1, boule 1:2 3:1, manœuvre 1:3 2:2, cape 1:2 3:1, abondance 1:2 2:3, poêle 1:2 2:1 3:1,
guide 1:3 2:3, noisette 1:3 2:2, crêpe 1:1 2:2, coche 1:1 2:1 3:2 4:2, pendule 1:1 2:2, vase 1:2 2:1, platine 1:2 2:1,
arène 1:2 2:1, tennis 1:1 2:2, rustre 1:3 2:1, face 1:2, pivot 1:1 2:3, carpe 1:2 2:1, cartouche 1:2 2:1, pique 1:2 2:1,
pupille 1:3 2:2, torque 1:1 2:2, diplomate 1:3 2:1, ordonnance 1:2 2:3, faune 1:3 2:2 3:1, mystique 1:3 2:2,
bogue 1:2 2:1 5:1, greffe 1:1 2:2, basket 1:1 2:2, ponte 3:3, ermite 1:3 2:1, môle 1:1 2:2, cougar 1:1 2:2, solde 1:2 2:3,
barde 2:1, finale 1:2 3:1, onagre 1:1 2:2, infanticide 1:1 2:3, bugle 1:1 2:2, primeur 1:2 2:1, ache 1:2 2:1, pub 1:2 2:1,
cache 1:2 2:1, millefeuille 1:2 2:1, iceberg 1:1 2:2, plature 1:1 2:2, créole 1:1 2:3 3:3, brame 1:1 3:2,
manucure 1:3 2:2, brahmane 1:3 2:2, régicide 1:1 2:3, sagittaire 2:2, lisseur 2:1 3:2, pyrrhique 1:2 2:1, médium 1:1 3:3,
carnauba 2:2, chlorite 1:1, SPM 1:2 2:1, amaryllis 1:2 2:1, highland 2:1 3:3, protée 1:1, fourgue 1:3 2:3
"""
GENDERS = {
    entry.split()[0]: {n: int(g) for n, g in (x.split(":") for x in entry.split()[1:])}
    for entry in FRENCH_GENDERS.replace("\n", " ").split(",")
}

# Geläufige Wendungen und Wörter, zu denen in den Daten die englische Bedeutung fehlt oder zu dünn ist.
EXTRA = {
    "fr": """
faire la noce = live it up|party
en = of it|some|from there
y = there
autrefois = formerly|in the past
avoir du plomb dans l’aile = be in a bad way
s’en payer une bonne tranche = have a great time
battre la campagne = wander about|ramble
souffler dans les bronches = tell off
donner la chair de poule = give goosebumps
s’en battre l’œil = not give a damn
venir au monde = be born|come into the world
faire devenir chèvre = drive crazy
faire tourner chèvre = drive crazy
faire tourner en bourrique = drive crazy
se distinguer = stand out|distinguish oneself
tenir à un fil = hang by a thread
jeter de la poudre aux yeux = pull the wool over someone's eyes
être dans ses petits souliers = feel ill at ease
ficher la paix = leave alone
lever le siège = lift the siege
mettre la main à la poche = put one's hand in one's pocket|pay up
se divertir = have fun|amuse oneself
avoir du flair = have a good nose
mettre un pain = punch
enfiler des perles = waste one's time
faire son beurre = make a killing
faire voir = show
noircir le tableau = paint a black picture
pédaler dans le yaourt = get nowhere
pédaler dans le couscous = get nowhere
se brûler = burn oneself
avoir mal au cœur = feel sick
faire corps = be as one
mettre au travail = put to work
mettre en fuite = put to flight
piquer un soleil = blush
remettre aux calendes grecques = put off indefinitely
se marrer = have a laugh|laugh
être en chaleur = be in heat
passer de mode = go out of fashion
presser comme un citron = squeeze dry
se toucher = touch
sonner le tocsin = sound the alarm
sonner l’alarme = sound the alarm
éventer la mèche = let the cat out of the bag
battre comme plâtre = beat to a pulp
avoir du pot = be lucky
avoir du bol = be lucky
mettre la tête à prix = put a price on someone's head
se traîner = drag oneself|crawl
avoir l’oreille fine = have sharp ears
casser les oreilles = deafen
passer comme une lettre à la poste = go smoothly
prendre des couleurs = get some color
prêter assistance = lend assistance|help
se croiser = cross|pass each other
sonner les cloches = tell off
faire nuit = be dark
mettre en lumière = highlight|bring to light
perdre courage = lose heart
prendre position = take a stand
se jeter = throw oneself|flow
être au monde = be born|be alive
adresser la parole = speak to
appeler les choses par leur nom = call a spade a spade
avoir des sueurs froides = be in a cold sweat
avoir froid dans le dos = shiver
demander grâce = beg for mercy
demander pardon = ask for forgiveness|apologize
dévorer des yeux = devour with one's eyes
faire la valise = pack one's suitcase
faire l’éloge = praise
garder l’église au milieu du village = keep things in perspective
jouer au gendarme et au voleur = play cops and robbers
lever les yeux = look up
mettre en rapport = put in touch|relate
ménager sa peine = spare one's efforts
partir en live = go haywire
renverser la vapeur = turn the tide|reverse course
rester de marbre = remain unmoved
se carapater = scarper|run away
se courber = bend
se faire taper sur les doigts = get a rap on the knuckles
se lever de table = get up from the table
se maîtriser = control oneself
s’emmerder = be bored stiff
s’emmêler = get tangled
tomber en désuétude = fall into disuse
traîner en longueur = drag on
être sur les nerfs = be on edge
avoir les nerfs à vif = be on edge
avoir les nerfs = be angry
avoir la tête ailleurs = be miles away
avoir sous la main = have at hand
donner congé = dismiss|give notice
envoyer bouler = send packing
faire le lézard = bask in the sun
faire pitié = be pitiful
faire un créneau = parallel park
gagner le large = take to the open sea
jeter aux orties = throw away
manger de la vache enragée = go through hard times
marquer les esprits = leave a lasting impression
mener la barque = run the show
naître coiffé = be born lucky
porter sa croix = bear one's cross
renvoyer dos à dos = refuse to side with either
renvoyer la patate chaude = pass the buck
reprendre du poil de la bête = perk up|regain strength
rouler les mécaniques = swagger
se bourrer la gueule = get drunk
se contenter = make do|settle for
se défendre = defend oneself
se fonder = be based
se fouler = sprain
se peigner = comb one's hair
se pomponner = doll oneself up
se ratatiner = shrivel
surveiller comme le lait sur le feu = watch like a hawk
s’ankyloser = stiffen
s’embêter = be bored
s’engager = commit oneself|undertake
tenir à jour = keep up to date
éclairer sa lanterne = enlighten
être à table = be at the table
avoir beau jeu = have an easy time
avoir le dos large = have broad shoulders
avoir les pieds gelés = have frozen feet
avoir plusieurs cordes à son arc = have several strings to one's bow
bomber la poitrine = stick out one's chest
donner un coup de pied dans la fourmilière = stir things up
faire du bien = do good
faire la petite bouche = be picky
faire le con = mess around
faire saillie = jut out|protrude
frapper à la porte = knock at the door
garder pour soi = keep to oneself
mettre aux voix = put to the vote
mettre sous clé = lock up
mettre à rude épreuve = put to the test|strain
monter en épingle = blow out of proportion
prendre corps = take shape
rire à se tenir les côtes = split one's sides laughing
régler la note = pay the bill
se battre pour une cause perdue = fight for a lost cause
se dominer = control oneself
se durcir = harden
se faire jour = emerge|come to light
se monter le bourrichon = get worked up
se multiplier = multiply
se nouer = be formed|knot
se priver = deprive oneself|go without
se proposer = intend|offer
se rabibocher = make up
se refuser = refuse
se sécher = dry oneself
se tendre = tighten|become tense
s’affranchir = free oneself
s’amener = turn up
s’enchaîner = follow one another
s’exposer = expose oneself
s’éclairer = light up|brighten
tenir en laisse = keep on a leash
tenir en échec = hold in check
tenir la bride haute = keep on a tight rein
tirer un trait = draw a line
tourner autour = hang around|circle
vivre d’amour et d’eau fraiche = live on love alone
aller voir = go and see
avoir un verre dans le nez = have had one too many
battre froid = give the cold shoulder
bénir le ciel = thank heaven
couper les vivres = cut off someone's allowance
""",
    "es": """
hacer = do|make
darse cuenta = realize|notice
aquel = that
menos = less|except|minus
poco = little|few
nadie = nobody|no one|anyone
alguien = someone|somebody|anyone
ahora = now
entonces = then|so
antes = before|earlier
allí = there
estar = be
decir = say|tell
dar = give|hit
saber = know|find out|taste
llegar = arrive|come|reach
seguir = follow|continue|go on
tomar = take|drink|have
empezar = begin|start
comenzar = begin|start
trabajar = work
perder = lose|miss
ocurrir = happen|occur
terminar = finish|end|break up
acabar = finish|end
mantener = keep|maintain
llorar = cry|weep
reír = laugh
hasta = until|up to|even
según = according to|depending on
mucho = much|many|a lot
bien = well|good
igual = equal|same|maybe
duro = hard|tough
coger = take|catch|grab|pick up
prender = light|switch on|catch
echar = throw|pour|throw out
dirigir = lead|direct|address
quebrar = break
gustar = like|please
asustar = frighten|scare
sufrir = suffer
registrar = search|record|register
obligar = force|oblige
seguro = safe|sure|insurance
hermoso = beautiful
viejo = old|old man
pierna = leg
mentira = lie
lío = mess|trouble|problem
puñetazo = punch
proceder = proceed|come from
marchar = march|leave
marcharse = leave|go away
estropear = ruin|spoil
bote = boat|jar
alegría = joy|happiness
molesto = annoying|annoyed
molestia = bother|nuisance
chico = boy|small
mozo = youth|young man|waiter
revolver = stir|rummage
encontrarse = meet|be
equivocarse = be wrong|make a mistake
reunirse = meet|gather
hacer la cola = queue|stand in line
importar un comino = not give a damn
montarse historias = imagine things
echar el guante = catch|nab
""",
    "it": """
amico = friend|buddy
semplice = simple|easy
lui = he|him
loro = they|them|their
mio = my|mine
suo = his|her|its
come = as|like|how
perché = why|because|reason
se = if|whether
nessuno = nobody|no one|no
qualcuno = someone|somebody|anyone
poi = then|afterwards
prima = before|first
andare = go
essere = be|being
potere = can|be able|power
portare = carry|bring|take|wear
tenere = hold|keep
senza = without
sopra = above|over|on
fra = between|among|in
verso = towards|toward|verse
secondo = second|according to
pensare = think
volere = want|will
fine = end|purpose|fine
forte = strong|loud|hard
sicuro = safe|sure|certain
fermo = still|firm
utile = useful
certo = certain|sure|of course
pieno = full
pronto = ready|hello
giusto = right|just|fair
grande = big|large|great|tall
strano = strange|odd
dolce = sweet|dessert
vuoto = empty|void
povero = poor
freddo = cold
piano = floor|plan|slowly|piano
serio = serious
libero = free
basso = low|short|bass
vecchio = old|old man
vivo = alive|living
passo = step|pace|pass
posto = place|seat
piatto = plate|dish|flat
fondo = bottom|back
bello = beautiful|nice|handsome
grave = serious|grave
gentile = kind|gentle
diverso = different|several
piccolo = small|little
punto = point|dot|stitch
rapido = fast|quick
pesante = heavy
peso = weight
ricco = rich
sporco = dirty|dirt
sospetto = suspicion|suspicious
motivo = reason|motive
passato = past
cedere = give way|yield|give in
subire = suffer|undergo
trattenere = hold back|restrain
risultare = result|turn out
crollare = collapse|crumble
combattere = fight
badare = take care|look after|pay attention
avvenire = happen|future
spuntare = sprout|dawn|appear
versare = pour|shed
ritardare = delay|be late
dispiacere = be sorry|regret|sorrow
carico = load|loaded
guasto = breakdown|broken
contrario = opposite|contrary
eccellente = excellent
Dio = God
incontro = meeting|encounter
affetto = affection
scopo = purpose|aim
insieme = together|set
fatto = fact|done
Germania = Germany
Italia = Italy
zaino = backpack|rucksack
rendersi conto = realize|become aware
in bocca al lupo = good luck|break a leg
fare le pulizie = clean|do the cleaning
dare il benservito = give the sack
mettere al mondo = give birth to
passare a miglior vita = pass away
andare in bestia = fly into a rage
andare in giro = walk around|go around
essere in grado = be able
fare le corna = cheat on
menare per il naso = lead by the nose
prendere il mare = put to sea
tagliare la corda = run off|make a getaway
""",
}


def kind_of(name):
    if name in ("nompr", "prénom", "nom_de_famille", "patronyme", "sustantivo_propio"): return 5
    if name in ("nom", "sost", "nome", "loc_nom") or name.startswith(("sustantivo", "locución_sustantiva")): return 1
    if name.startswith(("verb", "locución_verbal", "loc_verb")): return 2
    if name in ("adj", "agg", "loc_agg", "adjetivo", "locución_adjetiva"): return 3
    if name.startswith(("adv", "avv", "loc_avv", "locución_adverbial")) and not name.startswith("adverbe_"): return 4
    return 0


def clean(translation, kind):
    text = re.sub(r"[\xad\u200b\u200e\u200f]", "", translation)
    text = re.sub(r"\([^)]*\)", " ", text)
    text = re.sub(r"\s+", " ", text).strip(" ;,.")
    if kind == 2: text = re.sub(r"^to ", "", text)
    if kind == 2 and text in ("is", "are", "was", "were", "has", "did", "does"): return None
    if not text or len(text) > 60 or text[0] in "-–=" or not re.search(r"[A-Za-z]", text): return None
    return None if re.search(r"[\[\]{}<>|=()]", text) else text


def add_english(args):
    folder, language = args
    path = f"{HERE}/../BookApp/Dictionaries/{language}.dictionary"
    db = sqlite3.connect(path)
    if "english" in [row[1] for row in db.execute("pragma table_info(entry)")]:
        sys.exit("Englisch ist schon eingetragen. Zuerst build.py ausführen.")
    db.execute("ALTER TABLE entry ADD COLUMN english TEXT NOT NULL DEFAULT ''")

    known = collections.defaultdict(list)
    for number, word, kind, gender in db.execute("select id, word, kind, gender from entry"):
        known[word].append((number, kind, gender))
    claimed = {form for (form,) in db.execute("select distinct form from form")}
    english = sqlite3.connect(f"file:{HERE}/../BookApp/Dictionaries/en.dictionary?mode=ro", uri=True)
    english_kinds = collections.defaultdict(set)
    for word, kind in english.execute("select word, kind from entry where tokens is null"): english_kinds[word].add(kind)

    pair = sqlite3.connect(f"file:{folder}/{language}-en.sqlite3?mode=ro", uri=True)
    found = collections.defaultdict(collections.Counter)  # Nummer oder (Wort, Wortart, Geschlecht) -> Bedeutungen
    good, importance = set(), collections.defaultdict(float)
    loose = []
    for lexentry, word, translations, score, is_good, weight in pair.execute(
            "select lexentry, written_rep, trans_list, score, is_good, importance from translation"):
        word = word.replace("\xad", "").replace("'", "’").strip()
        if not word or len(word) > 60 or re.search(r"[(#·]|^-|-$", word): continue
        importance[word] = max(importance[word], weight or 0)
        if not lexentry:
            loose.append((word, translations, score or 1))
            continue
        _, name, sense = lexentry.rsplit("__", 2)
        if re.search("suf|pref|letra|sigla|acron", name): continue
        kind = kind_of(name)
        gender = (MASCULINE if "masculino" in name else 0) | (FEMININE if "femenino" in name else 0)
        if language == "fr" and kind == 1: gender = GENDERS.get(word, {}).get(sense, 0)
        same_kind = [e for e in known.get(word, ()) if e[1] == kind]
        targets = [e[0] for e in same_kind if not gender or e[2] == gender] or [e[0] for e in same_kind]
        if not targets and " " in word: targets = [e[0] for e in known.get(word, ())]
        items = [t for t in (clean(x, kind) for x in translations.split(" | ")) if t]
        for target in targets or [(word, kind, gender)]:
            for i, item in enumerate(items): found[target][item] += (score or 1) * (1 - i * 0.05)
            if is_good and items: good.add(target)

    # Rückwärts aus dem Englischen abgeleitet, ohne Wortart. Zählt wenig.
    new = collections.defaultdict(list)
    for key in list(found):
        if isinstance(key, tuple): new[key[0]].append((key, key[1], key[2]))
    for word, translations, score in loose:
        for item in translations.split(" | "):
            candidates = known.get(word, []) + new.get(word, [])
            kinds = english_kinds.get(re.sub("^to ", "", item), set())
            fitting = [c for c in candidates if c[1] in kinds] or candidates
            if not fitting:
                if " " not in word and unicodedata.normalize("NFC", word.lower()).replace("’", "'") in claimed: continue
                verb = {"fr": r"(er|ir|re|oir)$", "es": r"([aei]r|[aei]rse)$", "it": r"([aei]re|[aei]rsi)$"}[language]
                kind = 2 if 2 in kinds and re.search(verb, word) else 0
                key = (word, kind, 0)
                new[word].append((key, kind, 0))
                fitting = [new[word][-1]]
            for key, kind, _ in fitting:
                text = clean(item, kind)
                if text: found[key][text] += min(score, 12) * 0.1

    for line in EXTRA[language].strip().splitlines():
        word, translations = line.split(" = ")
        if word not in known: print(f"{language}: {word} fehlt")
        for number, _, _ in known.get(word, ()):
            for i, item in enumerate(translations.split("|")): found[number][item] = 100000 - i
            good.add(number)

    def ranked(items):
        result = []
        for text, _ in items.most_common():
            if text.lower() not in {t.lower() for t in result}: result.append(text)
        return "|".join(result[:8])

    verbs = {w.replace("’", "'") for w, entries in known.items() for e in entries if e[1] == 2 and " " not in w}
    verbs |= {k[0].replace("’", "'") for k in found if isinstance(k, tuple) and k[1] == 2 and " " not in k[0]}
    special, plurals = set(SPECIAL[language].split()), set(PLURAL_WORDS[language].split())
    count = collections.Counter()
    db.executemany(
        "update entry set english = ?, flags = flags | ? where id = ?",
        [(ranked(v), ENGLISH_GOOD if k in good else 0, k) for k, v in found.items() if not isinstance(k, tuple)])
    count["ergänzt"] = sum(not isinstance(k, tuple) for k in found)

    number = max(e[0] for entries in known.values() for e in entries)
    rows, form_rows, phrases = [], [], {}
    for key, items in sorted((k, v) for k, v in found.items() if isinstance(k, tuple) and v):
        word, kind, gender = key
        is_good, weight = key in good, importance[word]
        parts = tokens(word, language)
        # Seltenes und Unsicheres würde die App nur größer machen.
        if not parts: continue
        if len(parts) > 1: is_useful = weight >= 0.15 or is_good and (kind not in (1, 5) or weight >= 0.05)
        else: is_useful = weight >= 0.3 or is_good and kind != 5 and weight >= 0.01
        if not is_useful: continue
        rank = round(weight, 3) if is_good or weight >= 0.1 else 0
        flags = ENGLISH_GOOD if is_good else 0
        joined = None
        if len(parts) > 1:
            parts, flags = phrase(word.replace("’", "'"), language, flags, kind == 1, is_good, verbs)
            if not parts: continue
            joined = " ".join(parts)
            phrases[number + 1] = parts
            count["neue Wendungen"] += 1
        else:
            if word in special: flags |= SPECIAL_ARTICLE
            if word in plurals: flags |= PLURAL_ONLY
            own = unicodedata.normalize("NFC", word.lower()).replace("’", "'")
            # Niemand hat diese Formen geprüft. Sie zählen nur, wenn sie zu keinem anderen Wort gehören.
            found_forms = forms(language, word, NAMES[kind]) if kind in (1, 2, 3) else ()
            found_forms = {unicodedata.normalize("NFC", f.lower()).replace("’", "'") for f in found_forms}
            form_rows += [(f, number + 1) for f in {own} | {f for f in found_forms if f not in claimed}]
            count["neue Wörter"] += 1
        number += 1
        rows.append((number, word, kind, gender, flags, rank, "", joined, ranked(items)))
    db.executemany("insert into entry values(?,?,?,?,?,?,?,?,?)", rows)
    db.executemany("insert or ignore into form values(?,?)", sorted(form_rows))
    frequency = collections.Counter(
        t for (joined,) in db.execute("select tokens from entry where tokens is not null") for t in set(joined.split(" ")))
    db.executemany("insert into phrase values(?,?)", sorted(
        (min(parts, key=lambda t: (frequency[t], t)), n) for n, parts in phrases.items()))
    db.commit()
    db.execute("VACUUM")
    db.close()
    return f"{language}: {dict(count)}, {len(form_rows)} Formen, {os.path.getsize(path) / 1e6:.1f} MB"


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    languages = sys.argv[2:] or ["fr", "es", "it"]
    with multiprocessing.Pool(len(languages)) as pool:
        for line in pool.imap_unordered(add_english, [(sys.argv[1], l) for l in languages]): print(line, flush=True)
