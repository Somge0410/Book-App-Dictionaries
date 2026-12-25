"""Erzeugt mögliche gebeugte Formen zu einer Grundform.

Die Regeln dürfen zu viel erzeugen: build.py behält nur Formen, die in Wiktionary wirklich vorkommen.
"""
import re

# ---------------------------------------------------------------- Französisch

FR_IMPARFAIT = "ais ait ions iez aient ant".split()
FR_FUTUR = "ai as a ons ez ont ais ait ions iez aient".split()
FR_SIMPLE = {
    "a": "ai as a âmes âtes èrent asse asses ât assions assiez assent".split(),
    "i": "is it îmes îtes irent isse isses ît issions issiez issent".split(),
    "u": "us ut ûmes ûtes urent usse usses ût ussions ussiez ussent".split(),
    "in": "ins int înmes întes inrent insse insses înt inssions inssiez inssent".split(),
}
FR_SUBJ = "e es ent ions iez".split()

# Endung der Grundform: Präsens | Stamm des Imperfekts | Passé simple | Futurstamm | Konjunktivstämme | Partizipien
FR_IRREGULAR = {
    "être": "suis es est sommes êtes sont sois soit soyons soyez soient|ét|f:u|ser||été étant",
    "avoir": "ai as a avons avez ont aie aies ait ayons ayez aient|av|e:u|aur||eu eue eus eues ayant",
    "aller": "vais vas va allons allez vont aille ailles aillent|all|all:a|ir||allé allée allés allées",
    "faire": "fais fait faisons faites font|fais|f:i|fer|fass|fait faite faits faites",
    "dire": "dis dit disons dites disez disent|dis|d:i|dir|dis|dit dite dits dites",
    "lire": "lis lit lisons lisez lisent|lis|l:u|lir|lis|lu lue lus lues",
    "crire": "cris crit crivons crivez crivent|criv|criv:i|crir|criv|crit crite crits crites",
    "prendre": "prends prend prenons prenez prennent|pren|pr:i|prendr|prenn pren|pris prise prises",
    "mettre": "mets met mettons mettez mettent|mett|m:i|mettr|mett|mis mise mises",
    "voir": "vois voit voyons voyez voient|voy|v:i|verr voir|voi voy|vu vue vus vues",
    "savoir": "sais sait savons savez savent sache saches sachent sachons sachez sachant|sav|s:u|saur||su sue sus sues",
    "pouvoir": "peux peut puis pouvons pouvez peuvent|pouv|p:u|pourr|puiss|pu",
    "vouloir": "veux veut voulons voulez veulent veuillez|voul|voul:u|voudr|veuill voul|voulu voulue voulus voulues",
    "devoir": "dois doit devons devez doivent|dev|d:u|devr|doiv dev|dû due dus dues",
    "falloir": "faut|fall|fall:u|faudr|faill|fallu",
    "valoir": "vaux vaut valons valez valent|val|val:u|vaudr|vaill val|valu value",
    "pleuvoir": "pleut pleuvent|pleuv|pl:u|pleuvr|pleuv|plu",
    "enir": "iens ient enons enez iennent|en|:in|iendr|ienn en|enu enue enus enues",
    "courir": "cours court courons courez courent|cour|cour:u|courr|cour|couru courue courus courues",
    "mourir": "meurs meurt mourons mourez meurent|mour|mour:u|mourr|meur mour|mort morte morts mortes",
    "vrir": "vre vres vrons vrez vrent|vr|vr:i|vrir|vr|vert verte verts vertes",
    "frir": "fre fres frons frez frent|fr|fr:i|frir|fr|fert ferte ferts fertes",
    "cueillir": "cueille cueilles cueillons cueillez cueillent|cueill|cueill:i|cueiller|cueill|cueilli cueillie cueillis cueillies",
    "dormir": "dors dort dormons dormez dorment|dorm|dorm:i|dormir|dorm|dormi",
    "servir": "sers sert servons servez servent|serv|serv:i|servir|serv|servi servie servis servies",
    "tir": "s t tons tez tent|t|t:i|tir|t|ti tie tis ties",
    "boire": "bois boit buvons buvez boivent|buv|b:u|boir|boiv buv|bu bue bus bues",
    "croire": "crois croit croyons croyez croient|croy|cr:u|croir|croi croy|cru crue crus crues",
    "naître": "nais naît naissons naissez naissent|naiss|naqu:i|naîtr|naiss|né née nés nées",
    "aître": "ais aît aissons aissez aissent|aiss|:u|aîtr|aiss|u ue us ues",
    "uire": "uis uit uisons uisez uisent|uis|uis:i|uir|uis|uit uite uits uites ui",
    "indre": "ins int ignons ignez ignent|ign|ign:i|indr|ign|int inte ints intes",
    "suivre": "suis suit suivons suivez suivent|suiv|suiv:i|suivr|suiv|suivi suivie suivis suivies",
    "vivre": "vis vit vivons vivez vivent|viv|véc:u|vivr|viv|vécu vécue vécus vécues",
    "battre": "bats bat battons battez battent|batt|batt:i|battr|batt|battu battue battus battues",
    "rire": "ris rit rions riez rient|ri|r:i|rir|ri|ri",
    "plaire": "plais plaît plait plaisons plaisez plaisent|plais|pl:u|plair|plais|plu",
    "taire": "tais tait taisons taisez taisent|tais|t:u|tair|tais|tu tue tus tues",
    "cevoir": "çois çoit cevons cevez çoivent|cev|ç:u|cevr|çoiv cev|çu çue çus çues",
    "asseoir": "assieds assied asseyons asseyez asseyent assois assoit assoient|assey|ass:i|assiér assoir|assey assoi|assis assise assises",
    "quérir": "quiers quiert quérons quérez quièrent|quér|qu:i|querr|quièr quér|quis quise quises",
    "vaincre": "vaincs vainc vainquons vainquez vainquent|vainqu|vainqu:i|vaincr|vainqu|vaincu vaincue vaincus vaincues",
    "coudre": "couds coud cousons cousez cousent|cous|cous:i|coudr|cous|cousu cousue cousus cousues",
    "soudre": "sous sout solvons solvez solvent|solv|sol:u|soudr|solv|solu solue solus solues sous soute",
    "clure": "clus clut cluons cluez cluent|clu|cl:u|clur|clu|clu clue clus clues",
    "fuir": "fuis fuit fuyons fuyez fuient|fuy|fu:i|fuir|fui fuy|fui fuie",
    "haïr": "hais hait haïssons haïssez haïssent|haïss|ha:i|haïr|haïss|haï haïe haïs haïes",
    "envoyer": "envoie envoies envoyons envoyez envoient|envoy|envoy:a|enverr|envoi envoy|envoyé envoyée envoyés envoyées",
    "mouvoir": "meus meut mouvons mouvez meuvent|mouv|m:u|mouvr|meuv mouv|mû mue mus mues ému émue émus émues",
    "suffire": "suffis suffit suffisons suffisez suffisent|suffis|suff:i|suffir|suffis|suffi",
    "vêtir": "vêts vêt vêtons vêtez vêtent|vêt|vêt:i|vêtir|vêt|vêtu vêtue vêtus vêtues",
    "bouillir": "bous bout bouillons bouillez bouillent|bouill|bouill:i|bouillir|bouill|bouilli bouillie bouillis bouillies",
    "rompre": "romps rompt rompons rompez rompent|romp|romp:i|rompr|romp|rompu rompue rompus rompues",
}


def french_verb(verb):
    out = set()
    # Die längste passende Endung zählt: "naître" vor "aître", "venir" über "enir".
    key = max((k for k in FR_IRREGULAR if verb.endswith(k)), key=len, default=None)
    if key == "naître" and verb not in ("naître", "renaître"):
        key = "aître"
    if key == "tir" and verb[:-3][-1:] not in ("r", "n"):  # partir, sentir, aber nicht "bâtir"
        key = None
    if key in ("être", "avoir", "rire", "taire", "voir", "aller") and len(verb) - len(key) > 6:
        key = None
    if key:
        head = verb[: -len(key)]
        present, imparfait, simple, futur, subj, participles = FR_IRREGULAR[key].split("|")
        forms = present.split() + participles.split()
        if key == "tir":
            forms = [f for f in forms]
        forms += [imparfait + e for e in FR_IMPARFAIT]
        stem, kind = simple.split(":")
        forms += [stem + e for e in FR_SIMPLE[kind]]
        forms += [s + e for s in futur.split() for e in FR_FUTUR]
        forms += [s + e for s in subj.split() for e in FR_SUBJ]
        out |= {head + f for f in forms}
        if key == "tir":  # part+ir: pars, part
            out |= {head + "s", head + "t"}
        return out
    if verb.endswith("er"):
        s = verb[:-2]
        stems = {s}
        if s.endswith("c"): stems.add(s[:-1] + "ç")
        if s.endswith("g"): stems.add(s + "e")
        if s.endswith("y"): stems.add(s[:-1] + "i")
        if s[-1:] in "lt": stems.add(s + s[-1])
        for i in range(len(s) - 1, max(-1, len(s) - 4), -1):
            if s[i] in "eé":
                stems.add(s[:i] + "è" + s[i + 1:]); break
        for x in stems:
            for e in "e es ons ez ent é ée és ées".split() + FR_IMPARFAIT + FR_SIMPLE["a"] + ["er" + f for f in FR_FUTUR]:
                out.add(x + e)
    elif verb.endswith("ir"):
        s = verb[:-2]
        for e in "is it issons issez issent isse isses i ie ies".split() + ["iss" + x for x in FR_IMPARFAIT] \
                + FR_SIMPLE["i"] + ["ir" + f for f in FR_FUTUR]:
            out.add(s + e)
    elif verb.endswith("re"):
        s = verb[:-2]
        for e in ["s", "", "t"] + "ons ez ent e es u ue us ues".split() + FR_IMPARFAIT + FR_SIMPLE["i"] \
                + ["r" + f for f in FR_FUTUR]:
            out.add(s + e)
    return out


def french_noun(word):
    out = {word + "s", word + "x", word + "e", word + "es"}
    if word.endswith("al"): out |= {word[:-2] + "aux"}
    if word.endswith("ail"): out |= {word[:-3] + "aux"}
    for a, b in (("eux", "euse"), ("eur", "euse"), ("teur", "trice"), ("f", "ve"), ("er", "ère"), ("el", "elle"),
                 ("en", "enne"), ("on", "onne"), ("et", "ette"), ("et", "ète"), ("c", "que"), ("c", "che"),
                 ("s", "sse"), ("g", "gue"), ("ou", "olle"), ("eau", "elle")):
        if word.endswith(a): out |= {word[: -len(a)] + b, word[: -len(a)] + b + "s"}
    return out


# ---------------------------------------------------------------- Englisch

EN_IRREGULAR = """arise arose arisen|awake awoke awoken|be am is are was were been being|bear bore borne born|beat beaten
become became|begin began begun|bend bent|bet|bind bound|bite bit bitten|bleed bled|blow blew blown|break broke broken
breed bred|bring brought|build built|burn burnt|burst|buy bought|catch caught|choose chose chosen|cling clung|come came
cost|creep crept|cut|deal dealt|dig dug|do does did done|draw drew drawn|dream dreamt|drink drank drunk
drive drove driven|dwell dwelt|eat ate eaten|fall fell fallen|feed fed|feel felt|fight fought|find found|flee fled
fling flung|fly flew flown|forbid forbade forbidden|forget forgot forgotten|forgive forgave forgiven
forsake forsook forsaken|freeze froze frozen|get got gotten|give gave given|go goes went gone|grind ground
grow grew grown|hang hung|have has had|hear heard|hide hid hidden|hit|hold held|hurt|keep kept|kneel knelt
know knew known|lay laid|lead led|lean leant|leap leapt|learn learnt|leave left|lend lent|let|lie lay lain lying
light lit|lose lost|make made|mean meant|meet met|mow mown|pay paid|put|quit|read|rend rent|rid|ride rode ridden
ring rang rung|rise rose risen|run ran|saw sawn|say said|see saw seen|seek sought|sell sold|send sent|set|sew sewn
shake shook shaken|shear shorn|shed|shine shone|shoot shot|show shown|shrink shrank shrunk|shut|sing sang sung
sink sank sunk|sit sat|slay slew slain|sleep slept|slide slid|sling slung|slink slunk|slit|smell smelt|sow sown
speak spoke spoken|speed sped|spell spelt|spend spent|spill spilt|spin spun|spit spat|split|spoil spoilt|spread
spring sprang sprung|stand stood|steal stole stolen|stick stuck|sting stung|stink stank stunk|stride strode stridden
strike struck stricken|string strung|strive strove striven|swear swore sworn|sweep swept|swell swollen|swim swam swum
swing swung|take took taken|teach taught|tear tore torn|tell told|think thought|throw threw thrown|thrust
tread trod trodden|wake woke woken|wear wore worn|weave wove woven|weep wept|win won|wind wound|withdraw withdrew withdrawn
wring wrung|write wrote written|can could|will would|shall should|may might|die dying|tie tying"""
EN_VERBS = {}
for _row in EN_IRREGULAR.replace("\n", "|").split("|"):
    _parts = _row.split()
    EN_VERBS[_parts[0]] = _parts[1:]
EN_NOUNS = {"child": ["children"], "man": ["men"], "foot": ["feet"], "tooth": ["teeth"], "goose": ["geese"],
            "mouse": ["mice"], "louse": ["lice"], "ox": ["oxen"], "person": ["people"], "penny": ["pence"], "die": ["dice"]}
EN_ADJ = {"good": ["better", "best"], "bad": ["worse", "worst"], "far": ["farther", "farthest", "further", "furthest"],
          "little": ["less", "least"], "many": ["more", "most"], "much": ["more", "most"]}


# "crosses" und "goes", aber nicht "cares" zu "car"
EN_ES = ("s", "x", "z", "ch", "sh", "o")


def doubles(word):
    """Verdoppelt sich der letzte Buchstabe? "stopped" gehört zu "stop", "stared" dagegen nicht zu "star"."""
    return re.fullmatch(r"(?:qu|[^aeiou])*[aeiou][bcdfgklmnprtvz]", word)


def english_verb(verb):
    out = {verb + "s", verb + verb[-1] + "ed", verb + verb[-1] + "ing"}
    if verb.endswith(EN_ES): out.add(verb + "es")
    if not doubles(verb): out |= {verb + "ed", verb + "ing"}
    if verb.endswith("e"): out |= {verb + "d", verb[:-1] + "ing"}
    if verb.endswith("y"): out |= {verb[:-1] + "ies", verb[:-1] + "ied"}
    if verb.endswith("c"): out |= {verb + "ked", verb + "king"}
    for prefix in ("", "over", "under", "out", "mis", "re", "un", "fore", "with", "up"):
        base = verb[len(prefix):]
        if verb.startswith(prefix) and base in EN_VERBS: out |= {prefix + f for f in EN_VERBS[base]}
    return out


def english_noun(word):
    out = {word + "s"}
    if word.endswith(EN_ES): out.add(word + "es")
    if word.endswith("y"): out.add(word[:-1] + "ies")
    if word.endswith("f"): out.add(word[:-1] + "ves")
    if word.endswith("fe"): out.add(word[:-2] + "ves")
    for base, plurals in EN_NOUNS.items():
        if word.endswith(base) and (word == base or base in ("man", "child")): out |= {word[: -len(base)] + p for p in plurals}
    return out


def english_adjective(word):
    out = {word + word[-1] + "er", word + word[-1] + "est"}
    if not doubles(word): out |= {word + "er", word + "est"}
    if word.endswith("e"): out |= {word + "r", word + "st"}
    if word.endswith("y"): out |= {word[:-1] + "ier", word[:-1] + "iest"}
    return out | set(EN_ADJ.get(word, []))


# ---------------------------------------------------------------- Spanisch

ES_PRONOUNS = "me te se lo la le los las les nos os".split()
ES_AR = ("o as a amos áis an é aste ó asteis aron aba abas ábamos abais aban e es emos éis en ara aras áramos arais aran "
         "ase ases ásemos aseis asen ado ada ados adas ando ad").split()
ES_ER = ("o es e emos éis en imos ís í iste ió isteis ieron ía ías íamos íais ían a as amos áis an iera ieras iéramos "
         "ierais ieran iese ieses iésemos ieseis iesen ido ida idos idas iendo yendo yó yeron yera yeras yeran ed id").split()
ES_FUTURE = "é ás á emos éis án ía ías íamos íais ían".split()
# Starke Vergangenheit: Stamm + diese Endungen
ES_STRONG = ("e iste o imos isteis ieron eron iera ieras iéramos ierais ieran era eras éramos erais eran iese ieses iesen "
             "ese eses esen").split()
ES_IRREGULAR = {
    "ser": "soy eres es somos sois son era eras éramos erais eran fui fuiste fue fuimos fuisteis fueron fuera fueras fuéramos fueran fuese fuesen sea seas seamos seáis sean sido siendo sé",
    "ir": "voy vas va vamos vais van iba ibas íbamos ibais iban fui fuiste fue fuimos fuisteis fueron fuera fueras fueran fuese vaya vayas vayamos vayan ido yendo ve id",
    "estar": "estoy estás está estamos estáis están esté estés estén ~estuv", "haber": "he has ha hay hemos habéis han haya hayas hayamos hayan +habr ~hub",
    "tener": "tengo tienes tiene tienen tenga tengas tengamos tengan ten +tendr ~tuv", "hacer": "hago haga hagas hagamos hagan haz hecho hecha hechos hechas hizo +har ~hic",
    "decir": "digo dices dice dicen diga digas digamos digan di dicho dicha dichos dichas diciendo +dir ~dij", "poder": "puedo puedes puede pueden pueda puedas puedan pudiendo +podr ~pud",
    "querer": "quiero quieres quiere quieren quiera quieras quieran +querr ~quis", "venir": "vengo vienes viene vienen venga vengas vengamos vengan ven viniendo +vendr ~vin",
    "poner": "pongo ponga pongas pongamos pongan pon puesto puesta puestos puestas +pondr ~pus", "saber": "sé sepa sepas sepamos sepan +sabr ~sup",
    "ver": "veo ves ve vemos veis ven veía veías veían vi vio vea veas veamos vean visto vista vistos vistas viendo", "dar": "doy das da damos dais dan di diste dio dimos disteis dieron diera dieran dé des den",
    "salir": "salgo salga salgas salgan sal +saldr", "traer": "traigo traiga traigan trayendo traído traída ~traj", "caer": "caigo caiga caigan cayó cayeron cayendo caído caída",
    "oír": "oigo oyes oye oímos oyen oiga oigan oyó oyeron oyendo oído oía oían", "ducir": "duzco duzca duzcan ~duj", "andar": "~anduv", "caber": "quepo quepa +cabr ~cup",
    "abrir": "abierto abierta abiertos abiertas", "cubrir": "cubierto cubierta cubiertos cubiertas", "scribir": "scrito scrita scritos scritas", "morir": "muerto muerta muertos muertas",
    "volver": "vuelto vuelta vueltos vueltas", "romper": "roto rota rotos rotas", "solver": "suelto suelta", "reír": "río ríes ríe ríen rió rieron riendo ría rían reía", "valer": "valgo valga +valdr",
    "reñir": "riñó", "huir": "huyo huyes huye huyen huya huyó huyeron huyendo",
}
ES_ACCENT = str.maketrans("aeiou", "áéíóú")


def spanish_verb(verb):
    out = set()
    if verb.endswith("se") and verb[-3:-2] == "r": verb = verb[:-2]
    plain = verb.replace("ír", "ir")
    kind, s = plain[-2:], plain[:-2]
    if kind not in ("ar", "er", "ir"): return out
    stems = {s}
    for a, b in (("e", "ie"), ("o", "ue"), ("e", "i"), ("o", "u"), ("u", "ue"), ("i", "í"), ("u", "ú")):
        i = s.rfind(a)
        if i >= 0: stems.add(s[:i] + b + s[i + 1:])
    if s.startswith("e"): stems.add("ye" + s[1:])
    if s.startswith("o"): stems.add("hue" + s[1:])
    for x in list(stems):
        for a, b in (("c", "qu"), ("g", "gu"), ("z", "c"), ("gu", "gü"), ("c", "zc"), ("c", "z"), ("g", "j"), ("gu", "g"), ("u", "uy")):
            if x.endswith(a): stems.add(x[: -len(a)] + b)
    for x in stems:
        for e in (ES_AR if kind == "ar" else ES_ER): out.add(x + e)
        out.add(x + ("e" if kind == "ar" else "a"))
    out |= {plain + e for e in ES_FUTURE}
    out |= {plain + p for p in ES_PRONOUNS} | {verb + p for p in ES_PRONOUNS}
    for x in stems:
        gerund = x + ("ándo" if kind == "ar" else "iéndo")
        out |= {gerund + p for p in ES_PRONOUNS}
    key = max((k for k in ES_IRREGULAR if verb.endswith(k)), key=len, default=None)
    if key and (key not in ("ser", "ir", "ver", "dar") or verb == key or (key == "ver" and verb == "prever")):
        head = verb[: -len(key)]
        for f in ES_IRREGULAR[key].split():
            if f[0] == "+": out |= {head + f[1:] + e for e in ES_FUTURE}
            elif f[0] == "~": out |= {head + f[1:] + e for e in ES_STRONG}
            else: out.add(head + f)
    return out


def spanish_noun(word):
    out = {word + "s", word + "es", word + "a", word + "as"}
    if word.endswith("z"): out.add(word[:-1] + "ces")
    if word.endswith("o"): out |= {word[:-1] + "a", word[:-1] + "os", word[:-1] + "as"}
    for a, b in (("ón", "on"), ("án", "an"), ("és", "es"), ("ín", "in"), ("ús", "us"), ("ás", "as")):
        if word.endswith(a): out |= {word[: -len(a)] + b + e for e in ("es", "a", "as")}
    if word.endswith("en"): out.add(word[:-2].translate(ES_ACCENT) + "enes")
    return out


# ---------------------------------------------------------------- Italienisch

IT_PRONOUNS = "mi ti si ci vi lo la li le ne gli".split()
IT_ARE = ("o i a iamo ate ano avo avi ava avamo avate avano ai asti ò ammo aste arono ino iate assi asse assimo assero "
          "ato ata ati ate ando ante erò erai erà eremo erete eranno erei eresti erebbe eremmo ereste erebbero").split()
IT_ERE = ("o i e iamo ete ono evo evi eva evamo evate evano ei etti esti é ette emmo este erono ettero a ano iate essi esse "
          "essimo essero uto uta uti ute endo ente erò erai erà eremo erete eranno erei eresti erebbe eremmo ereste erebbero").split()
IT_IRE = ("o i e iamo ite ono isco isci isce iscono isca iscano ivo ivi iva ivamo ivate ivano ii isti ì immo iste irono a ano "
          "iate issi isse issimo issero ito ita iti ite endo ente irò irai irà iremo irete iranno irei iresti irebbe iremmo ireste irebbero").split()
IT_FUTURE = "ò ai à emo ete anno ei esti ebbe emmo este ebbero".split()
IT_STRONG = "i e ero".split()
IT_IRREGULAR = {
    "essere": "sono sei è siamo siete ero eri era eravamo eravate erano fui fosti fu fummo foste furono fossi fosse fossimo fossero sia siano siate stato stata stati state essendo +sar",
    "avere": "ho hai ha abbiamo avete hanno abbia abbiano abbiate avuto avuta avuti avute +avr ~ebb", "fare": "faccio fai fa facciamo fate fanno facevo facevi faceva facevamo facevate facevano faccia facciano facessi facesse facessero fatto fatta fatti fatte facendo facemmo facesti +far ~fec",
    "dire": "dico dici dice diciamo dite dicono dicevo dicevi diceva dicevamo dicevano dica dicano dicessi dicesse dicessero detto detta detti dette dicendo +dir ~diss", "andare": "vado vai va vanno vada vadano +andr",
    "stare": "sto stai sta stiamo state stanno stia stiano stessi stesse stessero +star stetti stette stettero", "dare": "do dai dà diamo date danno dia diano dessi desse dessero diedi diede diedero +dar",
    "venire": "vengo vieni viene vengono venga vengano venuto venuta venuti venute +verr ~venn", "tenere": "tengo tieni tiene tengono tenga tengano +terr ~tenn", "potere": "posso puoi può possiamo possono possa possano +potr",
    "volere": "voglio vuoi vuole vogliamo vogliono voglia vogliano +vorr ~voll", "dovere": "devo devi deve dobbiamo devono debba debbano +dovr", "sapere": "so sai sa sappiamo sanno sappia sappiano +sapr ~sepp",
    "vedere": "visto vista visti viste +vedr ~vid", "bere": "bevo bevi beve beviamo bevete bevono beveva bevuto bevendo beva +berr ~bevv", "uscire": "esco esci esce escono esca escano", "morire": "muoio muori muore muoiono muoia morto morta morti morte",
    "porre": "pongo poni pone poniamo ponete pongono poneva ponevano ponendo ponga posto posta posti poste +porr ~pos", "trarre": "traggo trai trae traggono traeva traendo tratto tratta tratti tratte +trarr ~trass", "durre": "duco duci duce ducono duceva ducendo dotto dotta dotti dotte +durr ~duss",
    "rimanere": "rimango rimangono rimanga rimasto rimasta rimasti rimaste +rimarr ~rimas", "scegliere": "scelgo scelgono scelga scelto scelta scelti scelte ~scels", "ogliere": "olgo olgono olga olto olta olti olte ~ols", "salire": "salgo salgono salga", "sedere": "siedo siedi siede siedono sieda",
    "nascere": "nato nata nati nate ~nacqu", "scere": "sciuto sciuta sciuti sciute ~bb", "vivere": "vissuto vissuta ~viss +vivr", "scrivere": "scritto scritta scritti scritte ~scriss", "leggere": "letto letta letti lette ~less",
    "rompere": "rotto rotta rotti rotte ~rupp", "mettere": "messo messa messi messe ~mis", "correre": "corso corsa corsi corse ~cors", "prendere": "preso presa presi prese ~pres", "endere": "eso esa esi ese ~es", "idere": "iso isa isi ise ~is",
    "udere": "uso usa usi use ~us", "ondere": "oso osa osi ose osto osta osti oste ~os", "dere": "so sa si se ~s", "ngere": "nto nta nti nte ~ns", "ggere": "tto tta tti tte ~ss", "gere": "so sa si se to ta ti te ~s", "olvere": "olto olta olti olte ~ols",
    "cuocere": "cotto cotta cotti cotte", "cadere": "~cadd +cadr", "piacere": "piaccio piacciono piaccia piaciuto piaciuta ~piacqu", "tacere": "taccio tacciono taciuto ~tacqu", "muovere": "mosso mossa mossi mosse ~moss", "aprire": "aperto aperta aperti aperte", "offrire": "offerto offerta offerti offerte", "coprire": "coperto coperta coperti coperte",
}


def italian_verb(verb):
    out = set()
    if verb.endswith("si") and verb[-3:-2] == "r":
        verb = verb[:-2] + ("re" if verb.endswith("rsi") and verb[-4:-3] == "r" else "e")
    endings = {"are": IT_ARE, "ere": IT_ERE, "ire": IT_IRE}.get(verb[-3:])
    if endings:
        s = verb[:-3]
        stems = {s}
        if s.endswith(("c", "g")): stems.add(s + "h")
        if s.endswith("i"): stems.add(s[:-1])
        out |= {x + e for x in stems for e in endings}
    out |= {verb[:-1] + p for p in IT_PRONOUNS}
    if endings: out |= {verb[:-3] + ("ando" if verb.endswith("are") else "endo") + p for p in IT_PRONOUNS}
    # Alle passenden Muster, denn "rispondere" folgt "ondere" und nicht jedes Muster gilt für jedes Verb.
    for key, forms in IT_IRREGULAR.items():
        if not verb.endswith(key) or (key in ("dare", "stare", "fare", "dire", "bere", "avere") and len(verb) - len(key) > 5): continue
        head = verb[: -len(key)]
        for f in forms.split():
            if f[0] == "+": out |= {head + f[1:] + e for e in IT_FUTURE}
            elif f[0] == "~": out |= {head + f[1:] + e for e in IT_STRONG}
            else: out.add(head + f)
    return out


def italian_noun(word):
    out = set()
    s = word[:-1]
    if word.endswith("o"): out |= {s + "i", s + "a", s + "e", s + "hi", s + "he"}
    if word.endswith("io"): out |= {word[:-2] + "i", word[:-2] + "ie", word[:-2] + "e"}
    if word.endswith("a"): out |= {s + "e", s + "i", s + "he", s + "hi"}
    if word.endswith(("cia", "gia")): out.add(word[:-2] + "e")
    if word.endswith("e"): out |= {s + "i"}
    if word.endswith("tore"): out |= {word[:-4] + "trice", word[:-4] + "trici"}
    return out


RULES = {
    "fr": (french_verb, french_noun, french_noun),
    "en": (english_verb, english_noun, english_adjective),
    "es": (spanish_verb, spanish_noun, spanish_noun),
    "it": (italian_verb, italian_noun, italian_noun),
}


def forms(language, word, kind):
    """`kind`: verb, noun oder adjective."""
    verb, noun, adjective = RULES[language]
    rule = {"verb": verb, "noun": noun, "adjective": adjective}.get(kind)
    return rule(word) if rule and len(word) > 1 else set()
