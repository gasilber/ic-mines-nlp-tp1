"""Le programme que `releve.py` lance dans le bac à sable, une fois par rendu.

Il applique les règles d'un élève (tp1/extraction.py) aux 300 décisions et écrit les valeurs extraites,
en JSON, sur une ligne qui commence par la marque reçue en argument. Le bac à sable ne contient ni les
références ni la commande de score : le score se calcule hors du bac à sable, avec le code de l'enseignant.

    python3 bac.py '["numero", "date", …]' MARQUE
"""

import json
import sys

CHAMPS, MARQUE = json.loads(sys.argv[1]), sys.argv[2]


def en_json(v):
    """Une valeur que json sait écrire. Ce qu'il ne sait pas écrire est remplacé par sa représentation."""
    if v is None or isinstance(v, (bool, int, float, str)):
        return v
    if isinstance(v, dict):
        return {str(k): en_json(x) for k, x in v.items()}
    if isinstance(v, (list, tuple, set, frozenset)):
        return [en_json(x) for x in v]
    return repr(v)


def main():
    try:
        from tp1 import donnees, extraction
    except BaseException as e:  # même une sortie du programme pendant l'import doit être rapportée
        print(MARQUE + json.dumps({"erreur": f"import de tp1/extraction.py : {type(e).__name__} : {e}"}))
        return
    valeurs = {}
    for jeu in donnees.JEUX:
        for d in donnees.jeu(jeu):
            valeurs[d.id] = {}
            for c in CHAMPS:
                regle = getattr(extraction, c, None)
                try:
                    valeurs[d.id][c] = None if regle is None else en_json(regle(d))
                except Exception as e:
                    valeurs[d.id][c] = f"exception {type(e).__name__} : {e}"
    print(MARQUE + json.dumps({"valeurs": valeurs}))


if __name__ == "__main__":
    main()
