"""Le parole di un testo per la ricerca per parole chiave: in minuscolo, ridotte alla radice italiana, senza le
parole vuote, con i codici interi («TK/2026/00114», «P00013»). «fattura», «fatture» e «fatturare» danno la stessa
radice, «perché» e «perche» pure.

È lo stesso algoritmo della ricerca full-text di PostgreSQL in italiano (Snowball, https://snowballstem.org,
licenza BSD), scritto qui per non dipendere dal database né da una libreria: l'hub su SQLite e le istanze su
Postgres trovano le stesse cose. La lista delle parole vuote è quella di Snowball, più poche parole delle domande
(«cosa», «dice»...)."""
import re
from functools import lru_cache

# parole vuote italiane di Snowball (le stesse di PostgreSQL), più quelle che la ricerca toglieva già
VUOTE = frozenset("""
ad al allo ai agli all agl alla alle con col coi da dal dallo dai dagli dall dagl dalla dalle di del dello dei degli
dell degl della delle in nel nello nei negli nell negl nella nelle su sul sullo sui sugli sull sugl sulla sulle per tra
contro io tu lui lei noi voi loro mio mia miei mie tuo tua tuoi tue suo sua suoi sue nostro nostra nostri nostre vostro
vostra vostri vostre mi ti ci vi lo la li le gli ne il un uno una ma ed se perché anche come dov dove che chi cui non
più quale quanto quanti quanta quante quello quelli quella quelle questo questi questa queste si tutto tutti a c e i l
o ho hai ha abbiamo avete hanno abbia abbiate abbiano avrò avrai avrà avremo avrete avranno avrei avresti avrebbe
avremmo avreste avrebbero avevo avevi aveva avevamo avevate avevano ebbi avesti ebbe avemmo aveste ebbero avessi
avesse avessimo avessero avendo avuto avuta avuti avute sono sei è siamo siete sia siate siano sarò sarai sarà saremo
sarete saranno sarei saresti sarebbe saremmo sareste sarebbero ero eri era eravamo eravate erano fui fosti fu fummo
foste furono fossi fosse fossimo fossero essendo faccio fai facciamo fanno faccia facciate facciano farò farai farà
faremo farete faranno farei faresti farebbe faremmo fareste farebbero facevo facevi faceva facevamo facevate facevano
feci facesti fece facemmo faceste fecero facessi facesse facessimo facessero facendo sto stai sta stiamo stanno stia
stiate stiano starò starai starà staremo starete staranno starei staresti starebbe staremmo stareste starebbero stavo
stavi stava stavamo stavate stavano stetti stesti stette stemmo steste stettero stessi stesse stessimo stessero stando
cosa dice quali tutte the and
""".split())

# una parola, o un codice fatto di pezzi uniti da / . - (TK/2026/00114, 18/08/2026, e-mail, sito.it)
PAROLA = re.compile(r"[^\W_]+(?:[/.\-][^\W_]+)*")
SEPARATORI = re.compile(r"[/.\-]")


def parole(testo):
    """L'insieme delle parole del testo come le confronta la ricerca."""
    risultato = set()
    for pezzo in PAROLA.findall((testo or "").lower()):
        if SEPARATORI.search(pezzo):
            risultato.add(pezzo)                               # il codice o la parola composta, intera
            if any(c.isdigit() for c in pezzo):
                continue
            for parte in SEPARATORI.split(pezzo):              # e-mail: anche «e» (vuota) e «mail»
                _aggiungi(risultato, parte)
        else:
            _aggiungi(risultato, pezzo)
    return risultato


def campo(titolo, testo):
    """Il campo `parole` di un frammento: le parole di titolo e testo tra spazi, con uno spazio in testa e in coda,
    così la ricerca trova con un `contains` su « parola » i frammenti che ne contengono almeno una."""
    return " " + " ".join(sorted(parole(f"{titolo} {testo}"))) + " "


def _aggiungi(risultato, parola):
    if len(parola) < 2 or parola in VUOTE:
        return
    risultato.add(parola if any(c.isdigit() for c in parola) else radice(parola))


# ---------- Snowball italiano ----------

VOCALI = frozenset("aeiouàèìòù")
FINALI = frozenset("aeioàèìò")
ACUTE = str.maketrans("áéíóú", "àèìòù")

PRONOMI = sorted("""ci gli la le li lo mi ne si ti vi sene gliela gliele glieli glielo gliene mela mele meli melo mene
tela tele teli telo tene cela cele celi celo cene vela vele veli velo vene""".split(), key=len, reverse=True)

GRUPPO_R2 = """anza anze ico ici ica ice iche ichi ismo ismi abile abili ibile ibili ista iste isti istà istè istì oso
osi osa ose mente atrice atrici ante anti""".split()
SUFFISSI = sorted(GRUPPO_R2 + """azione azioni atore atori logia logie uzione uzioni usione usioni enza enze amento
amenti imento imenti amente ità ivo ivi iva ive""".split(), key=len, reverse=True)

VERBALI = sorted("""ammo ando ano are arono asse assero assi assimo ata ate ati ato ava avamo avano avate avi avo emmo
enda ende endi endo erà erai eranno ere erebbe erebbero erei eremmo eremo ereste eresti erete erò erono essero ete eva
evamo evano evate evi evo Yamo iamo immo irà irai iranno ire irebbe irebbero irei iremmo iremo ireste iresti irete irò
irono isca iscano isce isci isco iscono issero ita ite iti ito iva ivamo ivano ivate ivi ivo ono uta ute uti uto ar
ir""".split(), key=len, reverse=True)


def _preludio(parola):
    parola = parola.translate(ACUTE).replace("qu", "qU")
    lettere = list(parola)
    for i in range(1, len(lettere) - 1):                          # i e u tra due vocali fanno da consonanti
        if lettere[i] in "iu" and lettere[i - 1] in VOCALI and lettere[i + 1] in VOCALI:
            lettere[i] = lettere[i].upper()
    return "".join(lettere)


def _dopo(parola, inizio):
    """La posizione dopo la prima consonante che segue una vocale, a partire da `inizio`."""
    i = inizio
    while i < len(parola) and parola[i] not in VOCALI:
        i += 1
    while i < len(parola) and parola[i] in VOCALI:
        i += 1
    return i + 1 if i < len(parola) else len(parola)


def _regioni(parola):
    n = len(parola)
    rv = n
    if n >= 2:
        if parola[0] in VOCALI and parola[1] not in VOCALI:       # vocale-consonante: dopo la vocale seguente
            rv = next((i + 1 for i in range(2, n) if parola[i] in VOCALI), n)
        elif parola[0] in VOCALI:                                 # due vocali: dopo la consonante seguente
            rv = next((i + 1 for i in range(2, n) if parola[i] not in VOCALI), n)
        elif parola[1] not in VOCALI:                             # due consonanti: dopo la vocale seguente
            rv = next((i + 1 for i in range(2, n) if parola[i] in VOCALI), n)
        else:                                                     # consonante-vocale: dopo la terza lettera
            rv = min(3, n)
    r1 = _dopo(parola, 0)
    r2 = _dopo(parola, r1)
    return rv, r1, r2


def _finisce(parola, suffissi):
    return next((s for s in suffissi if parola.endswith(s)), None)


def _pronome(parola, rv):
    s = _finisce(parola, PRONOMI)
    if not s:
        return parola
    prima = parola[:-len(s)]
    for verbo in ("ando", "endo"):
        if prima.endswith(verbo) and len(prima) - len(verbo) >= rv:
            return prima
    for verbo in ("ar", "er", "ir"):
        if prima.endswith(verbo) and len(prima) - len(verbo) >= rv:
            return prima + "e"
    return parola


def _standard(parola, rv, r1, r2):
    """(parola, tolto): il passo 1 di Snowball. tolto=False se il suffisso più lungo non sta nella sua regione."""
    s = _finisce(parola, SUFFISSI)
    if not s:
        return parola, False
    inizio = len(parola) - len(s)
    resto = parola[:inizio]

    def in_r2(pezzo, base):
        return base.endswith(pezzo) and len(base) - len(pezzo) >= r2

    if s in GRUPPO_R2:
        return (resto, True) if inizio >= r2 else (parola, False)
    if s in ("azione", "azioni", "atore", "atori"):
        if inizio < r2:
            return parola, False
        return (resto[:-2] if in_r2("ic", resto) else resto), True
    if s in ("logia", "logie"):
        return (resto + "log", True) if inizio >= r2 else (parola, False)
    if s in ("uzione", "uzioni", "usione", "usioni"):
        return (resto + "u", True) if inizio >= r2 else (parola, False)
    if s in ("enza", "enze"):
        return (resto + "ente", True) if inizio >= r2 else (parola, False)
    if s in ("amento", "amenti", "imento", "imenti"):
        return (resto, True) if inizio >= rv else (parola, False)
    if s == "amente":
        if inizio < r1:
            return parola, False
        if in_r2("iv", resto):
            resto = resto[:-2]
            if in_r2("at", resto):
                resto = resto[:-2]
        else:
            altro = _finisce(resto, ("abil", "os", "ic"))
            if altro and in_r2(altro, resto):
                resto = resto[:-len(altro)]
        return resto, True
    if s == "ità":
        if inizio < r2:
            return parola, False
        altro = _finisce(resto, ("abil", "ic", "iv"))
        if altro and in_r2(altro, resto):
            resto = resto[:-len(altro)]
        return resto, True
    # ivo ivi iva ive
    if inizio < r2:
        return parola, False
    if in_r2("at", resto):
        resto = resto[:-2]
        if in_r2("ic", resto):
            resto = resto[:-2]
    return resto, True


def _verbale(parola, rv):
    s = _finisce(parola[rv:], VERBALI)
    return parola[:-len(s)] if s else parola


def _vocale(parola, rv):
    if parola and parola[-1] in FINALI and len(parola) - 1 >= rv:
        parola = parola[:-1]
        if parola.endswith("i") and len(parola) - 1 >= rv:
            parola = parola[:-1]
    if parola.endswith(("ch", "gh")) and len(parola) - 2 >= rv:
        parola = parola[:-1]
    return parola


@lru_cache(maxsize=200_000)
def radice(parola):
    """La radice italiana di una parola in minuscolo (Snowball): «fatture» → «fattur», «rinnovare» → «rinnov»."""
    p = _preludio(parola)
    rv, r1, r2 = _regioni(p)
    p = _pronome(p, rv)
    p, tolto = _standard(p, rv, r1, r2)
    if not tolto:
        p = _verbale(p, rv)
    p = _vocale(p, rv)
    return p.replace("I", "i").replace("U", "u")
