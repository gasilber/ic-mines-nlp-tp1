"""Prépare les données du TP 1 à partir des réponses brutes de l'API Judilibre.

Lit `donnees/brut/` (écrit par `echantillon.py`) et `outils/corrections.json`, puis écrit :

- `donnees/decisions/<id>.json` : le texte de chaque décision et ses zones, sans les métadonnées.
- `donnees/references/<id>.json` : les champs de référence de chaque décision.
- `donnees/jeux.json` : les identifiants du jeu de mise au point et du jeu de test.

Les références du niveau 1 viennent des métadonnées de l'API, sauf deux champs pris dans le texte, comme
l'enseignant l'a décidé le 10 décembre 2026 : le visa de toutes les décisions et la décision attaquée de la
chambre criminelle, que l'API ne donne pas. Celles du niveau 2 et du défi sont toutes prises dans le texte.
Les règles qui lisent le texte sont dans `regles_references.py`. `corrections.json` remplace les références
que le texte contredit et celles que ces règles lisent mal.
Les conventions sont décrites dans `docs/conception.md`.

    python3 outils/prepare.py
"""

import argparse
import json
import random
import re
import sys
import unicodedata
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import regles_references as R  # noqa: E402

DEPOT = Path(__file__).resolve().parents[1]
BRUT = DEPOT / "donnees" / "brut"
SORTIE = DEPOT / "donnees"
CORRECTIONS = Path(__file__).resolve().parent / "corrections.json"
GRAINE = 2026
MISE_AU_POINT = 17          # décisions de chaque chambre dans le jeu de mise au point, le reste va au test
CHAMPS = ["numero", "date", "chambre", "formation", "publication", "solution", "attaquee", "visa",
          "renvoi", "article_700", "composition", "arrets_cites", "articles"]

def squelette(s):
    """Les lettres et les chiffres d'un texte, sans balise, sans accent ni article initial, pour comparer deux visas."""
    s = unicodedata.normalize("NFD", re.sub(r"<[^>]+>", "", s).lower())
    s = re.sub(r"^(?:l'|les\s+|la\s+|le\s+)", "", s)
    return re.sub(r"[^a-z0-9]", "", "".join(c for c in s if unicodedata.category(c) != "Mn"))


def zones(d):
    return {nom: [(z["start"], z["end"]) for z in morceaux] for nom, morceaux in (d.get("zones") or {}).items()}


def reference(d):
    """Les champs de référence d'une décision, avant les corrections."""
    c = d.get("contested") or {}
    if d["chamber"] == "cr":
        attaquee = R.attaquee_criminelle(d["text"], zones(d))
    elif c.get("date") and c.get("jurisdiction"):
        attaquee = {"date": c["date"], "juridiction": c["jurisdiction"]}
    else:
        attaquee = None
    return {
        "numero": d["number"],
        "date": d["decision_date"],
        "chambre": d["chamber"],
        "formation": {"frh": "f", "frr": "f"}.get(d.get("formation"), d.get("formation")),
        "publication": sorted(set(d.get("publication") or []) - {"n"}) or ["n"],
        "solution": d.get("solution"),
        "attaquee": attaquee,
        "visa": R.visa(d["text"]),
        "renvoi": R.renvoi(d["text"], d.get("solution")),
        "article_700": R.article_700(d["text"]),
        "composition": R.composition(d["text"]),
        "arrets_cites": R.arrets_cites(d["text"], d["number"]),
        "articles": R.articles(R.visa(d["text"])),
    }


def corrige(refs, corrections):
    """Applique les corrections et vérifie que chacune porte encore sur la valeur qu'elle remplace."""
    for c in corrections:
        r = refs.get(c["id"])
        if r is None:
            sys.exit(f"correction pour une décision hors de l'échantillon : {c['id']}")
        if r[c["champ"]] != c["avant"]:
            sys.exit(f"{c['id']} {c['champ']} : la correction attend {c['avant']!r}, la référence vaut {r[c['champ']]!r}")
        r[c["champ"]] = c["valeur"]


def jeux(echantillon, graine):
    """Dans chaque chambre, MISE_AU_POINT décisions tirées au hasard pour la mise au point, les autres pour le test."""
    rnd, dev, test = random.Random(graine), [], []
    par_chambre = {}
    for x in echantillon["decisions"]:
        par_chambre.setdefault(x["chambre"], []).append(x["id"])
    for ch in sorted(par_chambre):
        ids = sorted(par_chambre[ch])
        rnd.shuffle(ids)
        dev += sorted(ids[:MISE_AU_POINT])
        test += sorted(ids[MISE_AU_POINT:])
    return {"graine": graine, "mise_au_point": dev, "test": test}


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--brut", type=Path, default=BRUT)
    ap.add_argument("--sortie", type=Path, default=SORTIE)
    a = ap.parse_args()

    echantillon = json.loads((a.brut / "echantillon.json").read_text())
    brutes = {x["id"]: json.loads((a.brut / "decisions" / f"{x['id']}.json").read_text()) for x in echantillon["decisions"]}
    refs = {i: reference(d) for i, d in brutes.items()}
    corrections = json.loads(CORRECTIONS.read_text())
    corrige(refs, corrections)

    for dossier in ("decisions", "references"):
        (a.sortie / dossier).mkdir(parents=True, exist_ok=True)
        for f in (a.sortie / dossier).glob("*.json"):
            f.unlink()
    for i, d in brutes.items():
        decision = {"id": i, "texte": d["text"], "zones": zones(d)}
        (a.sortie / "decisions" / f"{i}.json").write_text(json.dumps(decision, ensure_ascii=False, indent=1) + "\n")
        (a.sortie / "references" / f"{i}.json").write_text(json.dumps(refs[i], ensure_ascii=False, indent=1) + "\n")
    j = jeux(echantillon, GRAINE)
    (a.sortie / "jeux.json").write_text(json.dumps(j, indent=1) + "\n")

    print(f"{len(brutes)} décisions : {len(j['mise_au_point'])} pour la mise au point, {len(j['test'])} pour le test")
    print(f"{len(corrections)} corrections appliquées")
    for c in CHAMPS:
        n, pleins = sum(refs[i][c] is not None for i in refs), sum(refs[i][c] not in (None, []) for i in refs)
        print(f"  {c:13} {n:3d} références, dont {pleins:3d} non vides")
    api = Counter("vide des deux côtés" if not refs[i]["visa"] and not d["visa"]
                  else "identique" if sorted(map(squelette, refs[i]["visa"])) == sorted(squelette(v["title"]) for v in d["visa"])
                  else "différent" for i, d in brutes.items())
    print("  visa du texte et visa de l'API :", dict(api))


if __name__ == "__main__":
    main()
