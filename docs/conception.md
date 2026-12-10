# TP 1 : extraire par des règles. Conception

Note du 10 décembre 2026, écrite par la session Claude à la demande de l'enseignant (« J'aimerais complètement revoir ce TP1, dans un nouveau dépôt ic-mines-nlp-tp1 »). Les décisions de l'enseignant sont signalées comme telles. Le reste est une proposition qu'il n'a pas encore validée.

## Ce que l'enseignant a décidé le 10 décembre 2026

- Le TP 1 est entièrement revu dans ce dépôt. Le TP du vendredi 11 décembre 2026 emploie encore l'ancien dépôt, `tp_nlp_regexps_mines`.
- Un nouvel échantillon de décisions est tiré dans Judilibre. L'enseignant le récupère, car il faut un accès à l'API.
- Les élèves extraient des métadonnées de la décision et des informations écrites dans son texte.
- Ils complètent un paquet Python. Une commande affiche l'exactitude par champ sur le jeu de mise au point. Le jeu de test ne sert qu'une fois, à la fin.
- L'échantillon écarte les non-admissions et les décisions dont la solution vaut `other` (voir « L'échantillon »).
- La référence du visa est prise dans les lignes « Vu … » du texte plutôt que dans l'API.
- La décision attaquée des arrêts de la chambre criminelle, que l'API ne donne pas, est prise dans le texte et vérifiée une à une.
- Une référence de l'API que le texte contredit est corrigée selon le texte. Chaque correction est listée avec sa raison dans `outils/corrections.json`.
- Le TP a trois niveaux : les huit champs du niveau 1 pour tous, quatre champs plus difficiles au niveau 2 pour les élèves à l'aise et un défi très dur. Les champs du niveau 2 sont la cour de renvoi, les frais de l'article 700, la composition de la cour et les arrêts cités. Le défi décompose le visa en articles.
- La correction reste hors de git et `outils/` reste dans le dépôt des élèves.
- Le champ `composition` compte les magistrats de chaque rôle, sans leurs noms. La loi interdit de réutiliser l'identité des magistrats et des greffiers pour évaluer, analyser, comparer ou prédire leurs pratiques professionnelles (article L. 111-13 du code de l'organisation judiciaire). Des noms associés à la solution permettraient de calculer un taux de cassation par président.

## Ce que le plan du cours demande

La ligne « C2 + TP1 » du plan (`docs/plan-mines-nlp-2026-2027-synthese.md` du dépôt `nlp-project`) dit ce qui est exigible : compléter les extractions sur les décisions Judilibre et mesurer l'exactitude par champ. Elle fournit l'analyse du document, le chargement et un jeu de mise au point distinct du jeu de test. Le plan ajoute trois règles valables dès le TP 1. Le jeu de mise au point est distinct du jeu de test. Les conventions de normalisation sont écrites. Seuls les champs annotés comptent, si bien qu'une valeur sans référence n'est pas une erreur.

Deux séances reprennent ce TP. Le TP 5 refait la même extraction avec un grand modèle de langue en sortie structurée. Il la compare aux règles sur le même jeu de test (exactitude par champ, coût et latence). Le cours 7 montre un agent de programmation qui écrit les règles du TP 1 contre la commande de score. Le paquet sépare donc trois choses : le chargement des décisions, l'extraction et le score.

## Ce qui change par rapport à l'ancien TP

| | Ancien TP (`tp_nlp_regexps_mines`) | Nouveau TP (ce dépôt) |
|---|---|---|
| Documents | 120 pages HTML du site de la Cour de cassation, prises à la main | Le texte brut de chaque décision, tel que l'API le donne, avec ses zones |
| Échantillon | 54 ordonnances de la Première présidence sur 120 | 300 décisions de 2025, 50 pour chacune de six chambres |
| Champs | Les métadonnées de l'en-tête HTML : chambre, formation, publication, numéro, ECLI et date | Des métadonnées et des informations du texte : la solution, la décision attaquée et les textes visés. Un niveau 2 de quatre champs et un défi pour les élèves à l'aise |
| Références | Écrites à partir des règles elles-mêmes, puis complétées. La solution n'est annotée qu'une fois et les textes visés jamais | Les métadonnées de l'API, comparées au texte des 300 décisions. Le visa vient du texte, comme la décision attaquée en chambre criminelle et tous les champs du niveau 2 et du défi. Onze références sont corrigées à la main |
| Mesure | `unittest`, réussi ou échoué par décision | L'exactitude par champ, sur deux jeux séparés |

## Les références : l'API, comparée au texte

L'API Judilibre rend chaque décision avec son texte (`text`), le découpage de ce texte en zones (`zones`) et des métadonnées saisies par la Cour de cassation. Ces métadonnées comprennent la chambre, le numéro, la date, la formation, la publication, la solution, les textes visés (`visa`) et la décision attaquée (`contested`). Les élèves ne voient que le texte et ses zones. Les métadonnées servent de références.

Le 10 décembre 2026, un premier jet des règles de correction a comparé ces références au texte des 300 décisions. Voici ce qu'il a montré.

- **Le numéro, la date, la chambre et la formation** concordent pour les 300 décisions, une fois `frh` ramené à `f`.
- **La publication** concorde pour 294 décisions. Cinq codes n'ont pas de lettre de publication (« Arrêt n° 410 F », « FS »). L'API y voit une décision non publiée dans quatre cas sur cinq. Le cinquième cas et une décision marquée « D » dans le texte ont été publiés au Bulletin après l'arrêt.
- **La solution** concorde pour 299 décisions. La dernière porte dans son en-tête « NON-LIEU A DESIGNATION DE JURIDICTION », que l'API classe en désignation.
- **La décision attaquée** concorde pour 240 des 244 décisions où l'API la donne. L'API ne la donne pour aucune décision de la chambre criminelle. Elle ne la donne pas non plus pour six recours de la deuxième chambre civile contre des refus d'inscription sur une liste d'experts.
- **Le visa de l'API** ne coïncide avec les lignes « Vu … » du texte que pour 154 décisions, auxquelles s'ajoutent 79 décisions sans visa d'un côté comme de l'autre. Pour 32 décisions, l'API donne les textes appliqués tirés de l'analyse du Bulletin, absents du texte. Ailleurs, elle découpe autrement une ligne qui vise plusieurs textes, tronque les longues lignes ou garde le « Vu l'article 700 » du dispositif.

L'enseignant en a tiré trois choix, rappelés dans la première section. Le visa est pris dans le texte, comme la décision attaquée de la chambre criminelle. Sept références sont corrigées selon le texte. `outils/prepare.py` construit les références ainsi. Il vérifie aussi que chaque correction porte encore sur la valeur de l'API qu'elle remplace.

## L'échantillon

Les filtres ont été décidés par l'enseignant le 10 décembre 2026, d'après les listes des décisions de 2025. Les autres points restent une proposition.

- **La source** est la Cour de cassation seule (`jurisdiction=cc`), sur une année entière, 2025.
- **Six chambres** sont retenues : les trois chambres civiles, la chambre commerciale, la chambre sociale et la chambre criminelle. Leurs clés dans l'API sont `civ1`, `civ2`, `civ3`, `comm`, `soc` et `cr`. Elles écartent d'elles-mêmes les ordonnances de la Première présidence.
- **Le type de décision ne sert pas de filtre**, car l'API ne le renseigne que pour moins de 1 % des décisions récentes. Les autres valeurs vont presque toutes dans `other`.
- **Les non-admissions sont écartées** (formation `frr`), décidé par l'enseignant. Elles font 44 % des décisions des chambres civiles. Ce sont presque toutes des rejets non motivés, sans textes visés.
- **Les solutions `other` sont écartées**, décidé par l'enseignant, comme les questions prioritaires de constitutionnalité (`qpc`, `qpcother`) et les avis. La solution `other` regroupe des issues hétérogènes, décrites par un libellé libre (`solution_alt`). Elle fait la moitié des décisions de la chambre criminelle.
- **Le réservoir** compte alors 5 834 décisions sur les 12 531 des six chambres : 742 pour `civ1`, 1 263 pour `civ2`, 585 pour `civ3`, 593 pour `comm`, 1 147 pour `soc` et 1 504 pour `cr`. On y trouve 58 % de cassations, 32 % de rejets, puis des non-lieux, des irrecevabilités et des annulations. 1 132 de ces décisions sont publiées.
- **50 décisions par chambre** sont tirées au hasard avec la graine 2026, soit 300 décisions.
- **Les deux jeux** prennent 17 décisions de chaque chambre pour la mise au point et les 33 autres pour le test, soit 102 et 198 décisions, tirées avec la graine 2026. Le jeu de test est le plus grand, car le TP 5 y compare plusieurs méthodes champ par champ.

`outils/echantillon.py` a fait le tirage le 10 décembre 2026. Ses réponses brutes sont dans `donnees/brut/` : les listes des décisions de 2025 (2,4 Mo) et les 300 décisions tirées (3,9 Mo). Le script demande une application PISTE abonnée à l'API Judilibre et la clé de cette application. Les commandes, la façon de ranger la clé et les erreurs rencontrées sont dans `echantillon.md`. `/export` répond toujours, bien que la documentation le dise obsolète. `/scan` le remplacerait au besoin (`--point scan`).

Après les corrections, les références comptent 175 cassations, 102 rejets, 8 non-lieux, 5 irrecevabilités, 4 annulations, 3 rabats, 2 désignations de juridiction et un renvoi. 64 décisions sont publiées et 189 ont au moins une ligne « Vu ».

## Les champs du niveau 1 et leurs conventions

Le texte des décisions de 2025 a un en-tête régulier. Celui des chambres civiles, commerciale et sociale donne la chambre en abrégé (« CIV. 3 »), puis « Arrêt du 18 décembre 2025 » ou « Audience publique du 5 mars 2025 », la solution en toutes lettres, le président, « Arrêt n° 624 F-D » et « Pourvoi n° Y 24-12.468 ». Celui de la chambre criminelle commence par « N° M 24-81.319 F-D » et donne la solution en capitales. Viennent ensuite la ligne « ARRÊT DE LA COUR DE CASSATION, TROISIÈME CHAMBRE CIVILE, DU 18 DÉCEMBRE 2025 », les parties et l'introduction. L'ECLI n'est pas dans le texte et ne fait donc pas partie des champs.

| Champ | Où il est dans le texte | Référence | Forme attendue |
|---|---|---|---|
| `numero` | « Pourvoi n° Y 24-12.468 », « Recours n° A 25-60.107 » ou, en criminelle, « N° M 24-81.319 F-D » | `number` de l'API | `"24-12.468"` |
| `date` | « ARRÊT DE LA COUR DE CASSATION, …, DU 18 DÉCEMBRE 2025 » | `decision_date` | `"2025-12-18"` |
| `chambre` | L'abréviation du début (« CIV. 3 », « SOC. ») ou la ligne « ARRÊT DE LA COUR DE CASSATION, TROISIÈME CHAMBRE CIVILE » | `chamber` | `"civ3"` |
| `formation` | Le code de « Arrêt n° 624 F-D » : F, FS ou FP | `formation`, avec `frh` ramené à `f` | `"f"`, `"fs"` ou `"fp"` |
| `publication` | Les lettres qui suivent le tiret du même code : B, R, L ou C pour une décision publiée, D pour une décision non publiée | `publication` | `["b"]`, `["b", "r"]` ou `["n"]` |
| `solution` | La ligne de l'en-tête qui la nomme, comme « Cassation partielle », « REJET » ou « NON-LIEU A STATUER » | `solution` | `"cassation"` |
| `attaquee` | L'introduction : « contre l'arrêt rendu le 26 mars 2024 par la cour d'appel de Rennes » (en criminelle : « contre l'arrêt de la cour d'appel de Nancy, chambre correctionnelle, en date du 18 janvier 2024 ») | `contested` (le texte en chambre criminelle) | `{"date": "2024-03-26", "juridiction": "cour d'appel de Rennes"}` |
| `visa` | Les lignes « Vu … » des motivations, comme « Vu l'article 1240 du code civil : » | Le texte | `["article 1240 du code civil"]` |

Les conventions de normalisation sont les suivantes.

1. **Le numéro** est celui du premier pourvoi quand plusieurs pourvois sont joints.
2. **La formation `frh` devient `f`.** Le texte écrit seulement « F » pour une formation restreinte. Les non-admissions (`frr`) sont écartées de l'échantillon.
3. **La publication se compare comme un ensemble.** L'API écrit tantôt `["b", "l"]`, tantôt `["l", "b"]`. Une décision non publiée vaut `["n"]`, que l'API écrive `[]` ou `["n"]`. Un code sans lettre, comme « F » ou « FS », marque une décision non publiée.
4. **La solution** est celle de l'en-tête. Quand l'en-tête en nomme deux, comme « REJET » puis « CASSATION PARTIELLE » pour deux pourvois, la référence garde la cassation.
5. **La décision attaquée** a deux parties : la date et la juridiction. La juridiction est la cour ou le tribunal, sans sa chambre ni son président : « par le premier président de la cour d'appel de Douai » donne « cour d'appel de Douai ». Quand plusieurs pourvois sont joints, la référence est la décision attaquée par le premier. Quand un pourvoi attaque plusieurs décisions, elle prend la plus récente. Le rabat d'un arrêt prend la décision attaquée par le pourvoi d'origine (« en cassation d'un arrêt rendu le 4 avril 2024 par la cour d'appel de Bordeaux »). Les requêtes en renvoi ou en désignation de juridiction n'ont pas de référence, pas plus que les recours contre un refus d'inscription sur une liste d'experts. Il reste 290 décisions qui ont une référence pour ce champ.
6. **Le visa** est la liste des lignes qui commencent par « Vu » avant « PAR CES MOTIFS ». Chaque entrée perd « Vu », l'article qui suit (« l' », « les ») et la ponctuation finale. Le « Vu l'article 700 du code de procédure civile » du dispositif n'en fait donc pas partie. Une décision sans ligne « Vu » a pour référence la liste vide, qui compte comme une autre.
7. **Les textes se comparent après normalisation**, pour la juridiction et le visa : sans la casse, sans les accents, sans article initial ni ponctuation autour, les traits d'union comptant comme des espaces. L'API écrit « Cour d'appel d'Aix en Provence » quand le texte écrit « cour d'appel d'Aix-en-Provence ».

## Le niveau 2 et le défi

L'enseignant a demandé le 10 décembre 2026 des exercices plus difficiles pour les élèves à l'aise, voire un exercice très dur. Leurs références viennent toutes du texte. `outils/regles_references.py` les construit et `outils/corrections.json` remplace celles que ces règles lisent mal. Leurs sorties ont été relues sur les 300 décisions (voir « Non vérifié »).

| Niveau | Champ | Où il est dans le texte | Forme attendue | Références |
|---|---|---|---|---|
| 2 | `renvoi` | Le dispositif : « les renvoie devant la cour d'appel de Paris autrement composée » | `"cour d'appel de Paris"` ou `"aucune"` | 182 cassations, annulations et rabats, dont 22 sans renvoi |
| 2 | `article_700` | Le paragraphe « En application de l'article 700 du code de procédure civile, … la somme de 3 000 euros » du dispositif | `[3000]` (et `[]` quand la Cour rejette les demandes) | 234 décisions, dont 102 qui rejettent les demandes |
| 2 | `composition` | La phrase « où étaient présents Mme X, président, M. Y, conseiller référendaire rapporteur, Mme Z, conseiller doyen, et Mme W, greffier de chambre » | `{"president": 1, "rapporteur": 1, "doyen": 1, "greffier": 1}` | 300 décisions, 1 625 magistrats |
| 2 | `arrets_cites` | Les citations comme « (1re Civ., 10 avril 2013, pourvoi n° 12-10.177, Bull. 2013, I, n° 67) » | `[{"chambre": "civ1", "date": "2013-04-10", "numero": "12-10.177"}]` | 300 décisions, dont 38 qui citent 56 arrêts |
| Défi | `articles` | Les lignes « Vu … », décomposées article par article | `[{"article": "954", "texte": "code de procédure civile"}, …]` | 300 décisions, dont 185 qui visent 365 articles de 51 textes |

Les conventions de ces champs sont les suivantes.

8. **La cour de renvoi** n'est notée que pour les cassations, les annulations et les rabats d'arrêt. Elle suit la convention de la décision attaquée : « la juridiction du premier président de la cour d'appel de Paris » et « la chambre de l'instruction de la cour d'appel de Paris, autrement composée » donnent « cour d'appel de Paris ». Une décision qui ne renvoie pas, comme « DIT n'y avoir lieu à renvoi », vaut `"aucune"`. Le « renvoie » d'un chef cité par « CASSE ET ANNULE, mais seulement en ce qu'il … » appartient à l'arrêt attaqué et ne compte pas.
9. **Les frais de l'article 700** sont les sommes écrites dans le paragraphe du dispositif qui commence par « En application de l'article 700 du code de procédure civile » ou par « Vu l'article 700 ». Elles sont gardées telles qu'écrites, sans multiplier une somme accordée « à chacun ». Elles se comparent comme une liste triée. Les sommes citées par le « CASSE ET ANNULE » n'en font pas partie. Une décision sans ce paragraphe, comme la plupart des arrêts de la chambre criminelle, n'a pas de référence.
10. **La composition** compte les magistrats nommés dans la phrase « où étaient présents … greffier de chambre », rôle par rôle. Les rôles forment une liste fermée : `president`, `rapporteur`, `doyen`, `conseiller`, `conseiller_referendaire`, `avocat_general` et `greffier`. Chaque personne a un seul rôle. Une fonction composée donne d'abord `president`, puis `rapporteur`, puis `doyen` : « conseiller doyen faisant fonction de président » donne `president` et « conseiller référendaire rapporteur » donne `rapporteur`. Une fonction au pluriel vaut pour chaque nom du groupe, si bien que « MM. A, B, conseillers » compte deux conseillers. Les noms sont lus pour être comptés, mais ne sont gardés ni dans les références ni dans les corrections. Un rôle absent peut être omis ou valoir 0. La précision et le rappel comptent les magistrats.
11. **Les arrêts cités** sont les arrêts de la Cour de cassation cités sous la forme « chambre, date, pourvoi n° … », n'importe où dans le texte. Les chambres prennent les clés de l'API, avec `pl` pour l'assemblée plénière et `mi` pour la chambre mixte. Une citation de deux pourvois donne deux arrêts. Un mois abrégé (« 23 oct. 2024 ») compte comme un autre. Les avis de la Cour, les décisions de la CJUE, de la CEDH ou du Conseil constitutionnel n'en font pas partie, pas plus que le numéro de la décision elle-même.
12. **Les articles** donnent, pour chaque article nommé dans une ligne « Vu », le texte auquel il appartient. Les subdivisions (« alinéa 3 », « § 1 », « II », « 1° ») disparaissent. Un intervalle comme « articles 20 à 22 » ou « 380-1 à 380-15 » donne chaque article. « Du même code » renvoie au dernier code nommé. Les textes nommés par une clause de version (« dans sa rédaction issue de la loi n° … ») ne sont pas visés. La description d'un texte (« relative à la sous-traitance ») est retirée de son nom. Un principe ou une note sans article ne donne rien. Le numéro se compare sans espace ni point après la lettre (« L. 743-23 » vaut « L743-23 »). Le texte se compare comme les autres textes.

## Le score

`python3 -m tp1.score` mesure le jeu de mise au point. Pour chaque champ, la commande affiche le nombre de décisions qui ont une référence, le nombre d'extractions correctes et leur rapport, l'exactitude. Une décision sans référence pour un champ ne compte pas pour ce champ. Une règle qui lève une exception compte comme une erreur, sans arrêter la mesure. Le tableau range les champs par niveau. Les champs qui sont des listes, soit le visa, la composition, les arrêts cités et les articles, reçoivent en plus une précision et un rappel, élément par élément.

Les options de la commande sont les suivantes. `--erreurs solution` liste les désaccords d'un champ, avec la valeur attendue et la valeur obtenue. Elle sert aussi sur le jeu de test, pour l'analyse que demande le rendu. Elle rappelle alors qu'il ne faut plus corriger les règles. `--markdown` écrit le tableau pour le rendu. `--test` mesure le jeu de test et rappelle qu'il ne sert qu'une fois. `--extraction` mesure un autre module de règles, comme la correction ou, au TP 5, l'extraction par un modèle de langue. `python3 -m tp1.donnees <id> --reference` affiche le texte d'une décision, le début de chacune de ses zones et sa référence.

## Ce que contient le dépôt

```
README.md                     l'énoncé
donnees/decisions/<id>.json   le texte de chaque décision et ses zones, sans les métadonnées
donnees/references/<id>.json  les champs de référence
donnees/jeux.json             les identifiants des deux jeux
tp1/donnees.py                charge et affiche les décisions, leurs zones et les références
tp1/extraction.py             une fonction par champ : numero et date sont écrites en exemple, les onze autres sont à écrire
tp1/score.py                  la commande de score
tp1/rendu.py                  prépare le fichier de rendu de l'élève
RESULTATS.md                  le modèle du fichier de résultats, que l'élève remplit
donnees/brut/                 les réponses de l'API, d'où tout le reste est refait
outils/echantillon.py         le tirage dans l'API (voir docs/echantillon.md)
outils/prepare.py             construit donnees/decisions, donnees/references et donnees/jeux.json
outils/regles_references.py   les règles qui construisent les références tirées du texte
outils/corrections.json       les onze références corrigées à la main, avec leur raison
outils/releve.py              relance le score sur les rendus des élèves et écrit le relevé de la classe
outils/releve_bac.py          ce que le relevé exécute dans le bac à sable, pour chaque rendu
docs/                         cette note et echantillon.md
correction/                   la correction, ignorée par git
```

Le paquet n'emploie que la bibliothèque standard de Python. Les commandes se lancent depuis la racine du dépôt.

Le TP est suivi en « fait » ou « pas fait » et les assistants de programmation sont permis. Le rendu est un seul fichier par élève, décidé par l'enseignant le 10 décembre 2026. `python3 -m tp1.rendu` le prépare. La commande lit l'adresse électronique que l'élève écrit en tête de `RESULTATS.md`, qui donne son nom au fichier (`tp1-<adresse>.zip`). Elle vérifie que les trois parties obligatoires sont remplies, à savoir l'analyse de trois erreurs du jeu de test, l'écart entre les deux jeux et ce qui a été confié à un assistant de programmation. Elle mesure enfin les deux jeux et range dans l'archive `extraction.py`, `RESULTATS.md` et les scores (`scores.md` pour la lecture, `scores.json` pour un relevé). Elle avertit quand un champ du niveau 1 reste à 0 % ou quand les règles importent un module hors de la bibliothèque standard. Les élèves n'ont donc rien à recopier. L'enseignant peut relancer le score sur le code de chacun. Avec un assistant, écrire les règles devient rapide. L'intérêt se déplace donc vers l'écart entre les deux jeux et vers l'analyse des erreurs, ce que préparent le TP 5 et le cours 7. Je propose que le niveau 2 et le défi restent facultatifs, sans rien changer au suivi.

## La correction et les scores à attendre

`correction/extraction.py` donne une règle pour chacun des treize champs et reprend les deux exemples. Pour le niveau 2 et le défi, elle emploie les règles de `outils/regles_references.py`. Elle obtient 100 % sur chaque champ du jeu de mise au point. Sur le jeu de test, elle obtient 100 % partout sauf pour la composition (98,5 %) et les articles (99,5 %), où elle bute sur les textes irréguliers corrigés à la main. Ces chiffres ne prédisent pas ceux des élèves, car la correction a été écrite en regardant les 300 décisions, test compris. Elle reprend de plus les règles qui construisent les références tirées du texte. Ils montrent seulement qu'une règle peut atteindre chaque référence. Les deux exemples donnent 100 % pour le numéro et la date. Les autres champs restent à 0 %.

Les textes de 2025 sont très réguliers. Au niveau 1, les difficultés tiennent à des variantes rares : les recours (« Recours n° »), les codes sans lettre, les en-têtes à deux solutions, les rabats d'arrêt, les pourvois joints, « 1ER » pour le premier du mois et la tournure propre à la chambre criminelle. Des élèves qui écrivent leurs règles sur les 102 décisions de mise au point en rencontreront certaines pour la première fois dans le jeu de test. C'est l'écart que le rendu demande d'analyser. Le niveau 2 demande de découper des énumérations (la composition), de distinguer un passage d'un autre qui lui ressemble (les sommes et les renvois cités par le « CASSE ET ANNULE ») et de ramener des abréviations à des clés (les arrêts cités). Le défi demande de rattacher chaque article à son texte malgré les énumérations, les intervalles, « du même code » et les clauses de version. Une seule expression régulière n'y suffit pas : il faut un petit analyseur.

## Le travail à faire, dans l'ordre

1. **L'échantillon est tiré.** L'enseignant l'a fait le 10 décembre 2026 avec `outils/echantillon.py`.
2. **Les références sont préparées** par `outils/prepare.py`, avec `outils/corrections.json`. Fait le 10 décembre 2026.
3. **Le paquet et la correction sont écrits**, avec le niveau 2 et le défi. Fait le 10 décembre 2026.
4. **L'énoncé** (`README.md`) est écrit, le 10 décembre 2026. Il lui manque l'adresse du dépôt dans la commande `git clone` et la façon de rendre le travail.
5. **L'enseignant crée le dépôt distant**, ajoute l'entrée `mgit` et publie.

## Questions ouvertes

1. **Le partage entre les deux jeux** : 17 et 33 décisions par chambre, soit 102 et 198, est une proposition.
2. **Un jeu hors domaine** reste possible en option : quelques dizaines d'arrêts de cours d'appel (`jurisdiction=ca`) montreraient que des règles écrites pour un format cassent quand le format change. Le TP 5 y trouverait un argument pour le modèle de langue.
3. **Le dépôt distant** : le GitLab de l'école (comme `ic-mines-nlp`) ou GitHub (comme l'ancien TP). Les élèves doivent pouvoir cloner le dépôt sans compte.
4. **Le cours 2** : ses diapositives, son notebook et la partie 3 de `chiffres.py` emploient les 120 anciennes décisions. Il faudra choisir entre les garder ou passer au nouvel échantillon pour la session suivante.
5. **Les réponses brutes de l'API** (`donnees/brut/`, 6,3 Mo) : je propose de les garder dans git, pour que les références puissent être refaites même si l'API change.
6. **Le relevé des rendus et ce qui fait le TP « fait »** : les élèves déposent `tp1-<adresse>.zip` dans un dossier du cloud de l'école en mode « dépôt de fichiers », créé par l'enseignant le 10 décembre 2026 (https://cloud.minesparis.psl.eu/index.php/s/56MpNTZyVPaAPX1). Le lien est dans l'énoncé et dans le message de `tp1.rendu` (`DEPOT`). L'enseignant protège le dossier par un mot de passe, qu'il donne en cours, car le lien est public dès que le dépôt des élèves l'est. Un élève qui dépose deux fois laisse deux fichiers : la date de `scores.json` dit lequel est le plus récent. Le relevé de la classe (`outils/releve.py`) est écrit, à la demande de l'enseignant du 10 décembre 2026. Il lit l'archive du dossier de dépôt et garde le rendu le plus récent de chaque élève. Il applique les règles de l'élève aux 300 décisions dans un conteneur Docker sans réseau, qui ne voit ni les références ni la commande de score, puis calcule le score hors du conteneur. Il écrit dans `releve/`, ignoré par git, le tableau des élèves avec la classe champ par champ, un CSV, tous les `RESULTATS.md` à la suite et le rendu retenu de chaque élève. L'option `--liste` signale les élèves sans rendu. Le mode avec conteneur n'a pas encore été essayé, faute de Colima lancé. Le mode `--local`, qui exécute le code des élèves avec les droits de l'enseignant, a été essayé sur six faux rendus. L'énoncé propose que le TP soit fait quand le rendu contient le niveau 1 et `RESULTATS.md` rempli.
7. **Ce que voient les élèves** : `docs/` est dans leur dépôt. Cette note y donne les scores de la correction et la liste des variantes difficiles, comme `outils/` y donne les règles des références. L'énoncé ne prévient les élèves que pour `outils/`.

## Non vérifié

- **Ce que je sais de l'API** vient de sa documentation, lue le 10 décembre 2026 : le README du dépôt `Cour-de-cassation/judilibre-search` et sa spécification OpenAPI, en version 1.2.5. Le nom de l'en-tête de la clé, les nomenclatures, la pagination de `/export` et le téléchargement des décisions ont été confirmés par l'API le 10 décembre 2026. Les quotas ne sont pas encore publiés.
- **Les références** : les 50 décisions attaquées de la chambre criminelle ont été lues une à une, comme les corrections. Les 67 visas qui diffèrent de l'API ne l'ont été qu'en partie. La règle a été vérifiée sur les lignes « Vu » qui ne finissent pas par un deux-points et sur celles qui sont hors des motivations.
- **Les références du niveau 2 et du défi** ont été construites par des règles, puis relues. La cour de renvoi a été comparée à toutes les tournures « renvoi » des dispositifs. Les sommes de l'article 700 l'ont été à tous les paragraphes qui les contiennent. Les arrêts cités ont été comparés à tous les numéros de pourvoi des textes. Les 176 lignes de visa distinctes ont été relues une à une avec leur décomposition. La composition n'a été relue que là où elle sortait de l'ordinaire, comme un nom suspect ou un rôle en double ou absent.
- **La licence et la loi.** Que les décisions soient diffusées sous la Licence Ouverte 2.0 d'Etalab, avec les conditions générales d'utilisation de la Cour de cassation, vient de la page du ministère de la Justice sur l'open data des décisions de justice, vue par une recherche le 10 décembre 2026. Le texte de l'article L. 111-13 du code de l'organisation judiciaire n'a pas pu être lu sur Légifrance, qui refuse les accès automatiques. Sa teneur vient des amendements parlementaires qui l'ont introduit et du décret de 2021 qui s'y réfère.
