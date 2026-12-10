#!/usr/bin/env python3
"""Tire l'échantillon de décisions du TP 1 dans l'API Judilibre de la Cour de cassation.

    python3 outils/echantillon.py essai     vérifie l'accès, montre deux arrêts : leurs champs, leurs zones
    python3 outils/echantillon.py compte    compte les décisions par année, par chambre et par type
    python3 outils/echantillon.py liste     liste les décisions de chaque chambre sur la période
    python3 outils/echantillon.py tire      tire l'échantillon (graine 2026) et télécharge chaque décision

La clé de l'application PISTE se lit dans la variable d'environnement JUDILIBRE_KEYID. Le script
ne l'affiche jamais et ne l'écrit dans aucun fichier. Les listes vont dans donnees/brut/listes/,
les décisions dans donnees/brut/decisions/ et le tirage dans donnees/brut/echantillon.json. Une
décision déjà téléchargée n'est pas redemandée : « tire » peut être relancé après une coupure.

Le mode d'emploi complet est dans docs/echantillon.md : où trouver la clé, comment la ranger dans
le trousseau du Mac et les erreurs déjà rencontrées.

Options : --bac-a-sable (l'API d'essai de PISTE), --entete (le nom de l'en-tête qui porte la clé),
--debut et --fin (la période), --chambres (les clés de chambre), --nomenclatures (essai affiche aussi
les nomenclatures), -n (le
nombre d'arrêts par chambre). Sans dépendance : Python 3 seul. Écrit le 10 décembre 2026 d'après
la documentation de l'API (dépôt Cour-de-cassation/judilibre-search), puis corrigé après ses premières
réponses.
"""
import argparse
import collections
import itertools
import json
import os
import random
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

PRODUCTION = "https://api.piste.gouv.fr/cassation/judilibre/v1.0"
BAC_A_SABLE = "https://sandbox-api.piste.gouv.fr/cassation/judilibre/v1.0"
BRUT = Path(__file__).resolve().parents[1] / "donnees" / "brut"
GRAINE = 2026


class Api:
    """Les appels à l'API : la clé dans un en-tête, une pause entre deux appels, une reprise sur l'erreur 429."""

    def __init__(self, base, entete, pause=0.3):
        cle = os.environ.get("JUDILIBRE_KEYID", "").strip()   # une espace collée avec la clé la rendrait fausse
        if not cle:
            sys.exit("La variable d'environnement JUDILIBRE_KEYID est vide : il faut la clé de l'application PISTE.")
        self.base, self.pause = base.rstrip("/"), pause
        self.entetes = {"accept": "application/json", entete: cle}

    def get(self, chemin, **params):
        """GET base/chemin?params, rendu en JSON. Une liste devient un paramètre répété."""
        url = f"{self.base}/{chemin}?" + urllib.parse.urlencode(params, doseq=True)
        for essai in range(5):
            try:
                with urllib.request.urlopen(urllib.request.Request(url, headers=self.entetes), timeout=60) as r:
                    time.sleep(self.pause)
                    return json.load(r)
            except urllib.error.HTTPError as e:
                if e.code == 429 and essai < 4:
                    time.sleep(5 * (essai + 1))
                    continue
                corps = e.read().decode("utf-8", "replace").strip()[:600]   # le message du serveur, sans la clé
                sys.exit(f"/{chemin} : erreur HTTP {e.code} ({e.reason})\nparamètres envoyés : {params}\n"
                         f"réponse du serveur : {corps or '(vide)'}")
        sys.exit(f"/{chemin} : trop de refus")

    def pages(self, chemin, **params):
        """Les résultats de toutes les pages d'un export.

        Pour /export, le script compte lui-même les pages (batch = 0, 1, 2…) jusqu'au total annoncé : l'adresse
        next_batch que renvoie l'API ne porte pas toujours le numéro de page. Pour /scan, il suit next_batch,
        qui porte search_after.
        """
        if chemin == "export":
            taille = int(params.get("batch_size", 10))
            for page in itertools.count():
                r = self.get(chemin, **{**params, "batch": page})
                resultats = r.get("results") or []
                yield from resultats
                if not resultats or (page + 1) * taille >= (r.get("total") or 0):
                    return
        while True:
            r = self.get(chemin, **params)
            resultats = r.get("results") or []
            yield from resultats
            suivant = r.get("next_batch")
            if not suivant or not resultats:
                return
            params = urllib.parse.parse_qs(urllib.parse.urlsplit(suivant).query)


def premiere_page(a):
    """/export demande le numéro de page dès la première (batch=0). /scan avance par search_after."""
    return {"batch": 0} if a.point == "export" else {}


def resserre(texte):
    """Le texte sur une ligne : chaque passage à la ligne, avec les blancs qui l'entourent, devient « | »."""
    return re.sub(r"\s*\n\s*", " | ", texte).strip()


def montre(d, titre):
    print(f"{titre} : {d.get('id')}")
    for k in ["chamber", "number", "decision_date", "formation", "publication", "solution", "solution_alt",
              "contested", "visa"]:
        print(f"  {k} : {json.dumps(d.get(k), ensure_ascii=False)[:700]}")
    texte, zones = d.get("text", ""), d.get("zones") or {}
    print(f"  début du texte : {resserre(texte[:700])}")
    for z in ["introduction", "expose", "moyens", "motivations", "dispositif"]:
        morceaux = zones.get(z) or []
        if morceaux:
            m = morceaux[0]
            print(f"  zone {z} ({len(morceaux)} morceau(x)) : {resserre(texte[m['start']:m['end']])[:500]}")


def essai(api, a):
    if a.nomenclatures:
        for t in ["type", "chamber", "formation", "publication", "solution"]:
            r = api.get("taxonomy", id=t)
            print(f"{t} : {json.dumps(r.get('result', r), ensure_ascii=False)[:800]}")
    filtres = dict(jurisdiction="cc", chamber=a.chambres, date_start=a.debut, date_end=a.fin, batch_size=1,
                   **premiere_page(a))
    r = api.get(a.point, **filtres)
    print(f"décisions des chambres {', '.join(a.chambres)} du {a.debut} au {a.fin} : {r.get('total')}")
    if r.get("results"):
        d = api.get("decision", id=r["results"][0]["id"])
        print(f"champs d'une décision : {', '.join(sorted(d))}")
        montre(d, "la première décision de l'export")
    r = api.get(a.point, solution="cassation", **filtres)
    if r.get("results"):
        montre(api.get("decision", id=r["results"][0]["id"]), "la première décision de cassation")


def total(api, a, **filtres):
    return api.get(a.point, jurisdiction="cc", batch_size=1, **premiere_page(a), **filtres).get("total")


def compte(api, a):
    """Le nombre de décisions selon les filtres : sert à choisir la période et à vérifier ce que filtre l'export."""
    for an in ["2023", "2024", "2025"]:
        p = dict(date_start=f"{an}-01-01", date_end=f"{an}-12-31")
        print(f"{an} : toutes les décisions {total(api, a, **p)}, par chambre : "
              + ", ".join(f"{ch} {total(api, a, chamber=ch, **p)}" for ch in a.chambres))
    p = dict(chamber=a.chambres, date_start=a.debut, date_end=a.fin)
    print(f"du {a.debut} au {a.fin}, dans ces chambres, par type : "
          + ", ".join(f"{t} {total(api, a, type=t, **p)}" for t in ["arret", "qpc", "avis", "ordonnance", "saisie", "other"]))


def liste(api, a):
    dossier = a.sortie / "listes"
    dossier.mkdir(parents=True, exist_ok=True)
    for ch in a.chambres:
        decisions = [{k: d.get(k) for k in ("id", "type", "number", "decision_date", "solution", "formation",
                                            "publication")}
                     for d in api.pages(a.point, jurisdiction="cc", chamber=ch, date_start=a.debut, date_end=a.fin,
                                        abridged="true", batch_size=a.lot, order="asc")]
        (dossier / f"{ch}.json").write_text(json.dumps(decisions, ensure_ascii=False, indent=1), encoding="utf-8")
        print(f"{ch} : {len(decisions)} décisions du {a.debut} au {a.fin}")
        for champ in ("type", "formation", "solution"):
            n = collections.Counter(str(d[champ]) for d in decisions)
            print(f"  {champ} : " + ", ".join(f"{v} {c}" for v, c in n.most_common(8)))


def garde(d, a):
    """Une décision entre dans le tirage si ni son type, ni sa formation, ni sa solution ne sont écartés."""
    return (d.get("type") not in a.exclus and d.get("formation") not in a.formations_exclues
            and d.get("solution") not in a.solutions_exclues)


def tire(api, a):
    rnd = random.Random(a.graine)
    choisis = []
    for ch in a.chambres:
        decisions = json.loads((a.sortie / "listes" / f"{ch}.json").read_text(encoding="utf-8"))
        ids = sorted({d["id"] for d in decisions if garde(d, a)})   # trié : le tirage ne dépend pas de l'ordre de l'API
        print(f"{ch} : {len(ids)} décisions gardées sur {len(decisions)}")
        if len(ids) < a.n:
            sys.exit(f"{ch} : {len(ids)} décisions seulement, il en faut {a.n}")
        choisis += [(ch, i) for i in rnd.sample(ids, a.n)]
    dossier = a.sortie / "decisions"
    dossier.mkdir(parents=True, exist_ok=True)
    for k, (ch, i) in enumerate(choisis, 1):
        chemin = dossier / f"{i}.json"
        if not chemin.exists():
            chemin.write_text(json.dumps(api.get("decision", id=i), ensure_ascii=False, indent=1), encoding="utf-8")
        print(f"\r{k}/{len(choisis)}", end="", flush=True)
    resume = {"graine": a.graine, "periode": [a.debut, a.fin], "par_chambre": a.n, "types_exclus": a.exclus,
              "formations_exclues": a.formations_exclues, "solutions_exclues": a.solutions_exclues,
              "decisions": [{"chambre": ch, "id": i} for ch, i in choisis]}
    (a.sortie / "echantillon.json").write_text(json.dumps(resume, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"\n{len(choisis)} décisions dans {dossier}")


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("action", choices=("essai", "compte", "liste", "tire"))
    ap.add_argument("--nomenclatures", action="store_true", help="essai affiche aussi les nomenclatures")
    ap.add_argument("--bac-a-sable", action="store_true", help="interroge l'API d'essai de PISTE")
    ap.add_argument("--base", help="une autre adresse de l'API")
    ap.add_argument("--entete", default="KeyId", help="l'en-tête qui porte la clé (KeyId d'après le README de l'API)")
    ap.add_argument("--point", default="export", help="le point d'export : export ou scan, qui le remplace")
    ap.add_argument("--debut", default="2025-01-01")
    ap.add_argument("--fin", default="2025-12-31")
    ap.add_argument("--chambres", default="civ1,civ2,civ3,comm,soc,cr", type=lambda s: s.split(","))
    ap.add_argument("-n", type=int, default=50, help="décisions tirées par chambre")
    ap.add_argument("--exclus", default="qpc,avis,ordonnance,saisie", type=lambda s: s.split(","),
                    help="les types de décision écartés du tirage")
    ap.add_argument("--formations-exclues", default="frr", type=lambda s: s.split(","),
                    help="les formations écartées du tirage : frr, les non-admissions")
    ap.add_argument("--solutions-exclues", default="qpc,qpcother,avis,other", type=lambda s: s.split(","),
                    help="les solutions écartées du tirage")
    ap.add_argument("--lot", type=int, default=1000, help="résultats par page d'export")
    ap.add_argument("--graine", type=int, default=GRAINE)
    ap.add_argument("--sortie", type=Path, default=BRUT)
    a = ap.parse_args()
    api = Api(a.base or (BAC_A_SABLE if a.bac_a_sable else PRODUCTION), a.entete)
    {"essai": essai, "compte": compte, "liste": liste, "tire": tire}[a.action](api, a)


if __name__ == "__main__":
    main()
