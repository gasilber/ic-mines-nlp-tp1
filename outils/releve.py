"""Le relevé des rendus du TP 1 : relance le score sur le code de chaque élève.

    python3 outils/releve.py TP1.zip                     l'archive du dossier de dépôt, telle que le cloud la télécharge
    python3 outils/releve.py TP1.zip --liste eleves.txt  avec la liste des adresses attendues, une par ligne
    python3 outils/releve.py rendus/ --local             un dossier de rendus, sans conteneur

Pour chaque élève, le relevé garde le rendu le plus récent. Il vérifie RESULTATS.md, applique les règles
de l'élève aux 300 décisions dans un bac à sable, puis calcule le score hors du bac à sable, avec le code
du dépôt. Il écrit dans releve/, que git ignore parce qu'il contient les adresses des élèves :

    releve.md              le tableau des élèves, puis la classe champ par champ
    releve.csv             l'exactitude de chaque élève pour chaque champ et chaque jeu
    resultats.md           les RESULTATS.md de tous les élèves, à lire d'un trait
    rendus/tp1-<adresse>/  le rendu retenu pour chaque élève

Le code des élèves est exécuté. Par défaut, il tourne dans un conteneur Docker sans réseau, qui ne voit
que le texte des décisions et les règles de l'élève. Sur le Mac, lancez d'abord Colima (`colima start`).
Avec --local, il tourne directement sur la machine, avec vos droits.
"""

import argparse
import csv
import io
import json
import os
import re
import secrets
import shutil
import statistics
import subprocess
import sys
import tempfile
import time
import zipfile
from datetime import datetime
from pathlib import Path
from types import SimpleNamespace

RACINE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RACINE))
from tp1 import donnees, rendu, score  # noqa: E402

IMAGE = "python:3.12-slim"
TAILLE_MAX = 5_000_000                       # un fichier plus gros est ignoré
A_ECRIRE = [c for c in score.NIVEAUX[0][1] if c not in ("numero", "date")]
NIVEAU_2 = score.NIVEAUX[1][1]
DEFI = score.NIVEAUX[2][1]
JEUX = donnees.JEUX


# ---------------------------------------------------------------- lecture des rendus

def date_locale(horodatage):
    return datetime.fromtimestamp(horodatage).astimezone()


def archives(chemin, ignores):
    """Les rendus trouvés : (nom, octets, date du fichier) pour chaque .zip d'un dossier ou d'une archive."""
    p = Path(chemin)
    if p.is_dir():
        for f in sorted(p.rglob("*.zip")):
            if f.stat().st_size > TAILLE_MAX:
                ignores.append(f"{f.name} : plus de {TAILLE_MAX // 1_000_000} Mo")
            else:
                yield f.name, f.read_bytes(), date_locale(f.stat().st_mtime)
        return
    with zipfile.ZipFile(p) as z:
        membres = [i for i in z.infolist() if i.filename.lower().endswith(".zip") and not i.is_dir()]
        if not membres:                                     # l'archive est elle-même un rendu
            yield p.name, p.read_bytes(), date_locale(p.stat().st_mtime)
            return
        for i in membres:
            if i.file_size > TAILLE_MAX:
                ignores.append(f"{i.filename} : plus de {TAILLE_MAX // 1_000_000} Mo")
            else:
                yield Path(i.filename).name, z.read(i), datetime(*i.date_time).astimezone()


def adresse_du_nom(nom):
    """« tp1-prenom.nom@ecole.fr (2).zip » donne « prenom.nom@ecole.fr »."""
    return re.sub(r"^tp1-|(?:\s*\(\d+\))?\.zip$", "", nom, flags=re.I).strip().lower()


def lit_rendu(nom, octets, date_fichier):
    """Ce que contient un rendu, avec les problèmes qu'il pose."""
    r = {"fichier": nom, "date": date_fichier, "remarques": [], "extraction": None, "resultats": None,
         "scores": None, "declare": None, "adresse": adresse_du_nom(nom)}
    try:
        with zipfile.ZipFile(io.BytesIO(octets)) as z:
            for i in z.infolist():
                base = i.filename.rsplit("/", 1)[-1]
                cle = {"extraction.py": "extraction", "RESULTATS.md": "resultats", "scores.json": "scores"}.get(base)
                if cle and i.file_size <= TAILLE_MAX:
                    r[cle] = z.read(i).decode("utf-8", errors="replace")
    except zipfile.BadZipFile:
        r["remarques"].append("L'archive est illisible.")
        return r
    adresses = {"le nom du fichier": r["adresse"]}
    if r["scores"]:
        try:
            s = json.loads(r["scores"])
            r["declare"] = s.get("scores")
            r["date"] = datetime.fromisoformat(s["date"])
            adresses["scores.json"] = str(s.get("adresse", "")).lower()
        except (ValueError, KeyError, TypeError):
            r["remarques"].append("scores.json est illisible.")
    if r["resultats"]:
        adresse, _ = rendu.verifie_texte(r["resultats"])
        if adresse:
            adresses["RESULTATS.md"] = adresse
    r["candidates"] = [x for x in (adresses.get("RESULTATS.md"), adresses.get("scores.json"), r["adresse"]) if x]
    r["adresse"] = r["candidates"][0]
    if len(set(adresses.values())) > 1:
        r["remarques"].append("Les adresses diffèrent : " + ", ".join(f"{v} ({k})" for k, v in adresses.items()) + ".")
    for cle, fichier in (("extraction", "extraction.py"), ("resultats", "RESULTATS.md")):
        if r[cle] is None:
            r["remarques"].append(f"{fichier} manque.")
    return r


# ---------------------------------------------------------------- exécution des règles

def verifie_docker(image):
    if subprocess.run(["docker", "info"], capture_output=True).returncode != 0:
        sys.exit("Docker ne répond pas. Lancez Colima (colima start) ou passez --local pour exécuter le code "
                 "des élèves sans conteneur, avec vos droits.")
    if subprocess.run(["docker", "image", "inspect", image], capture_output=True).returncode != 0:
        print(f"Téléchargement de l'image {image}…")
        subprocess.run(["docker", "pull", image], check=True)


def execute(source, local, delai, travail, image):
    """Les valeurs extraites par les règles d'un élève, avec un message quand elles n'ont pas pu tourner."""
    with tempfile.TemporaryDirectory(prefix="bac-", dir=travail) as tmp:
        t = Path(tmp)
        (t / "tp1").mkdir()
        for f in ("__init__.py", "donnees.py"):
            shutil.copy(RACINE / "tp1" / f, t / "tp1" / f)
        (t / "tp1" / "extraction.py").write_text(source, encoding="utf-8")
        shutil.copytree(RACINE / "donnees" / "decisions", t / "donnees" / "decisions")
        shutil.copy(RACINE / "donnees" / "jeux.json", t / "donnees" / "jeux.json")
        shutil.copy(Path(__file__).with_name("releve_bac.py"), t / "bac.py")
        marque = "RELEVE-" + secrets.token_hex(8) + " "
        programme = ["-B", "-E", "-s", "bac.py", json.dumps(score.CHAMPS), marque]
        nom = "releve-tp1-" + secrets.token_hex(4)
        if local:
            commande = [sys.executable] + programme
            env = {"PATH": os.environ.get("PATH", ""), "HOME": str(t), "LANG": "C.UTF-8", "PYTHONIOENCODING": "utf-8"}
        else:
            commande = ["docker", "run", "--rm", "--name", nom, "--network", "none", "--memory", "2g", "--cpus", "2",
                        "--pids-limit", "256", "--read-only", "--tmpfs", "/tmp", "-v", f"{t}:/tp:ro", "-w", "/tp",
                        image, "python"] + programme
            env = None
        try:
            p = subprocess.run(commande, cwd=t, env=env, capture_output=True, encoding="utf-8", errors="replace",
                               timeout=delai)
        except subprocess.TimeoutExpired:
            if not local:
                subprocess.run(["docker", "kill", nom], capture_output=True)
            return None, f"Les règles dépassent le délai de {delai} s."
    for ligne in reversed(p.stdout.splitlines()):
        if ligne.startswith(marque):
            sortie = json.loads(ligne[len(marque):])
            return sortie.get("valeurs"), sortie.get("erreur")
    erreur = (p.stderr.strip().splitlines() or ["sans message"])[-1]
    return None, f"Les règles se sont arrêtées sans résultat (code {p.returncode}) : {erreur}"


def mesure(valeurs):
    """Le score des valeurs extraites, calculé par tp1/score.py."""
    regles = SimpleNamespace(**{c: (lambda d, c=c: valeurs.get(d.id, {}).get(c)) for c in score.CHAMPS})
    return {jeu: score.mesure(regles, jeu) for jeu in JEUX}


def exactitude(r):
    return r["correctes"] / r["references"] if r["references"] else None


# ---------------------------------------------------------------- relevé

def releve_eleve(r, local, delai, travail, image):
    """Complète le rendu retenu d'un élève par son score et son statut."""
    r["mesure"] = None
    if r["extraction"] is not None:
        valeurs, erreur = execute(r["extraction"], local, delai, travail, image)
        if erreur:
            r["remarques"].append(erreur)
        if valeurs is not None:
            r["mesure"] = mesure(valeurs)
    vides = []
    if r["resultats"] is not None:
        parties = rendu.parties(r["resultats"])
        vides = [t for t in rendu.PARTIES if not parties.get(t)]
        if vides:
            r["remarques"].append("RESULTATS.md : " + rendu.enumere([f"« {t} »" for t in vides])
                                  + (" est vide." if len(vides) == 1 else " sont vides."))
    a_zero = []
    if r["mesure"]:
        a_zero = [c for c in A_ECRIRE if r["mesure"]["mise_au_point"][c]["correctes"] == 0]
        if a_zero:
            r["remarques"].append(rendu.enumere(a_zero) + (" reste" if len(a_zero) == 1 else " restent")
                                  + " à 0 % sur le jeu de mise au point.")
        if r["declare"]:
            ecarts = [c for jeu in JEUX for c in score.CHAMPS
                      if (r["declare"].get(jeu) or {}).get(c, {}).get("correctes") != r["mesure"][jeu][c]["correctes"]]
            if ecarts:
                r["remarques"].append(f"Le score recalculé diffère du score rendu pour {len(ecarts)} champs et jeux.")
    r["fait"] = bool(r["mesure"]) and r["resultats"] is not None and not vides and not a_zero


def eleves_ont(n):
    return f"{n} élève a" if n == 1 else f"{n} élèves ont"


def moyenne(valeurs):
    valeurs = [v for v in valeurs if v is not None]
    return statistics.mean(valeurs) if valeurs else None


def niveau(r, champs, jeu, essayes_seulement):
    """L'exactitude moyenne d'un élève sur des champs. Pour le niveau 2 et le défi, les champs non essayés,
    sans aucune valeur correcte sur le jeu de mise au point, ne comptent pas."""
    if not r.get("mesure"):
        return None
    m = r["mesure"]
    if essayes_seulement:
        champs = [c for c in champs if m["mise_au_point"][c]["correctes"] > 0]
    return moyenne([exactitude(m[jeu][c]) for c in champs])


def ecrit_releve(eleves, sortie, n_rendus, local, ignores):
    """releve.md, releve.csv, resultats.md et rendus/."""
    lignes = ["# Relevé du TP 1", "",
              f"Relevé fait le {datetime.now().astimezone():%d/%m/%Y à %H:%M} sur {n_rendus} rendus de "
              f"{sum(1 for e in eleves if e.get('fichier'))} élèves, "
              + ("sans conteneur." if local else "dans un conteneur Docker sans réseau."),
              f"{eleves_ont(sum(1 for e in eleves if e.get('fait')))} fait le TP. Le TP est fait quand les règles "
              "de l'élève ont tourné, que les six champs à écrire du niveau 1 dépassent 0 % sur le jeu de mise au "
              "point et que les trois parties de RESULTATS.md sont remplies.", ""]
    if ignores:
        lignes += ["Fichiers ignorés : " + ", ".join(ignores) + ".", ""]
    lignes += ["## Les élèves", "",
               "Le niveau 1 est l'exactitude moyenne des six champs à écrire. Le niveau 2 et le défi ne comptent "
               "que les champs essayés.", "",
               "| Élève | Rendu le | Fait | Niveau 1, mise au point | Niveau 1, test | Niveau 2, test | Défi, test | Remarques |",
               "|---|---|---|---:|---:|---:|---:|---|"]
    for e in eleves:
        date = f"{e['date']:%d/%m %H:%M}" if e.get("date") else ""
        cellules = [e["adresse"], date, "oui" if e.get("fait") else "non",
                    score.pourcent(niveau(e, A_ECRIRE, "mise_au_point", False)) if e.get("mesure") else "",
                    score.pourcent(niveau(e, A_ECRIRE, "test", False)) if e.get("mesure") else "",
                    score.pourcent(niveau(e, NIVEAU_2, "test", True)) if niveau(e, NIVEAU_2, "test", True) is not None else "",
                    score.pourcent(niveau(e, DEFI, "test", True)) if niveau(e, DEFI, "test", True) is not None else "",
                    " ".join(e["remarques"]).replace("|", "/")]
        lignes.append("| " + " | ".join(cellules) + " |")

    mesures = [e for e in eleves if e.get("mesure")]
    lignes += ["", "## La classe, champ par champ", "",
               f"Les règles de {len(mesures)} élèves ont tourné. Pour chaque champ, le tableau donne l'exactitude "
               "médiane des élèves qui l'ont essayé, soit ceux qui ont au moins une valeur correcte sur le jeu de "
               "mise au point. L'écart est la moyenne, en points, de l'exactitude sur le jeu de mise au point moins "
               "celle sur le jeu de test.", "",
               "| Champ | Élèves | Mise au point | Test | Écart moyen |", "|---|---:|---:|---:|---:|"]
    for nom_niveau, champs in score.NIVEAUX:
        lignes.append(f"| **{nom_niveau}** | | | | |")
        for c in champs:
            qui = [e for e in mesures if e["mesure"]["mise_au_point"][c]["correctes"] > 0]
            mp = [exactitude(e["mesure"]["mise_au_point"][c]) for e in qui]
            te = [exactitude(e["mesure"]["test"][c]) for e in qui]
            mediane = lambda xs: statistics.median(xs) if xs else None  # noqa: E731
            ecart = moyenne([100 * (a - b) for a, b in zip(mp, te) if a is not None and b is not None])
            lignes.append(f"| {c} | {len(qui)} | {score.pourcent(mediane(mp))} | {score.pourcent(mediane(te))} | "
                          + ("" if ecart is None else f"{ecart:.1f}".replace(".", ",")) + " |")
    (sortie / "releve.md").write_text("\n".join(lignes) + "\n", encoding="utf-8")

    with open(sortie / "releve.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["adresse", "date", "depots", "fait"] + [f"{jeu}:{c}" for jeu in JEUX for c in score.CHAMPS]
                   + ["remarques"])
        for e in eleves:
            exactitudes = [("" if not e.get("mesure") or exactitude(e["mesure"][jeu][c]) is None
                            else round(exactitude(e["mesure"][jeu][c]), 4)) for jeu in JEUX for c in score.CHAMPS]
            w.writerow([e["adresse"], e["date"].isoformat() if e.get("date") else "", e.get("depots", 0),
                        "oui" if e.get("fait") else "non"] + exactitudes + [" ".join(e["remarques"])])

    textes = ["# Les RESULTATS.md du TP 1", ""]
    for e in eleves:
        if e.get("resultats"):
            corps = rendu.sans_commentaires(e["resultats"])
            corps = re.sub(r"(?m)^# .*\n?", "", corps)
            corps = re.sub(r"(?m)^Adresse électronique\s*:.*\n?", "", corps)
            corps = re.sub(r"(?m)^(##+)", r"#\1", corps)
            corps = re.sub(r"\n[ \t]*(?:\n[ \t]*)+\n", "\n\n", corps)
            textes += [f"## {e['adresse']}", "", corps.strip(), ""]
    (sortie / "resultats.md").write_text("\n".join(textes) + "\n", encoding="utf-8")

    for e in eleves:
        if e.get("fichier"):
            dossier = sortie / "rendus" / Path(rendu.nom_de_fichier(e["adresse"])).stem
            dossier.mkdir(parents=True, exist_ok=True)
            for cle, fichier in (("extraction", "extraction.py"), ("resultats", "RESULTATS.md"), ("scores", "scores.json")):
                if e.get(cle) is not None:
                    (dossier / fichier).write_text(e[cle], encoding="utf-8")


def main():
    ap = argparse.ArgumentParser(description="Relance le score sur les rendus du TP 1.")
    ap.add_argument("rendus", help="l'archive du dossier de dépôt, une archive de rendu ou un dossier de rendus")
    ap.add_argument("--liste", help="un fichier des adresses attendues, une par ligne")
    ap.add_argument("--sortie", default=str(RACINE / "releve"), help="le dossier du relevé (releve/ par défaut)")
    ap.add_argument("--local", action="store_true", help="exécute le code des élèves sans conteneur, avec vos droits")
    ap.add_argument("--delai", type=int, default=300, help="le temps laissé aux règles de chaque élève, en secondes")
    ap.add_argument("--image", default=IMAGE, help=f"l'image Docker ({IMAGE} par défaut)")
    a = ap.parse_args()

    if not a.local:
        verifie_docker(a.image)
    sortie = Path(a.sortie)
    if (sortie / "rendus").exists():
        shutil.rmtree(sortie / "rendus")
    sortie.mkdir(parents=True, exist_ok=True)
    travail = sortie / ".bac"                  # sous le dossier personnel, que Colima partage avec ses conteneurs
    travail.mkdir(exist_ok=True)

    ignores = []
    rendus = [lit_rendu(*x) for x in archives(a.rendus, ignores)]
    attendues = None
    if a.liste:
        attendues = {l.strip().lower() for l in Path(a.liste).read_text(encoding="utf-8").splitlines()
                     if l.strip() and not l.lstrip().startswith("#")}
        for r in rendus:                       # une faute de frappe dans une adresse ne perd pas le rendu
            r["adresse"] = next((x for x in r.get("candidates", []) if x in attendues), r["adresse"])
    par_eleve = {}
    for r in rendus:
        par_eleve.setdefault(r["adresse"], []).append(r)
    eleves = []
    for adresse, liste in par_eleve.items():
        liste.sort(key=lambda r: r["date"])
        retenu = liste[-1]
        retenu["depots"] = len(liste)
        if len(liste) > 1:
            retenu["remarques"].insert(0, f"{len(liste)} dépôts, le plus récent est retenu.")
        eleves.append(retenu)

    if attendues is not None:
        for e in eleves:
            if e["adresse"] not in attendues:
                e["remarques"].append("L'adresse n'est pas dans la liste.")
        eleves += [{"adresse": x, "remarques": ["Pas de rendu."], "date": None}
                   for x in sorted(attendues - set(par_eleve))]
    eleves.sort(key=lambda e: e["adresse"])

    a_relever = [e for e in eleves if e.get("fichier")]
    for k, e in enumerate(a_relever, 1):
        debut = time.monotonic()
        releve_eleve(e, a.local, a.delai, travail, a.image)
        print(f"[{k}/{len(a_relever)}] {e['adresse']} : {'fait' if e['fait'] else 'pas fait'} "
              f"({time.monotonic() - debut:.1f} s)")
    shutil.rmtree(travail, ignore_errors=True)

    ecrit_releve(eleves, sortie, len(rendus), a.local, ignores)
    n = sum(1 for e in eleves if e.get("fait"))
    print(f"\n{n} élève{'s' if n > 1 else ''} sur {len(eleves)} {'ont' if n > 1 else 'a'} fait le TP. "
          f"Le relevé est dans {sortie}/releve.md.")


if __name__ == "__main__":
    main()
