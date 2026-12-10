# Tirer l'échantillon dans Judilibre

Ce mode d'emploi est pour l'enseignant. Il dit comment `outils/echantillon.py` obtient les décisions du TP 1 dans l'API Judilibre de la Cour de cassation. Il a été écrit le 10 décembre 2026, d'après les premiers lancements sur le Mac. La conception du TP est dans `conception.md`.

## Ce qu'il faut sur PISTE

L'API Judilibre est servie par PISTE, le portail des API de l'État. Il faut une application PISTE abonnée à l'API JUDILIBRE. L'application du cours s'appelle `nlp_mines`. Elle a été créée en production le 12 décembre 2024.

- **L'abonnement** se fait dans la page de l'application, par son action de modification. Une application sans abonnement reçoit l'erreur 403, comme `nlp_mines` le 10 décembre 2026 avant d'être abonnée.
- **La clé** est la valeur de la colonne « API Key » de la page de l'application. Le script l'envoie dans l'en-tête `KeyId`. La clé secrète et les identifiants OAuth servent à un autre mode d'accès, que le script n'emploie pas.
- **Le bac à sable** de PISTE demande une application à part. Le cours n'en a pas : les commandes ci-dessous interrogent la production.

## Ranger la clé

La clé se range une fois pour toutes dans le trousseau du Mac. La commande la demande sans l'afficher et elle ne reste pas dans l'historique du shell.

```
security add-generic-password -a "$USER" -s judilibre-keyid -w
```

Pour la remplacer après l'avoir régénérée sur PISTE, il faut ajouter l'option `-U`, qui met à jour l'entrée existante.

La clé ne s'écrit nulle part ailleurs. Elle n'a sa place ni dans un fichier du dépôt (les élèves le clonent), ni dans `~/.zshrc`, ni dans une conversation avec un assistant, car les transcriptions des sessions sont commitées dans le dépôt `nlp-project`. Une clé qui a été montrée se régénère sur PISTE.

## Lancer le script

Dans un terminal ouvert dans le dossier du dépôt, la clé passe dans une variable d'environnement qui vit jusqu'à la fermeture du terminal. Le script ne l'affiche jamais.

```
export JUDILIBRE_KEYID="$(security find-generic-password -a "$USER" -s judilibre-keyid -w)"
python3 outils/echantillon.py essai      # l'accès, puis deux décisions : leurs champs et leurs zones
python3 outils/echantillon.py compte     # le nombre de décisions par année, par chambre et par type
python3 outils/echantillon.py liste      # les décisions de 2025, chambre par chambre, dans donnees/brut/listes/
python3 outils/echantillon.py tire       # 50 décisions par chambre (graine 2026), dans donnees/brut/decisions/
```

`tire` écrit aussi `donnees/brut/echantillon.json`, qui garde la graine, la période et la liste des décisions tirées. Une décision déjà téléchargée n'est pas redemandée : après une coupure, il suffit de relancer `tire`. `liste` affiche, pour chaque chambre, la répartition des décisions par type, par formation et par solution. `tire` écarte les types donnés par `--exclus` (par défaut `qpc`, `avis`, `ordonnance` et `saisie`). Les options changent aussi la période (`--debut`, `--fin`), les chambres (`--chambres`), le nombre de décisions par chambre (`-n`) et la graine (`--graine`). `--nomenclatures` fait afficher par `essai` les nomenclatures de l'API. `python3 outils/echantillon.py --help` donne toutes les options. Le script ne demande que Python 3, sans paquet à installer.

## Les erreurs rencontrées

| Message | Cause | Remède |
|---|---|---|
| « La variable d'environnement JUDILIBRE_KEYID est vide » | La commande `export` n'a pas été lancée dans ce terminal | Relancer la ligne `export` |
| Erreur HTTP 403 sur `/taxonomy` | L'application PISTE n'est abonnée à aucune API | L'abonner à JUDILIBRE |
| Erreur HTTP 400 sur `/export`, à propos du paramètre `batch` | L'export demande le numéro de page à chaque page, y compris la première. L'adresse `next_batch` que renvoie l'API ne le porte pas | Corrigé dans le script le 10 décembre 2026 : il compte lui-même les pages jusqu'au total annoncé |
| Erreur HTTP 429 | Trop de requêtes | Le script attend puis réessaie quatre fois |

En cas d'erreur, le script affiche les paramètres envoyés et la réponse du serveur. Ni les uns ni l'autre ne contiennent la clé, qui passe dans un en-tête.

## Après le tirage

`tire` a écrit les 300 décisions le 10 décembre 2026. La suite ne demande plus l'API :

```
python3 outils/prepare.py
```

Le script écrit `donnees/decisions/`, `donnees/references/` et `donnees/jeux.json`, puis affiche le nombre de références par champ. Il applique les corrections de `outils/corrections.json` et s'arrête si l'une d'elles ne porte plus sur la valeur qu'elle remplace. Un nouveau tirage demanderait donc de revoir ces corrections.

## Les filtres du tirage

L'enseignant a décidé le 10 décembre 2026 d'écarter les non-admissions (formation `frr`) et les décisions dont la solution vaut `other`, avec les QPC et les avis. Ce sont les valeurs par défaut de `tire` : `--formations-exclues frr`, `--solutions-exclues qpc,qpcother,avis,other` et `--exclus qpc,avis,ordonnance,saisie` pour les types. Sur les 12 531 décisions de 2025 des six chambres, il en reste 5 834. `tire` affiche, chambre par chambre, combien il en garde. `echantillon.json` note les filtres employés.

## Ce que l'API a répondu le 10 décembre 2026

**Les listes de 2025**, écrites par `liste` le 10 décembre 2026, comptent 1 579 décisions pour `civ1`, 2 638 pour `civ2`, 1 330 pour `civ3`, 1 348 pour `comm`, 2 254 pour `soc` et 3 382 pour `cr`. Elles occupent 2,4 Mo. Une décision non publiée y est notée `["n"]`, mais `[]` dans sa fiche complète.

**Le type ne sert pas à choisir les arrêts récents.** La Cour de cassation compte 17 236 décisions dans l'API pour 2023, 16 351 pour 2024 et 16 277 pour 2025. Parmi elles, l'API ne marque du type `arret` que 118, 104 et 136 décisions, soit moins de 1 %. Sans filtre de date, elle en marque pourtant 405 376 sur 571 793. Le type semble donc renseigné pour les décisions anciennes, mais rarement pour les récentes. En 2025, le filtre `type=arret` ne gardait par exemple que 20 décisions de la première chambre civile et 54 de la chambre criminelle. Depuis le 10 décembre 2026, le script ne filtre plus sur le type. Les six chambres retenues écartent déjà les ordonnances de la Première présidence (`ordo`). `tire` écarte en plus les types listés par `--exclus`.

Les nomenclatures confirment les clés employées par le script et par la conception.

| Nomenclature | Clés |
|---|---|
| `type` | `arret`, `avis`, `qpc`, `ordonnance`, `saisie` et `other` |
| `chamber` | `pl`, `mi`, `civ1`, `civ2`, `civ3`, `comm`, `soc`, `cr`, `creun`, `ordo`, `allciv` et `other` |
| `formation` | `fp`, `fm`, `fs`, `f`, `frh` (restreinte hors RNSM/NA) et `frr` (restreinte RNSM/NA) |
| `publication` | `b` (Bulletin), `r` (Rapport), `l` (Lettres de chambre), `c` (Communiqué) et `n` (non publié) |
| `solution` | `cassation`, `rejet`, `annulation`, `avis`, `decheance`, `designation`, `irrecevabilite`, `nonlieu`, `qpc`, `qpcother`, `rabat`, `reglement`, `renvoi` et `other` |
