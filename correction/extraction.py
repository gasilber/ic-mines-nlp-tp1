"""La correction du TP 1 : une règle pour chacun des huit champs du niveau 1, puis le niveau 2 et le défi.

Publiée le 14 décembre 2026, après la date de rendu. Elle a été écrite en lisant les 300 arrêts : elle
obtient 100 % sur le jeu de mise au point et presque 100 % sur le jeu de test. Le niveau 2 et le défi
reprennent les règles qui ont construit les références (outils/regles_references.py).

    python -m tp1.score --extraction correction.extraction
    python -m tp1.score --extraction correction.extraction --test
"""

import re
import unicodedata

from tp1.extraction import MOIS, date, numero  # noqa: F401  (les deux exemples font partie de la correction)

R_DATE = r"(?P<j>1er|\d{1,2})\s+(?P<m>" + "|".join(MOIS) + r")\s+(?P<a>\d{4})"
JURIDICTION = r"(?:cour|tribunal|conseil|juridiction|commission|bureau)\b"
CHAMBRES = {"premiere chambre civile": "civ1", "deuxieme chambre civile": "civ2", "troisieme chambre civile": "civ3",
            "chambre commerciale, financiere et economique": "comm", "chambre sociale": "soc", "chambre criminelle": "cr"}
SOLUTIONS = [("cassation", "cassation"), ("annulation", "annulation"), ("rejet", "rejet"), ("non-lieu", "nonlieu"),
             ("non lieu", "nonlieu"), ("irrecevabilit", "irrecevabilite"), ("rabat", "rabat"),
             ("designation", "designation"), ("renvoi", "renvoi"), ("decheance", "decheance")]


def sans_accents(s):
    return "".join(c for c in unicodedata.normalize("NFD", s) if unicodedata.category(c) != "Mn")


def date_iso(m):
    return f"{int(m['a']):04d}-{MOIS.index(m['m'].lower()) + 1:02d}-{int(m['j'].lower().replace('er', '')):02d}"


def entete(d):
    i = d.texte.find("R É P U B L I Q U E")
    return d.texte[:i if i >= 0 else 2000]


def chambre(d):
    m = re.search(r"ARRÊT DE LA COUR DE CASSATION,\s+(.+?),\s+DU\s", d.texte, re.S)
    return CHAMBRES.get(re.sub(r"\s+", " ", sans_accents(m.group(1).lower()))) if m else None


def code(d):
    """Le code de la décision : « F-D » dans « Arrêt n° 624 F-D » ou dans « N° M 24-81.319 F-D »."""
    return re.search(r"(?:Arrêts? n°\s*\d+|N° [A-Z] \d{2}-\d{2}\.\d{3})\s+(?P<f>F[SPM]?)(?:-(?P<p>[A-Z+]+))?\b", d.texte)


def formation(d):
    m = code(d)
    return m["f"].lower() if m else None


def publication(d):
    m = code(d)
    if not m:
        return None
    return sorted(x.lower() for x in set(m["p"] or "") if x in "BRLC") or ["n"]


def solution(d):
    trouvees = []
    for ligne in entete(d).split("\n"):
        ligne = sans_accents(ligne.strip().lower())
        trouvees += [cle for mot, cle in SOLUTIONS if ligne.startswith(mot)][:1]
    ordre = [cle for _, cle in SOLUTIONS]
    return min(trouvees, key=ordre.index) if trouvees else None


def juridiction(s):
    """« le premier président de la cour d'appel de Paris (pôle 1) » devient « cour d'appel de Paris »."""
    s = re.sub(r"^.*?(?=" + JURIDICTION + ")", "", s.strip(), flags=re.I)
    return re.split(r"[,(]", s)[0].strip()


def attaquee(d):
    introduction = d.zone("introduction") or d.texte[d.texte.find("AU NOM DU PEUPLE"):]
    for m in re.finditer(r"(?:contre\s|en cassation d)[^\n]*", introduction):  # « en cassation d'un arrêt » : les rabats
        phrase = m.group(0)
        par = re.search(r"\bpar\s+(?:[^,\n]*?\s)?(?P<jur>" + JURIDICTION + r"[^,(\n]*)", phrase, re.I)
        if par:
            dates = [date_iso(x) for x in re.finditer(r"\b(?:le|les)\s+" + R_DATE, phrase[:par.start()], re.I)]
            if dates:
                return {"date": max(dates), "juridiction": juridiction(par["jur"])}
        e = re.search(r"(?:du|de\s+la|de\s+l')\s+(?:premier\s+président\s+de\s+la\s+)?(?P<jur>(?:chambre|" + JURIDICTION
                      + r")[^\n]+?),?\s+en date du\s+" + R_DATE, phrase, re.I)
        if e:
            return {"date": date_iso(e), "juridiction": juridiction(e["jur"])}
        e = re.search(r"près le (?P<jur>tribunal[^,]+?) a formé un pourvoi contre le jugement[^,]*? dudit tribunal, en date du "
                      + R_DATE, introduction)
        if e:
            return {"date": date_iso(e), "juridiction": e["jur"]}
    return None


def visa(d):
    fin = d.texte.find("PAR CES MOTIFS")
    lignes = re.finditer(r"(?m)^[ \t]*Vu\s+(?P<v>[^\n]+?)\s*[:;.]?[ \t]*$", d.texte[:fin if fin >= 0 else len(d.texte)])
    return [m["v"] for m in lignes]


# ---------------------------------------------------------------- niveau 2 et défi : les règles qui ont construit les références

import sys  # noqa: E402
from pathlib import Path  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "outils"))
import regles_references as R  # noqa: E402


def renvoi(d):
    return R.renvoi(d.texte, "cassation")   # le champ n'est noté que pour les cassations, les annulations et les rabats


def article_700(d):
    return R.article_700(d.texte)


def composition(d):
    return R.composition(d.texte)


def arrets_cites(d):
    return R.arrets_cites(d.texte, numero(d))


def articles(d):
    return R.articles(visa(d))
