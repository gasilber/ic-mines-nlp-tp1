"""Le rendu du TP 1 : un seul fichier à déposer.

    python -m tp1.rendu

La commande lit votre adresse électronique en tête de RESULTATS.md et vérifie que ses trois parties
sont remplies. Elle mesure ensuite vos règles sur les deux jeux et écrit, à la racine du dépôt, le
fichier tp1-<adresse>.zip. Il contient tp1/extraction.py, RESULTATS.md et les scores (scores.md et
scores.json). Relancer la commande remplace le fichier.
"""

import argparse
import ast
import importlib
import json
import platform
import re
import sys
import zipfile
from datetime import datetime
from pathlib import Path

from . import donnees, score

RACINE = Path(__file__).resolve().parents[1]
DEPOT = "https://cloud.minesparis.psl.eu/index.php/s/56MpNTZyVPaAPX1"   # le dossier de dépôt du cloud de l'école
PARTIES = ["Trois erreurs du jeu de test", "L'écart entre les deux jeux", "L'assistant de programmation"]
NOMS_DES_JEUX = {"mise_au_point": "Jeu de mise au point", "test": "Jeu de test"}
R_ADRESSE = re.compile(r"(?m)^Adresse électronique\s*:[ \t]*(?P<adresse>[^\n]*?)[ \t]*$")
R_COURRIEL = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)*\.[A-Za-z]{2,}")


def sans_commentaires(texte):
    return re.sub(r"<!--.*?-->", "", texte, flags=re.S)


def parties(texte):
    """Les parties « ## titre » d'un texte Markdown, avec leur contenu sans les commentaires."""
    morceaux = re.split(r"(?m)^##[ \t]+(.+?)[ \t]*$", sans_commentaires(texte))
    return {titre.strip().replace("’", "'"): corps.strip() for titre, corps in zip(morceaux[1::2], morceaux[2::2])}


def verifie_resultats(chemin):
    """L'adresse donnée par RESULTATS.md et la liste de ce qui manque."""
    if not chemin.exists():
        return None, [f"{chemin.name} manque à la racine du dépôt."]
    return verifie_texte(chemin.read_text(encoding="utf-8"))


def verifie_texte(texte):
    """L'adresse donnée par le texte d'un RESULTATS.md et la liste de ce qui manque."""
    manques = []
    m = R_ADRESSE.search(sans_commentaires(texte))
    adresse = m["adresse"].strip("<> ").lower() if m else ""
    if not R_COURRIEL.fullmatch(adresse):
        manques.append("La ligne « Adresse électronique : » doit donner votre adresse, comme prenom.nom@exemple.fr.")
        adresse = None
    trouvees = parties(texte)
    for titre in PARTIES:
        if titre not in trouvees:
            manques.append(f"La partie « ## {titre} » a disparu. Reprenez-la du modèle de RESULTATS.md.")
        elif not trouvees[titre]:
            manques.append(f"La partie « {titre} » est vide.")
    return adresse, manques


def imports_hors_bibliotheque(chemin):
    """Les modules importés par le fichier qui ne sont ni dans la bibliothèque standard ni tp1.donnees.

    Python 3.9 ne donne pas la liste des modules de la bibliothèque standard : seuls les modules du
    paquet tp1 y sont alors vérifiés.
    """
    standard = getattr(sys, "stdlib_module_names", None)
    suspects = set()
    for noeud in ast.walk(ast.parse(chemin.read_text(encoding="utf-8"))):
        if isinstance(noeud, ast.Import):
            noms = [a.name for a in noeud.names]
        elif isinstance(noeud, ast.ImportFrom):
            base = "tp1" + ("." + noeud.module if noeud.module else "") if noeud.level else noeud.module
            noms = [f"{base}.{a.name}" if base == "tp1" else base for a in noeud.names]
        else:
            continue
        for nom in noms:
            if nom.split(".")[0] == "tp1":
                if nom != "tp1.donnees":
                    suspects.add(nom)
            elif standard is not None and nom.split(".")[0] not in standard:
                suspects.add(nom)
    return sorted(suspects)


def nom_de_fichier(adresse):
    return "tp1-" + re.sub(r"[^a-z0-9._@+-]", "_", adresse) + ".zip"


def enumere(mots):
    return mots[0] if len(mots) == 1 else ", ".join(mots[:-1]) + " et " + mots[-1]


def resume(resultats):
    """Les comptes de chaque champ, sans la liste des désaccords."""
    return {c: {k: v for k, v in r.items() if k != "desaccords"} for c, r in resultats.items()}


def main():
    ap = argparse.ArgumentParser(description="Écrit le fichier de rendu du TP 1, à déposer.")
    ap.add_argument("--extraction", default="tp1.extraction", help=argparse.SUPPRESS)  # pour essayer la commande
    ap.add_argument("--resultats", default=str(RACINE / "RESULTATS.md"), help=argparse.SUPPRESS)
    ap.add_argument("--dossier", default=str(RACINE), help=argparse.SUPPRESS)
    a = ap.parse_args()

    adresse, manques = verifie_resultats(Path(a.resultats))
    if manques:
        print("Le rendu n'est pas écrit, car RESULTATS.md n'est pas prêt.")
        for m in manques:
            print(f"  - {m}")
        sys.exit(1)

    module = importlib.import_module(a.extraction)
    source = Path(module.__file__)
    for nom in imports_hors_bibliotheque(source):
        print(f"Attention : {source.name} importe « {nom} ». Vos règles doivent tenir dans ce fichier "
              "et n'employer que la bibliothèque standard, sans quoi elles ne tourneront pas chez l'enseignant.")

    print("Mesure des deux jeux…")
    resultats = {jeu: score.mesure(module, jeu) for jeu in donnees.JEUX}
    date = datetime.now().astimezone().isoformat(timespec="seconds")

    vides = [c for c in score.NIVEAUX[0][1] if resultats["mise_au_point"][c]["correctes"] == 0]
    if vides:
        verbe = "reste" if len(vides) == 1 else "restent"
        print(f"Attention : {enumere(vides)} {verbe} à 0 % sur le jeu de mise au point. Le niveau 1 n'est pas fini.")

    scores_md = [f"# Scores de {adresse}", "", f"Mesurés le {date} par `python3 -m tp1.rendu`."]
    for jeu in donnees.JEUX:
        scores_md += ["", f"## {NOMS_DES_JEUX[jeu]} ({len(donnees.identifiants(jeu))} arrêts)", "",
                      score.tableau(resultats[jeu], markdown=True)]
    scores_json = {"adresse": adresse, "date": date, "python": platform.python_version(),
                   "extraction": a.extraction, "scores": {jeu: resume(r) for jeu, r in resultats.items()}}

    fichier = Path(a.dossier) / nom_de_fichier(adresse)
    dossier = fichier.stem
    with zipfile.ZipFile(fichier, "w", zipfile.ZIP_DEFLATED) as z:
        z.write(source, f"{dossier}/extraction.py")
        z.write(a.resultats, f"{dossier}/RESULTATS.md")
        z.writestr(f"{dossier}/scores.md", "\n".join(scores_md) + "\n")
        z.writestr(f"{dossier}/scores.json", json.dumps(scores_json, ensure_ascii=False, indent=1) + "\n")

    print(f"\n{NOMS_DES_JEUX['test']} :\n")
    print(score.tableau(resultats["test"]))
    print(f"\nRendu écrit : {fichier.name}")
    print("Il contient extraction.py, RESULTATS.md et les scores des deux jeux.")
    print(f"Déposez ce fichier ici, avec le mot de passe donné en cours : {DEPOT}")


if __name__ == "__main__":
    main()
