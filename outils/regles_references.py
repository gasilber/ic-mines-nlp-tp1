"""Les règles qui construisent, à partir du texte, les références que l'API ne donne pas.

`prepare.py` les applique aux 300 décisions. Leurs sorties ont été relues. `corrections.json` remplace
celles qui étaient fausses. Les conventions qu'elles mettent en œuvre sont décrites dans docs/conception.md.
"""

import re
import unicodedata

MOIS = ["janvier", "février", "mars", "avril", "mai", "juin", "juillet", "août",
        "septembre", "octobre", "novembre", "décembre"]
MOIS_ABREGES = {"janv.": 1, "févr.": 2, "fév.": 2, "avr.": 4, "juil.": 7, "sept.": 9, "oct.": 10, "nov.": 11, "déc.": 12}
R_DATE = r"(?P<j>1er|\d{1,2})\s+(?P<m>" + "|".join(MOIS) + r")\s+(?P<a>\d{4})"
JURIDICTION = r"(?:cour|tribunal|conseil|juridiction|commission|bureau)\b"


def sans_accents(s):
    return "".join(c for c in unicodedata.normalize("NFD", s) if unicodedata.category(c) != "Mn")


def date_iso(m):
    return f"{int(m['a']):04d}-{MOIS.index(m['m'].lower()) + 1:02d}-{int(m['j'].lower().replace('er', '')):02d}"


def dispositif(texte):
    """Le texte à partir de « PAR CES MOTIFS »."""
    k = texte.find("PAR CES MOTIFS")
    return texte[k:] if k >= 0 else ""


def sans_president(s):
    """« chambre de l'instruction de la cour d'appel de Paris, 2e section » devient « cour d'appel de Paris »."""
    s = re.sub(r"^.*?(?=" + JURIDICTION + ")", "", s.strip(), flags=re.I)
    return s.split(",")[0].strip()


# ---------------------------------------------------------------- niveau 1

def attaquee_criminelle(texte, zones):
    """La décision attaquée d'un arrêt de la chambre criminelle, lue dans l'introduction :
    « contre l'arrêt de la cour d'appel de Nancy, chambre correctionnelle, en date du 18 janvier 2024 »."""
    debut, fin = (zones.get("introduction") or [(0, len(texte))])[0]
    m = re.search(r"contre\s+(?:l'|le\s+|la\s+)\w+(?:\s+n°\s*\d+)?\s+(?:du|de\s+la|de\s+l')\s+(?:premier\s+président\s+de\s+la\s+)?"
                  r"(?P<jur>[^\n]+?),?\s+en date du\s+" + R_DATE, texte[debut:fin], re.I)
    if not m or not re.match(r"(?:chambre|" + JURIDICTION + ")", m["jur"], re.I):
        return None
    return {"date": date_iso(m), "juridiction": sans_president(m["jur"])}


def visa(texte):
    """Les lignes « Vu … » avant le dispositif, sans « Vu », sans l'article qui suit et sans la ponctuation finale."""
    fin = texte.find("PAR CES MOTIFS")
    lignes = re.finditer(r"(?m)^[ \t]*Vu\s+(?P<v>[^\n]+?)\s*[:;.]?[ \t]*$", texte[:fin if fin >= 0 else len(texte)])
    return [re.sub(r"^(?:l'|les\s+|la\s+|le\s+)", "", m["v"].strip()) for m in lignes]


# ---------------------------------------------------------------- niveau 2

def renvoi(texte, solution):
    """La juridiction de renvoi d'une cassation, d'une annulation ou d'un rabat. Elle vaut « aucune » sans renvoi."""
    if solution not in ("cassation", "annulation", "rabat"):
        return None
    for ligne in dispositif(texte).split("\n"):     # « CASSE ET ANNULE, mais seulement en ce qu'il … renvoie » cite l'arrêt attaqué
        if re.match(r"\s*(?:CASSE|ANNULE|-)", ligne):
            continue
        m = re.search(r"\brenvoie\b[^;\n]*?\bdevant\s+(?:la\s+|le\s+|l')?(?P<jur>[^;\n]+)", ligne, re.I)
        if m:
            break
    else:
        return "aucune"
    jur = re.split(r",|\s+autrement\s+compos|\s+à\s+ce\s+désign", m["jur"])[0]
    jur = re.sub(r"^(?:la\s+)?juridiction\s+du\s+premier\s+président\s+de\s+(?:la\s+)?", "", jur)
    jur = re.sub(r"^(?:le\s+)?président\s+du\s+", "", jur)
    return sans_president(jur)


def article_700(texte):
    """Les sommes, en euros, du paragraphe « En application de l'article 700 du code de procédure civile » du dispositif."""
    m = re.search(r"(?m)^[ \t]*(?:En application de|Vu) l'article 700 du code de procédure civile[^\n]*", dispositif(texte))
    if not m:
        return None
    return [int(re.sub(r"\D", "", s)) for s in re.findall(r"(\d[\d   ]*?)\s*euros", m.group(0))]


def role(fonction):
    """Le rôle d'un magistrat, d'après sa fonction écrite."""
    f = sans_accents(fonction.lower()).strip()
    if re.search(r"faisant fonction de presidente?\b", f) or re.fullmatch(r"presidente?", f):
        return "president"
    if "rapporteur" in f:
        return "rapporteur"
    if "doyen" in f:
        return "doyen"
    if "avocat" in f:
        return "avocat_general"
    if "greffi" in f:
        return "greffier"
    if "referendaire" in f:
        return "conseiller_referendaire"
    if f.startswith("conseill"):
        return "conseiller"
    return None


ROLES = ["president", "rapporteur", "doyen", "conseiller", "conseiller_referendaire", "avocat_general", "greffier"]


def composition(texte):
    """Le nombre de magistrats présents pour chaque rôle, lu dans « où étaient présents … greffier de chambre ».

    Les noms sont lus pour être comptés, mais ne sont pas gardés : la loi interdit de réutiliser l'identité
    des magistrats et des greffiers pour analyser leurs pratiques (art. L. 111-13 du code de l'organisation
    judiciaire).
    """
    m = re.search(r"où étaient présente?s\s+(.{0,2000}?greffi\w+\s+de\s+chambre)", texte, re.S)
    if not m:
        return None
    corps = " ".join(m.group(1).split())
    personnes, attente, pluriel = [], [], False
    for morceau in re.split(r",\s*(?:et\s+)?|\s+et\s+", corps):
        morceau = morceau.strip()
        civilite = re.match(r"(MM\.|Mmes|M\.|Mme)\s+(?P<nom>.+?)(?:\s+(?P<fonction>(?:conseill|présidente?\b|avocat|premier|greffi).*))?$", morceau)
        if civilite:
            attente.append(civilite["nom"])
            pluriel = civilite.group(1) in ("MM.", "Mmes")
            if civilite["fonction"] and role(civilite["fonction"]):     # « Mme X conseillère doyenne », sans virgule
                personnes += [{"nom": nom, "role": role(civilite["fonction"])} for nom in attente]
                attente, pluriel = [], False
        elif role(morceau):
            personnes += [{"nom": nom, "role": role(morceau)} for nom in attente]
            attente, pluriel = [], False
        elif pluriel and morceau:
            attente.append(morceau)
    return {r: n for r in ROLES if (n := sum(p["role"] == r for p in personnes))}


CHAMBRES_CITEES = {"1re civ.": "civ1", "2e civ.": "civ2", "3e civ.": "civ3", "com.": "comm", "soc.": "soc",
                   "crim.": "cr", "ass. plén.": "pl", "ch. mixte": "mi", "ch. mixte.": "mi"}
R_CITATION = re.compile(r"(?P<ch>1re Civ\.|2e Civ\.|3e Civ\.|Com\.|Soc\.|Crim\.|Ass\. [Pp]lén\.|Ch\. mixte\.?)\s*,\s*"
                        r"(?P<j>1er|\d{1,2})\s+(?P<m>[a-zéû]+\.?)\s+(?P<a>\d{4})\s*,\s*(?:pourvois?\s+)?n°\s*(?P<n>\d{2}-\d{2}\.\d{3})"
                        r"(?:\s+et\s+(?P<n2>\d{2}-\d{2}\.\d{3}))?")


def arrets_cites(texte, numero):
    """Les arrêts de la Cour de cassation cités sous la forme « 1re Civ., 10 avril 2013, pourvoi n° 12-10.177 ».
    Les avis de la Cour (« Avis de la Cour de cassation, 28 juin 2023, n° 23-70.003 ») n'en font pas partie."""
    vus = set()
    for m in R_CITATION.finditer(texte):
        mois = m["m"].lower()
        mois = MOIS.index(mois) + 1 if mois in MOIS else MOIS_ABREGES.get(mois)
        if mois is None or m["n"] == numero:
            continue
        jour = int(m["j"].lower().replace("er", ""))
        for n in (m["n"], m["n2"]):
            if n:
                vus.add((CHAMBRES_CITEES[m["ch"].lower()], f"{int(m['a']):04d}-{mois:02d}-{jour:02d}", n))
    return [{"chambre": c, "date": d, "numero": n} for c, d, n in sorted(vus, key=lambda x: (x[1], x[2]))]


# ---------------------------------------------------------------- défi

# Une clause de version (« dans sa rédaction issue de la loi n° … ») nomme des textes qui ne sont pas visés.
R_VERSION = re.compile(r"(?:,\s*)?(?:(?:ce\s+dernier(?:\s+texte)?|le\s+premier|le\s+second|les\s+derniers|ces\s+\w+\s+derniers)\s+)?"
                       r"\bdans\s+(?:sa|leur|ses|leurs)\s+(?:rédactions?|versions?)\b")
DEBUT_TEXTE = r"(?:du\s+|de\s+la\s+|de\s+l'|des\s+)(?:même\s+code|code|loi|décret|ordonnance|règlement|directive|[Cc]onvention|[Tt]raité|[Cc]harte|Déclaration|accord|avenant|[A-Z]{3,})"
FIN_VERSION = re.compile(r",?\s+et\s+(?=(?:l'|les\s+)?(?:articles?\s+)?(?:L|R|D|A|Lp)?\.?\s*\d)"
                         r"|,\s*(?=" + DEBUT_TEXTE + r")"
                         r"|,\s*(?=(?:le\s+premier|le\s+second|les\s+derniers|ces\s+\w+\s+derniers|ce\s+dernier)\b)")
R_DESCRIPTION = re.compile(r",?\s+(?:relati(?:f|ve|fs|ves)\s|portant\s|sur\s+les\s|modifiant\s)"
                           r".*?(?=,\s*(?:et\s+)?(?:l'|les\s+)articles?\b|\s+et\s+(?:l'|les\s+)articles?\b|$)")
R_SUBDIVISION = re.compile(r",?\s*(?:alinéas?|paragraphes?|points?|§)\s+(?:\d+|[IVX]+)(?:er)?(?:\s+(?:et|à)\s+\d+(?:er)?)*"
                           r"|,\s*[IVX]+(?=\s*,|\s+du\s|\s+de\s)|,?\s*\d+°|,\s*[a-z]\)")
R_TEXTE = re.compile(r"(?:du\s+|de\s+la\s+|de\s+l'|des\s+)(?P<texte>(?:même\s+code|code|loi|décret|ordonnance|règlement|directive|[Cc]onvention"
                     r"|[Tt]raité|[Cc]harte|Déclaration|accord|avenant|[A-Z]{3,}).*?)"
                     r"(?=\s*,|\s+et\s+(?:l'|les\s+|le\s+)?(?:articles?\b|principes?\b|(?:L|R|D|A|Lp)\.\s*\d|\d)|$)")
R_ARTICLE = re.compile(r"(?P<art>(?:(?:Lp|LO|L|R|D|A)\.\s*)?\d+(?:[-.]\d+)*(?:-[IVX]+)?(?:er)?(?:\s+(?:bis|ter|quater)\b)?)"
                       r"(?:\s+à\s+(?P<fin>(?:(?:Lp|LO|L|R|D|A)\.\s*)?\d+(?:-\d+)*))?")


def intervalle(debut, fin):
    """« 20 à 22 » donne 20, 21 et 22. « 380-1 à 380-15 » donne 380-1 à 380-15, quand les deux bornes ne diffèrent que par leur dernier nombre."""
    a, b = debut.rsplit("-", 1) if "-" in debut else ("", debut), fin.rsplit("-", 1) if "-" in fin else ("", fin)
    if a[0] != b[0] or not a[1].isdigit() or not b[1].isdigit() or int(b[1]) - int(a[1]) > 50:
        return [debut, fin]
    return [f"{a[0]}-{k}" if a[0] else str(k) for k in range(int(a[1]), int(b[1]) + 1)]


def nom_de_texte(s):
    s = re.sub(r"\s+", " ", s).strip(" ,")
    return re.split(r",|\s+(?:relati(?:f|ve|fs|ves)|portant|sur les|modifiant)\s", s)[0].strip()


def articles_d_une_ligne(ligne):
    """Les couples (article, texte) d'une ligne de visa."""
    s = " ".join(ligne.split())
    while (m := R_VERSION.search(s)):            # retire les clauses de version, en gardant le séparateur qui les suit
        f = FIN_VERSION.search(s, m.end())
        if not f:
            s = s[:m.start()]
        else:
            s = s[:m.start()] + (" et " if re.search(r"\bet\s*$", f.group(0)) else ", ") + s[f.end():]
    s = R_DESCRIPTION.sub("", s)
    s = re.sub(r"\b(?:alinéas?|paragraphes?)\s+\d+(?:er)?(?:\s+(?:et|à)\s+\d+(?:er)?)*\s+de\s+l'(?=article)", "", s)
    s = R_SUBDIVISION.sub("", s)
    resultat, attente, dernier_code, p = [], [], None, 0
    while p < len(s):
        t = R_TEXTE.match(s, p)
        if t:
            nom = nom_de_texte(t["texte"])
            if nom.startswith("même code"):
                nom = dernier_code or nom
            elif nom.lower().startswith("code") or re.fullmatch(r"[A-Z]{3,}", nom):
                dernier_code = nom
            resultat += [{"article": a, "texte": nom} for a in attente]
            attente, p = [], t.end()
            continue
        a = R_ARTICLE.match(s, p)
        if a and (p == 0 or not s[p - 1].isalnum()):
            art = re.sub(r"\s+", " ", a["art"])
            attente += intervalle(art, re.sub(r"\s+", " ", a["fin"])) if a["fin"] else [art]
            p = a.end()
            continue
        p += 1
    return resultat


def articles(lignes):
    """Les articles visés par une décision, chacun avec le texte auquel il appartient, sans doublon."""
    vus, resultat = set(), []
    for ligne in lignes:
        for r in articles_d_une_ligne(ligne):
            cle = (r["article"], r["texte"])
            if cle not in vus:
                vus.add(cle)
                resultat.append(r)
    return resultat
