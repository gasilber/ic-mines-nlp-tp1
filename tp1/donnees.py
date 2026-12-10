"""Le chargement des décisions, de leurs zones et des références.

    python -m tp1.donnees                 les identifiants du jeu de mise au point
    python -m tp1.donnees <id>            le texte d'une décision, avec le début de chaque zone marqué
    python -m tp1.donnees <id> --reference    ajoute les champs de référence
"""

import argparse
import json
from dataclasses import dataclass
from pathlib import Path

DONNEES = Path(__file__).resolve().parents[1] / "donnees"
JEUX = ("mise_au_point", "test")


@dataclass
class Decision:
    """Une décision : son identifiant Judilibre, son texte et ses zones.

    `zones` associe à chaque nom de zone (« introduction », « expose », « moyens », « motivations »,
    « dispositif ») la liste de ses morceaux, chacun donné par ses positions de début et de fin dans
    `texte`. Quelques décisions n'ont pas de zones.
    """

    id: str
    texte: str
    zones: dict

    def zone(self, nom):
        """Le texte d'une zone. Il vaut la chaîne vide si la décision n'a pas cette zone."""
        return "\n".join(self.texte[debut:fin] for debut, fin in self.zones.get(nom, []))


def decision(id):
    """La décision d'identifiant `id`."""
    d = json.loads((DONNEES / "decisions" / f"{id}.json").read_text(encoding="utf-8"))
    return Decision(d["id"], d["texte"], {nom: [tuple(z) for z in morceaux] for nom, morceaux in d["zones"].items()})


def identifiants(jeu="mise_au_point"):
    """Les identifiants des décisions d'un jeu : « mise_au_point » ou « test »."""
    if jeu not in JEUX:
        raise ValueError(f"jeu inconnu : {jeu!r}, il faut l'un de {JEUX}")
    return json.loads((DONNEES / "jeux.json").read_text(encoding="utf-8"))[jeu]


def jeu(nom="mise_au_point"):
    """Les décisions d'un jeu, dans l'ordre de `jeux.json`."""
    return [decision(i) for i in identifiants(nom)]


def reference(id):
    """Les champs de référence d'une décision. Une valeur None veut dire que le champ n'a pas de référence."""
    return json.loads((DONNEES / "references" / f"{id}.json").read_text(encoding="utf-8"))


def main():
    ap = argparse.ArgumentParser(description="Affiche une décision du TP 1 ou, sans identifiant, la liste du jeu de mise au point.")
    ap.add_argument("id", nargs="?", help="l'identifiant d'une décision")
    ap.add_argument("--reference", action="store_true", help="affiche aussi les champs de référence")
    a = ap.parse_args()
    if not a.id:
        print("\n".join(identifiants("mise_au_point")))
        return
    d = decision(a.id)
    debuts = sorted((debut, nom) for nom, morceaux in d.zones.items() for debut, _ in morceaux)
    position = 0
    for debut, nom in debuts:
        print(d.texte[position:debut], end="")
        print(f"\n──────── zone « {nom} » ────────")
        position = debut
    print(d.texte[position:])
    if a.reference:
        print("──────── référence ────────")
        print(json.dumps(reference(a.id), ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
