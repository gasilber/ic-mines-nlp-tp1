# TP 1 : extraire des informations d'arrêts de la Cour de cassation

Les expressions régulières ont été présentées au cours n°2 et vous les appliquez dans ce TP à un vrai corpus de 300 arrêts rendus par la Cour de cassation en 2025. Vous écrirez une fonction par champ à extraire, comme la chambre, la solution ou la décision attaquée. Une commande mesurera ensuite l'exactitude de vos règles, champ par champ, sur un jeu de mise au point puis, une seule fois, sur un jeu de test.

Le TP a trois niveaux:

- **le niveau 1** est l'attente minimale. Il compte huit champs, dont deux sont écrits en exemple. Vous écrirez les six autres;
- **le niveau 2** est pour aller plus loin. Il compte quatre champs plus difficiles, qui sont la cour de renvoi, les frais de l'article 700, la composition de la cour et les arrêts cités;
- **le défi** est très difficile. Le visa y est décomposé en articles et chaque article est rattaché au texte auquel il appartient.

Le TP est fait quand vous avez rendu le fichier produit par `python3 -m tp1.rendu`, avec vos règles du niveau 1 et votre fichier `RESULTATS.md` (voir « Ce que vous rendez »). Les assistants de programmation sont permis mais fortement déconseillé (vous apprendrez moins de choses).

## Installer

Le TP ne nécessite que Python 3.9 ou une version plus récente, sans autre paquet. Les commandes se lancent depuis la racine du dépôt.

```bash
git clone https://github.com/gasilber/ic-mines-nlp-tp1
cd ic-mines-nlp-tp1
python3 -m tp1.score
```

La dernière commande affiche le tableau des scores. Seuls le numéro et la date, écrits en exemple, y sont déjà à 100 %, vous devez arriver à ce même score pour tous les autres éléments.

## Les données

`donnees/decisions/` contient 300 arrêts de 2025, 50 pour chacune de six chambres : les trois chambres civiles, la chambre commerciale, la chambre sociale et la chambre criminelle. Chaque arrêt a son texte brut et ses zones, que la Cour de cassation découpe elle-même. Les zones sont l'introduction (`introduction`), l'exposé du litige (`expose`), les moyens (`moyens`), les motivations (`motivations`) et le dispositif (`dispositif`). Il en manque dans 26 arrêts et trois arrêts n'en ont aucune.

Les arrêts sont répartis en deux jeux, tirés au hasard dans chaque chambre :

- **le jeu de mise au point** compte 102 arrêts. Vous y lisez les textes, les références et vos erreurs autant que vous le voulez ;
- **le jeu de test** compte 198 arrêts. Il sert à mesurer vos règles sur des textes que vous n'avez pas vus. Il ne sert qu'une fois, à la fin. **Ne lisez pas ses textes avant**.

`donnees/references/` donne, pour chaque arrêt, la valeur attendue de chaque champ, que l'on appelle sa référence. Une référence `null` signifie que le champ n'a pas de valeur pour cet arrêt. Il ne compte alors pas, quoi que rende votre règle.

### Lire un arrêt

```bash
python3 -m tp1.donnees                                        # les identifiants du jeu de mise au point
python3 -m tp1.donnees 67a45bf26f209ee13f481a96               # le texte d'un arrêt, avec le début de chaque zone marqué
python3 -m tp1.donnees 67a45bf26f209ee13f481a96 --reference   # ajoute sa référence
```

En Python, un arrêt est un objet `Decision`. Il a un identifiant (`d.id`) et un texte (`d.texte`). `d.zone("dispositif")` rend le texte d'une zone. Il rend la chaîne vide si l'arrêt n'a pas cette zone.

```python
from tp1 import donnees

d = donnees.decision("67a45bf26f209ee13f481a96")
print(d.zone("introduction"))
print(donnees.reference(d.id)["solution"])

for d in donnees.jeu("mise_au_point"):     # les 102 arrêts du jeu de mise au point
    ...
```

Voici le début du texte de cet arrêt de la troisième chambre civile, dont les lignes vides sont réduites. Le texte a la mise en page de l'original, avec ses lignes vides, ses espaces en début de ligne et ses titres en lettres espacées. Les noms des parties sont occultés par la Cour (« Mme [K] [V] »). Le nom de la présidente est remplacé ici par X.

```
CIV. 3

 CL

 COUR DE CASSATION
 ______________________

 Audience publique du 6 février 2025

 Cassation partielle

 Mme X, président

 Arrêt n° 80 F-D

 Pourvoi n° P 23-21.057

 R É P U B L I Q U E F R A N Ç A I S E
 _________________________

 AU NOM DU PEUPLE FRANÇAIS
 _________________________

 ARRÊT DE LA COUR DE CASSATION, TROISIÈME CHAMBRE CIVILE, DU 6 FÉVRIER 2025

 Mme [K] [V], domiciliée [Adresse 4], a formé le pourvoi n° P 23-21.057 contre l'arrêt rendu le 11 juillet 2023 par la cour d'appel de Poitiers (1re chambre civile), dans le litige l'opposant :
```

Les arrêts de la chambre criminelle ont un autre en-tête. Leur numéro vient en premier (« N° E 24-80.048 F-D ») et leur solution est écrite en capitales (« CASSATION »).

## Écrire les règles

`tp1/extraction.py` contient une fonction par champ. Chacune reçoit un arrêt et rend la valeur du champ. Elle rend `None` quand elle ne la trouve pas. `numero` et `date` sont écrites en exemple. Les autres rendent `None` tant que vous ne les avez pas écrites. Voici l'exemple du numéro.

```python
def numero(d):
    m = re.search(r"\b\d{2}-\d{2}\.\d{3}\b", d.texte)
    return m.group(0) if m else None
```

Une méthode efficace consiste à regarder d'abord toutes les variantes d'un passage dans le jeu de mise au point. Vous écrivez ensuite la règle, puis vous lisez ses erreurs. Ce programme compte par exemple les codes qui suivent « Arrêt n° » :

```python
import re
from collections import Counter
from tp1 import donnees

codes = Counter()
for d in donnees.jeu("mise_au_point"):
    m = re.search(r"Arrêt n° \d+ (\S+)", d.texte)
    codes[m.group(1) if m else None] += 1
print(codes.most_common())
```

Il affiche `[('F-D', 59), (None, 17), ('F-B', 14), ('FS-B', 8), ('FS-D', 3), ('FS-B+R', 1)]`. Les 17 arrêts sans « Arrêt n° » sont ceux de la chambre criminelle, qu'il faut lire autrement.

Pour essayer une fonction sur un arrêt dans un interpréteur, rechargez le module après chaque modification du fichier :

```python
import importlib
from tp1 import donnees, extraction

d = donnees.decision("67a45bf26f209ee13f481a96")
extraction.chambre(d)
importlib.reload(extraction)
```

Voici quelques rappels sur le module `re` de Python, que décrivent sa [documentation](https://docs.python.org/fr/3/library/re.html) et son [guide](https://docs.python.org/fr/3/howto/regex.html).

- `re.search(motif, texte)` rend la première occurrence du motif ou `None`. `re.findall` rend toutes les occurrences et `re.finditer` parcourt les objets qui les décrivent.
- Un groupe nommé s'écrit `(?P<jour>\d+)` et se lit avec `m["jour"]`.
- L'option `re.S` fait reconnaître le saut de ligne par le point. L'option `re.M` fait valoir `^` et `$` au début et à la fin de chaque ligne. Avec l'option `re.I`, la casse ne compte pas.
- `.*?` reconnaît le moins de caractères possible, au lieu du plus possible pour `.*`.
- `\s` reconnaît aussi le saut de ligne et les espaces insécables. Une somme comme « 3 000 euros » s'écrit le plus souvent avec une espace ordinaire, mais parfois avec une espace insécable ou un point.
- Chercher dans une zone plutôt que dans tout le texte évite bien des faux positifs.

## Mesurer

```bash
python3 -m tp1.score                       # le tableau des scores sur le jeu de mise au point
python3 -m tp1.score --erreurs solution    # les désaccords d'un champ : l'arrêt, la valeur attendue et la valeur obtenue
python3 -m tp1.score --erreurs visa --max 50
```

L'exactitude d'un champ est la part des arrêts dont la valeur extraite est égale à la référence, une fois les deux normalisées (voir les conventions). Les arrêts dont la référence est `null` ne comptent pas. Une fonction qui lève une exception compte comme une erreur pour l'arrêt concerné, sans arrêter la mesure.

Pour les champs qui sont des listes, soit le visa, la composition, les arrêts cités et les articles, le tableau donne en plus une précision et un rappel, élément par élément. La précision est la part des éléments extraits qui sont attendus. Le rappel est la part des éléments attendus qui sont extraits.

Quand vos règles sont complètes, mesurez le jeu de test :

```bash
python3 -m tp1.score --test                   # le tableau du jeu de test
python3 -m tp1.score --test --erreurs attaquee
```

Ne modifiez plus vos règles après cette mesure. Le score d'une règle corrigée d'après les erreurs du jeu de test ne mesure plus ce qu'elle donnerait sur des textes nouveaux.

## Les champs du niveau 1

Les exemples de la dernière colonne viennent de l'arrêt cité plus haut, sauf pour la publication et la formation.

| Champ | Où le trouver | Forme attendue |
|---|---|---|
| `numero` | « Pourvoi n° P 23-21.057 » (« N° E 24-80.048 F-D » en chambre criminelle) | `"23-21.057"` |
| `date` | « ARRÊT DE LA COUR DE CASSATION, …, DU 6 FÉVRIER 2025 » | `"2025-02-06"` |
| `chambre` | « CIV. 3 » au début et la ligne « ARRÊT DE LA COUR DE CASSATION, TROISIÈME CHAMBRE CIVILE » | `"civ1"`, `"civ2"`, `"civ3"`, `"comm"`, `"soc"` ou `"cr"` |
| `formation` | Le code de « Arrêt n° 80 F-D » : F (formation restreinte), FS (formation de section) ou FP (formation plénière de chambre) | `"f"`, `"fs"` ou `"fp"` |
| `publication` | Les lettres qui suivent le tiret du même code : B (Bulletin), R (Rapport annuel), L (Lettres de chambre) ou C (communiqué). D marque un arrêt non publié | `["b"]`, `["b", "r"]` ou `["n"]` |
| `solution` | La ligne de l'en-tête qui la nomme, comme « Cassation partielle », « REJET » ou « Non-lieu à statuer » | `"cassation"`, `"rejet"`, `"nonlieu"`, `"irrecevabilite"`, `"annulation"`, `"rabat"`, `"designation"` ou `"renvoi"` |
| `attaquee` | L'introduction : « contre l'arrêt rendu le 11 juillet 2023 par la cour d'appel de Poitiers (1re chambre civile) » | `{"date": "2023-07-11", "juridiction": "cour d'appel de Poitiers"}` |
| `visa` | Les lignes « Vu … » des motivations, comme « Vu l'article 455 du code de procédure civile : » | `["article 455 du code de procédure civile"]` |

Les conventions du niveau 1 sont les suivantes.

1. **Le numéro** est celui du premier pourvoi quand plusieurs pourvois sont joints.
2. **La publication** se compare comme un ensemble, si bien que l'ordre des lettres ne compte pas. Un arrêt non publié vaut `["n"]`, que son code porte un D ou aucune lettre, comme « F » ou « FS ».
3. **La solution** est celle de l'en-tête. Quand l'en-tête en nomme deux, comme « REJET » puis « CASSATION PARTIELLE » pour deux pourvois, la référence est la cassation. Une cassation partielle ou sans renvoi reste une cassation.
4. **La décision attaquée** a deux parties, sa date et sa juridiction. La juridiction est la cour ou le tribunal, sans sa chambre ni son président : « par le premier président de la cour d'appel de Douai » donne « cour d'appel de Douai » et « la chambre de l'instruction de la cour d'appel de Nancy » donne « cour d'appel de Nancy ». Quand plusieurs pourvois sont joints, la référence est la décision attaquée par le premier. Quand un pourvoi attaque plusieurs décisions, elle prend la plus récente. Le rabat d'un arrêt prend la décision attaquée par le pourvoi d'origine. Les requêtes en renvoi ou en désignation de juridiction n'ont pas de référence pour ce champ, pas plus que les recours contre un refus d'inscription sur une liste d'experts.
5. **Le visa** est la liste des lignes qui commencent par « Vu » avant « PAR CES MOTIFS », une entrée par ligne. Chaque entrée perd « Vu », l'article qui suit (« l' », « les ») et la ponctuation finale. Le « Vu l'article 700 du code de procédure civile » du dispositif n'en fait donc pas partie. Un arrêt sans ligne « Vu » a pour référence la liste vide, qui compte comme une autre : rendez alors `[]` et non `None`.
6. **Les textes se comparent après normalisation**, pour les juridictions, le visa et les articles : sans la casse, sans les accents, sans article initial ni ponctuation autour, les traits d'union comptant comme des espaces. « Cour d'appel d'Aix en Provence » vaut ainsi « cour d'appel d'Aix-en-Provence ».

## Le niveau 2

| Champ | Où le trouver | Forme attendue |
|---|---|---|
| `renvoi` | Le dispositif : « les renvoie devant la cour d'appel de Bordeaux » | `"cour d'appel de Bordeaux"` (`"aucune"` sans renvoi) |
| `article_700` | Le paragraphe du dispositif « En application de l'article 700 du code de procédure civile, rejette la demande formée par … et condamne … à payer à Mme [K] [V] la somme de 3 000 euros » | `[3000]` |
| `composition` | La phrase « où étaient présents Mme X, président, M. Y, conseiller référendaire rapporteur, Mme Z, conseiller doyen, et Mme W, greffier de chambre » (noms remplacés ici par des lettres) | `{"president": 1, "rapporteur": 1, "doyen": 1, "greffier": 1}` |
| `arrets_cites` | Les citations d'arrêts, comme « (1re Civ., 10 avril 2013, pourvoi n° 12-10.177, Bull. 2013, I, n° 67) » | `[{"chambre": "civ1", "date": "2013-04-10", "numero": "12-10.177"}]` |

Les conventions du niveau 2 sont les suivantes.

7. **La cour de renvoi** n'est notée que pour les cassations, les annulations et les rabats. Elle suit la convention de la décision attaquée : « devant la chambre de l'instruction de la cour d'appel de Paris, autrement composée » donne « cour d'appel de Paris ». Un arrêt qui ne renvoie pas, comme « DIT n'y avoir lieu à renvoi », vaut `"aucune"`. Le « renvoie » d'un chef de l'arrêt attaqué, cité par « CASSE ET ANNULE, mais seulement en ce qu'il … », ne compte pas.
8. **Les frais de l'article 700** sont les sommes écrites dans le paragraphe du dispositif qui commence par « En application de l'article 700 du code de procédure civile » ou par « Vu l'article 700 ». Elles sont gardées telles qu'écrites, sans multiplier une somme accordée « à chacun ». Elles se comparent sans tenir compte de leur ordre. Un paragraphe qui ne fait que rejeter les demandes vaut `[]`. Les sommes citées par le « CASSE ET ANNULE » n'en font pas partie. Un arrêt sans ce paragraphe, comme la plupart des arrêts de la chambre criminelle, n'a pas de référence.
9. **La composition** compte les magistrats nommés dans la phrase « où étaient présents … greffier de chambre », rôle par rôle. Les rôles sont `president`, `rapporteur`, `doyen`, `conseiller`, `conseiller_referendaire`, `avocat_general` et `greffier`. Chaque personne a un seul rôle. Une fonction composée donne d'abord `president`, puis `rapporteur`, puis `doyen` : « conseiller doyen faisant fonction de président » donne `president` et « conseiller référendaire rapporteur » donne `rapporteur`. Les formes féminines et les variantes (« conseiller de la chambre », « avocate générale référendaire ») ont le rôle de leur forme simple. Une fonction au pluriel vaut pour chaque nom du groupe, si bien que « MM. A, B, conseillers » compte deux conseillers. Un rôle absent peut être omis ou valoir 0. Les noms ne sont pas demandés (voir « Source et licence des données »).
10. **Les arrêts cités** sont les arrêts de la Cour de cassation cités sous la forme « chambre, date, pourvoi n° … », n'importe où dans le texte. Leur chambre prend les clés du champ `chambre`, avec `pl` pour l'assemblée plénière (« Ass. plén. ») et `mi` pour la chambre mixte (« Ch. mixte »). Une citation de deux pourvois donne deux arrêts. Un mois peut être abrégé, comme dans « 23 oct. 2024 ». Les avis de la Cour et les décisions d'autres juridictions, comme la Cour de justice de l'Union européenne ou le Conseil constitutionnel, n'en font pas partie, pas plus que le numéro de l'arrêt lui-même. Chaque arrêt compte une fois. Un arrêt qui n'en cite aucun vaut `[]`.

## Le défi

Le champ `articles` part des lignes du visa et donne, pour chaque article nommé, le texte auquel il appartient.

```python
[{"article": "954", "texte": "code de procédure civile"}, {"article": "L. 1235-3", "texte": "code du travail"}]
```

Voici quatre exemples de lignes de visa écrits sur le modèle de celles du corpus. La seconde colonne donne les articles qu'elles visent.

| Ligne « Vu … » | Articles attendus |
|---|---|
| « les articles L. 1235-3 et L. 1235-4 du code du travail, ensemble l'article 455 du code de procédure civile » | L. 1235-3 et L. 1235-4 du code du travail, 455 du code de procédure civile |
| « l'article 1231-1 du code civil, dans sa rédaction issue de l'ordonnance n° 2016-131 du 10 février 2016 » | 1231-1 du code civil |
| « l'article 6, § 1, de la Convention de sauvegarde des droits de l'homme et des libertés fondamentales » | 6 de la Convention de sauvegarde des droits de l'homme et des libertés fondamentales |
| « les articles 380-1 à 380-3 du code de procédure pénale et 593 du même code » | 380-1, 380-2, 380-3 et 593 du code de procédure pénale |

Une seule expression régulière ne suffit pas. Il faut un petit analyseur qui découpe la ligne, garde les articles en attente jusqu'à ce que leur texte soit nommé et conserve le dernier code.

11. **Les articles** suivent ces conventions.
    - Les subdivisions disparaissent, comme « alinéa 3 », « § 1 », « II » ou « 1° ».
    - Un intervalle comme « articles 20 à 22 » ou « 380-1 à 380-3 » donne chaque article.
    - « Du même code » renvoie au dernier code nommé.
    - Les textes nommés par une clause de version, comme « dans sa rédaction issue de la loi n° … », ne sont pas visés.
    - Le nom d'un texte est celui qui est écrit dans la ligne, sans sa description : « loi n° 75-1334 du 31 décembre 1975 relative à la sous-traitance » donne « loi n° 75-1334 du 31 décembre 1975 ». Un sigle reste un sigle, comme « CESEDA ».
    - Un principe ou une note sans article ne donne rien. Un arrêt sans ligne « Vu » vaut `[]`.
    - Le numéro d'un article se compare sans espace ni point après sa lettre : « L. 743-23 » vaut « L743-23 », « 1er » vaut « 1 » et « 44 bis » vaut « 44bis ». Le texte se compare comme les autres textes.

## Ce que vous rendrez

La date et l'heure limite de rendu de vos résultats est le **11/12/2026 à 23h59 AoE**.

Vous rendrez un seul fichier, produit par la commande `python3 -m tp1.rendu`. Avant de la lancer, remplissez `RESULTATS.md`, à la racine du dépôt. Ses commentaires donnent la consigne de chaque partie.

- **Votre adresse électronique de l'école** va sur la ligne « Adresse électronique : ». Elle donne son nom au fichier de rendu.
- **Trois erreurs du jeu de test.** Prenez-les si possible dans trois champs différents. Pour chacune, donnez l'arrêt, la valeur attendue et la valeur obtenue. Expliquez sa cause : une variante peut manquer au jeu de mise au point, une règle peut être trop étroite ou trop large et une référence peut être discutable. Dites ce qu'il aurait fallu pour l'éviter.
- **L'écart entre les deux jeux.** Dites en quelques phrases quels champs perdent le plus et pourquoi.
- **L'assistant de programmation.** Dites ce que vous lui avez demandé et ce que vous avez vérifié vous-même. Écrivez « aucun » si vous n'en avez pas employé (bravo !).

Si une référence vous semble fausse, signalez-la dans la partie « Remarques » avec l'identifiant de l'arrêt. Les références ont été construites avec beaucoup de soins par des règles et relues, mais une erreur reste possible.

```bash
python3 -m tp1.rendu
```

La commande vérifie que `RESULTATS.md` est rempli. Elle mesure vos règles sur les deux jeux, puis écrit à la racine du dépôt le fichier `tp1-<votre adresse>.zip`. Ce fichier contient `tp1/extraction.py`, `RESULTATS.md` et les scores des deux jeux, que vous n'avez donc pas à recopier. Vos règles doivent tenir dans `tp1/extraction.py` et ne dépendre que de la bibliothèque standard, car elles doivent pouvoir tourner chez l'enseignant. Vous pouvez relancer la commande autant de fois que nécessaire, car elle remplace le fichier.

Déposez ce fichier dans le dossier de dépôt du cloud de l'école :

<https://cloud.minesparis.psl.eu/index.php/s/56MpNTZyVPaAPX1>

Le mot de passe du dossier est donné en cours. Vous ne voyez pas les fichiers déjà déposés, ni les vôtres ni ceux des autres. Si vous déposez une nouvelle version, seule la plus récente compte.

## Ce que contient le dépôt

```
README.md                     cet énoncé
RESULTATS.md                  vos résultats, à remplir avant le rendu
tp1/extraction.py             vos règles : une fonction par champ
tp1/donnees.py                le chargement des arrêts, de leurs zones et des références
tp1/score.py                  la commande de score
tp1/rendu.py                  la commande qui produit le fichier de rendu
donnees/decisions/<id>.json   le texte de chaque arrêt et ses zones
donnees/references/<id>.json  les références de chaque arrêt
donnees/jeux.json             les identifiants des deux jeux
donnees/brut/                 les réponses de l'API Judilibre, d'où tout le reste est refait
outils/                       les scripts qui ont servi à tirer l'échantillon et à construire les références
correction/extraction.py      la correction, publiée après la date de rendu
```

`outils/regles_references.py` contient les règles qui produisent les références tirées du texte, soit le visa, la décision attaquée en chambre criminelle, le niveau 2 et le défi. Le lire avant d'avoir fini revient à lire une correction. Vous pourrez y comparer vos règles une fois le TP rendu.

## La correction

La correction est dans `correction/extraction.py`, publiée le 14 décembre 2026, après la date de rendu. Elle contient une règle pour chacun des huit champs du niveau 1 puis, pour le niveau 2 et le défi, les règles de `outils/regles_references.py`. Elle se mesure comme vos règles :

```sh
python3 -m tp1.score --extraction correction.extraction
python3 -m tp1.score --extraction correction.extraction --test
```

Elle a été écrite en lisant les 300 arrêts, ceux du jeu de test compris. Elle atteint donc 100 % sur le jeu de mise au point et presque 100 % sur le jeu de test : 98,5 % pour `composition`, 99,5 % pour `articles` et 100 % pour les autres champs. Ses scores ne se comparent pas aux vôtres, puisque vous ne deviez pas regarder le jeu de test. Comparez plutôt vos règles aux siennes, champ par champ, sur les arrêts où elles diffèrent.

## Source et licence des données

Les arrêts viennent de l'API Judilibre de la Cour de cassation, qui les a fournis le 10 décembre 2026. Ils sont diffusés sous la Licence Ouverte 2.0 d'Etalab, avec les conditions générales d'utilisation de la Cour de cassation. Les références viennent des métadonnées de l'API et du texte des arrêts. Onze d'entre elles ont été corrigées à la main, avec leur raison, dans `outils/corrections.json`.

Les noms des parties sont occultés par la Cour avant la diffusion. Ceux des magistrats et des greffiers restent, mais la loi interdit de réutiliser leur identité pour évaluer, analyser, comparer ou prédire leurs pratiques professionnelles (article L. 111-13 du code de l'organisation judiciaire). C'est pourquoi le champ `composition` compte les magistrats sans les nommer.
