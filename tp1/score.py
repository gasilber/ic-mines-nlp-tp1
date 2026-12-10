"""La commande de score : l'exactitude de chaque champ.

    python -m tp1.score                       le jeu de mise au point
    python -m tp1.score --erreurs solution    les désaccords d'un champ, sur le même jeu
    python -m tp1.score --markdown            le tableau en Markdown, pour RESULTATS.md
    python -m tp1.score --test                le jeu de test, une seule fois, à la fin du TP
    python -m tp1.score --test --erreurs visa les désaccords du jeu de test, pour les analyser

Pour chaque champ, l'exactitude est la part des décisions dont la valeur extraite est égale à la
référence, après normalisation. Une décision sans référence pour un champ ne compte pas pour ce champ.
Les champs qui sont des listes reçoivent en plus une précision et un rappel, élément par élément.
"""

import argparse
import importlib
import re
import unicodedata
from collections import Counter

from . import donnees

NIVEAUX = [
    ("Niveau 1", ["numero", "date", "chambre", "formation", "publication", "solution", "attaquee", "visa"]),
    ("Niveau 2", ["renvoi", "article_700", "composition", "arrets_cites"]),
    ("Défi", ["articles"]),
]
CHAMPS = [c for _, champs in NIVEAUX for c in champs]
LISTES = ["visa", "composition", "arrets_cites", "articles"]      # reçoivent une précision et un rappel


def texte_normalise(s):
    """Un texte comparé sans la casse, sans les accents, sans article initial ni ponctuation autour.
    Les traits d'union comptent comme des espaces : « Aix-en-Provence » vaut « Aix en Provence »."""
    s = unicodedata.normalize("NFD", str(s).lower().replace("’", "'"))
    s = "".join(c for c in s if unicodedata.category(c) != "Mn")
    s = re.sub(r"[-\s]+", " ", s).strip(" .,;:")
    return re.sub(r"^(?:l'|les |la |le )", "", s)


def article_normalise(s):
    """Un numéro d'article : « L. 743-23 » vaut « L743-23 », « 1er » vaut « 1 » et « 44 bis » vaut « 44bis »."""
    s = re.sub(r"^([a-z]+)\.\s*", r"\1", str(s).strip().lower())
    return re.sub(r"(\d)er\b", r"\1", s).replace(" ", "")


def liste(valeur):
    return [valeur] if isinstance(valeur, (str, dict, int)) else list(valeur)


def normalise(champ, valeur):
    """La forme sous laquelle une valeur est comparée à la référence. None reste None."""
    if valeur is None:
        return None
    if champ in ("numero", "date", "chambre", "formation", "solution"):
        return str(valeur).strip().lower()
    if champ == "publication":
        lettres = {str(x).strip().lower() for x in liste(valeur)} - {"n"}
        return frozenset(lettres or {"n"})
    if champ == "attaquee":
        return (str(valeur["date"]), texte_normalise(valeur["juridiction"] or ""))
    if champ in ("visa", "renvoi"):
        return frozenset(texte_normalise(x) for x in liste(valeur)) if champ == "visa" else texte_normalise(valeur)
    if champ == "article_700":
        return tuple(sorted(int(re.sub(r"\D", "", str(x))) for x in liste(valeur)))
    if champ == "composition":
        return frozenset((str(r).strip().lower(), int(n)) for r, n in dict(valeur).items() if int(n) > 0)
    if champ == "arrets_cites":
        return frozenset((str(c["chambre"]).strip().lower(), str(c["date"]).strip(), str(c["numero"]).strip())
                         for c in liste(valeur))
    if champ == "articles":
        return frozenset((article_normalise(a["article"]), texte_normalise(a["texte"])) for a in liste(valeur))
    raise ValueError(f"champ inconnu : {champ}")


def elements(champ, valeur):
    """Les éléments d'une valeur normalisée, pour la précision et le rappel. La composition compte ses magistrats."""
    return Counter(dict(valeur)) if champ == "composition" else Counter(valeur)


def extrait(module, d, champ):
    """La valeur extraite. Quand la règle lève une exception, son message en tient lieu."""
    regle = getattr(module, champ, None)
    if regle is None:
        return None
    try:
        return regle(d)
    except Exception as e:  # une règle qui plante compte comme une erreur, sans arrêter le score
        return f"exception {type(e).__name__} : {e}"


def mesure(module, jeu):
    """Pour chaque champ : le nombre de références, le nombre de valeurs correctes, la liste des désaccords
    et, pour les listes, le nombre d'éléments attendus, extraits et communs."""
    resultats = {c: {"references": 0, "correctes": 0, "desaccords": [], "attendus": 0, "extraits": 0, "communs": 0}
                 for c in CHAMPS}
    for d in donnees.jeu(jeu):
        ref = donnees.reference(d.id)
        for c in CHAMPS:
            if ref[c] is None:
                continue
            obtenu, r = extrait(module, d, c), resultats[c]
            attendu = normalise(c, ref[c])
            try:
                n_obtenu = normalise(c, obtenu)
            except Exception:                 # une valeur mal formée compte comme une erreur
                n_obtenu = None
            r["references"] += 1
            if n_obtenu == attendu:
                r["correctes"] += 1
            else:
                r["desaccords"].append((d.id, ref[c], obtenu))
            if c in LISTES:
                a = elements(c, attendu)
                r["attendus"] += sum(a.values())
                if isinstance(n_obtenu, frozenset):
                    b = elements(c, n_obtenu)
                    r["extraits"] += sum(b.values())
                    r["communs"] += sum((a & b).values())
    return resultats


def pourcent(x):
    return "-" if x is None else f"{100 * x:.1f} %".replace(".", ",")


def tableau(resultats, markdown=False):
    entete = ("Champ", "Références", "Correctes", "Exactitude", "Précision", "Rappel")
    lignes = []
    for niveau, champs in NIVEAUX:
        lignes.append((niveau,))
        for c in champs:
            r = resultats[c]
            p = r["communs"] / r["extraits"] if c in LISTES and r["extraits"] else None
            rp = r["communs"] / r["attendus"] if c in LISTES and r["attendus"] else None
            lignes.append((c, str(r["references"]), str(r["correctes"]),
                           pourcent(r["correctes"] / r["references"] if r["references"] else None),
                           pourcent(p) if c in LISTES else "", pourcent(rp) if c in LISTES else ""))
    if markdown:
        texte = [f"| {' | '.join(entete)} |", "|---|---:|---:|---:|---:|---:|"]
        texte += [f"| **{l[0]}** | | | | | |" if len(l) == 1 else f"| {' | '.join(l)} |" for l in lignes]
        return "\n".join(texte)
    largeur = "{:<14} {:>11} {:>10} {:>11} {:>10} {:>9}"
    return "\n".join([largeur.format(*entete)] + [f"\n{l[0]}" if len(l) == 1 else largeur.format(*l) for l in lignes])


def main():
    ap = argparse.ArgumentParser(description="L'exactitude de chaque champ du TP 1.")
    ap.add_argument("--test", action="store_true", help="mesure le jeu de test, à ne faire qu'une fois, à la fin")
    ap.add_argument("--erreurs", metavar="CHAMP", choices=CHAMPS, help="liste les désaccords de ce champ")
    ap.add_argument("--max", type=int, default=20, help="le nombre de désaccords affichés (20 par défaut)")
    ap.add_argument("--markdown", action="store_true", help="écrit le tableau en Markdown")
    ap.add_argument("--extraction", default="tp1.extraction", help="le module des règles (tp1.extraction par défaut)")
    a = ap.parse_args()

    jeu = "test" if a.test else "mise_au_point"
    nom_du_jeu = "de test" if a.test else "de mise au point"
    module = importlib.import_module(a.extraction)
    resultats = mesure(module, jeu)
    n = len(donnees.identifiants(jeu))

    if a.erreurs:
        desaccords = resultats[a.erreurs]["desaccords"]
        print(f"{len(desaccords)} désaccords pour « {a.erreurs} » sur le jeu {nom_du_jeu}.")
        if a.test:
            print("Ces erreurs sont à analyser. Corriger vos règles d'après elles fausserait la mesure du jeu de test.")
        print("Pour lire une décision : python -m tp1.donnees <id> --reference\n")
        for i, attendu, obtenu in desaccords[:a.max]:
            print(f"{i}\n  attendu : {attendu!r}\n  obtenu  : {obtenu!r}")
        return
    if a.test:
        print("Jeu de test : il ne sert qu'une fois, à la fin du TP, pour la mesure que vous rendez.\n")
    print(f"Jeu {nom_du_jeu} : {n} décisions, règles de {a.extraction}\n")
    print(tableau(resultats, a.markdown))


if __name__ == "__main__":
    main()
