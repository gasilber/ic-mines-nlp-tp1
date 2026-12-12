"""Les règles d'extraction : une fonction par champ.

Chaque fonction reçoit une décision (`Decision`, voir `donnees.py`) et rend la valeur du champ. Elle rend None
quand elle ne la trouve pas. `numero` et `date` sont écrites en exemple. Les six autres champs du niveau 1
sont à écrire. Le niveau 2 et le défi sont pour aller plus loin. Les formes attendues et les conventions
sont dans le README.
"""

import re
import unicodedata

MOIS = [
    "janvier",
    "février",
    "mars",
    "avril",
    "mai",
    "juin",
    "juillet",
    "août",
    "septembre",
    "octobre",
    "novembre",
    "décembre",
]


def numero(d):
    """Le numéro du pourvoi, comme "24-12.468".

    Exemple : le premier numéro de cette forme dans le texte, comme dans « Pourvoi n° Y 24-12.468 ».
    """
    m = re.search(r"\b\d{2}-\d{2}\.\d{3}\b", d.texte)
    return m.group(0) if m else None


def date(d):
    """La date de la décision, au format AAAA-MM-JJ, comme "2025-12-18".

    Exemple : la date de la ligne « ARRÊT DE LA COUR DE CASSATION, TROISIÈME CHAMBRE CIVILE, DU 18 DÉCEMBRE 2025 ».
    """
    m = re.search(
        r"ARRÊT DE LA COUR DE CASSATION,.*?\sDU\s+(1ER|\d{1,2})\s+(\w+)\s+(\d{4})",
        d.texte,
        re.S,
    )
    if not m:
        return None
    jour, mois, annee = m.groups()
    if mois.lower() not in MOIS:
        return None
    jour = 1 if jour == "1ER" else int(jour)
    return f"{annee}-{MOIS.index(mois.lower()) + 1:02d}-{jour:02d}"


def chambre(d):
    """La chambre : "civ1", "civ2", "civ3", "comm", "soc" ou "cr"."""
    m = re.search(r"(CIV|COMM|SOC)\.\s+([1-3])?", d.texte)
    if not m:
        m = re.search(r"CHAMBRE\sCRIMINELLE", d.texte)
        if not m:
            return None
        return "cr"
    type_chambre, numero_chambre = m.groups()
    if numero_chambre:
        return f"{type_chambre.lower()}{numero_chambre}"
    return f"{type_chambre.lower()}"


def formation(d):
    """La formation : "f" (restreinte), "fs" (section) ou "fp" (plénière de chambre)."""
    m = re.search(r"Arrêt\s+n°\s\d+\s(FS|FD|F)", d.texte)
    if not m:
        m = re.search(r"N°\s\w\s\S+\s(FS|FD|F)", d.texte)
    if not m:
        return None
    formation = m.group(1)
    return formation.lower()


def publication(d):
    """La liste des publications, comme ["b"] ou ["b", "r"]. Une décision non publiée donne ["n"]."""
    m = re.search(r"(FS|FD|F)-(B)\+?(R)?", d.texte)
    if not m:
        return ["n"]
    _, b, r = m.groups()
    if not b:
        return ["n"]
    if not r:
        return ["b"]
    return ["b", "r"]


def solution(d):
    """La solution : "cassation", "rejet", "irrecevabilite", "nonlieu", "annulation", "rabat", "designation" ou "renvoi"."""
    source = d.zone("introduction")
    if source == "":
        source = d.texte
    matches = re.findall(
        r"\b(Rejet|Non-lieu|NON-LIEU|Irrecevabilité|Annulation|Désignation|Designation|DESIGNATION|Rejet|REJET|Rabat|Cassation|CASSATION PARTIELLE|CASSATION)\b",
        source,
    )

    if len(matches) == 0:
        return None

    for m in matches:
        solution = m.lower()
        solution = re.sub(r"é", "e", solution)
        solution = re.sub(r"-", "", solution)
        if solution == "cassation":
            continue
        return solution.split(" ")[0]

    return "cassation"


def attaquee(d):
    """La décision attaquée : un dictionnaire comme {"date": "2024-03-26", "juridiction": "cour d'appel de Rennes"}."""
    return None  # à écrire


def visa(d):
    """La liste des textes visés, une entrée par ligne « Vu … », comme ["article 1240 du code civil"]."""
    return None  # à écrire


# ---------------------------------------------------------------- niveau 2, pour aller plus loin


def renvoi(d):
    """La juridiction devant laquelle la Cour renvoie l'affaire, comme "cour d'appel de Paris". Elle vaut "aucune" sans renvoi.

    Le champ n'est noté que pour les cassations, les annulations et les rabats d'arrêt.
    """
    return None  # à écrire


def article_700(d):
    """Les sommes, en euros, du paragraphe « En application de l'article 700 du code de procédure civile » du dispositif,
    comme [3000]. La liste est vide quand la Cour rejette les demandes."""
    return None  # à écrire


def composition(d):
    """Le nombre de magistrats présents pour chaque rôle, comme {"president": 1, "rapporteur": 1, "doyen": 1, "greffier": 1}.

    Les rôles sont "president", "rapporteur", "doyen", "conseiller", "conseiller_referendaire", "avocat_general"
    et "greffier". Les noms ne sont pas demandés : la loi interdit de réutiliser l'identité des magistrats et
    des greffiers pour analyser leurs pratiques (art. L. 111-13 du code de l'organisation judiciaire).
    """
    return None  # à écrire


def arrets_cites(d):
    """Les arrêts de la Cour de cassation cités dans le texte, comme
    [{"chambre": "civ1", "date": "2013-04-10", "numero": "12-10.177"}]."""
    return None  # à écrire


# ---------------------------------------------------------------- défi


def articles(d):
    """Les articles visés, chacun avec le texte auquel il appartient, comme
    [{"article": "954", "texte": "code de procédure civile"}, {"article": "L. 1235-3", "texte": "code du travail"}].
    """
    return None  # à écrire
