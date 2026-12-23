# VéloCité : la station de vélos de l'Accor Arena sera-t-elle vide dans l'heure ?

![CI](https://github.com/Ngoda-Boece/velocite/actions/workflows/ci.yml/badge.svg)

TP maison du cours MLOps (aivancity, PGE3), **en trinôme**. **Version de départ** : le prototype
d'un data scientist, qui « marche sur son PC ». À vous d'en faire un service
reproductible, testé, intégré en continu, conteneurisé et livré en **deux versions** (consignes :
`tp-maison-velocite.html`). À rendre le **dimanche 6 décembre 2026 à 23h59**, sur Blackboard : le **projet en ZIP** + le lien du **dépôt GitHub public**.

## Le cas

VéloCité est une équipe **fictive** d'exploitation de vélos en libre-service. Elle
s'occupe d'une station bien réelle : celle de **Paris-Bercy, devant l'Accor Arena**
(12e). À la sortie d'un concert, des centaines de spectateurs cherchent un vélo
en même temps ; le week-end, Bercy Village et le parc de Bercy attirent du monde.
L'équipe veut prévoir **si la station sera vide dans l'heure** pour y envoyer à
l'avance un camion de vélos.

## Les données (`data/raw/`)

`releves.csv` : un relevé par heure, du 1er octobre au 25 novembre 2026 (1344 lignes).

- **Réel** : dates, vacances de la Toussaint (zone C), 1er et 11 Novembre, programmation
  de l'Accor Arena (relevée sur des billetteries en ligne, une date a pu changer),
  météo heure par heure à Bercy (`meteo_bercy.csv`, Open-Meteo, licence CC BY 4.0).
- **Simulé** : le nombre de vélos et la cible. Ce ne sont **pas** des données d'un
  opérateur de vélos. Le script `src/generer_donnees.py` les recrée à l'identique.

| Colonne                | Signification                                                                     |
| ---------------------- | --------------------------------------------------------------------------------- |
| `date_heure`         | date et heure du relevé (heure de Paris)                                         |
| `heure`              | 0 à 23                                                                           |
| `jour_semaine`       | `lundi` … `dimanche`                                                         |
| `vacances_scolaires` | 1 pendant les vacances de la Toussaint                                            |
| `jour_ferie`         | 1 le 1er et le 11 novembre                                                        |
| `meteo`              | `soleil`, `nuageux` ou `pluie` (vraie météo de l'heure)                   |
| `temperature`        | température de l'heure, en °C (Open-Meteo)                                      |
| `velos_dispo`        | vélos présents au moment du relevé (0 à 35)                                   |
| `evenement_arena`    | `aucun`, `concert` ou `spectacle` (de 18 h à 23 h les soirs d'événement) |
| `evenement_nom`      | nom de l'artiste ou du spectacle (vide sinon)                                     |
| `vide_dans_1h`       | **cible** : 1 si la station a été vide dans l'heure suivante              |

## Structure

```
data/raw/releves.csv       données (cible incluse)
data/raw/meteo_bercy.csv   vraie météo horaire à Bercy
params.yaml                paramètres
src/generer_donnees.py     recrée releves.csv (déjà fait)
src/prepare.py             encodage + découpage -> data/processed/
src/train.py               entraînement -> models/model.pkl
src/evaluate.py            évaluation -> metrics.json
src/predict.py             prédiction sur un CSV
src/check_data.py          vérifie le md5 des données
src/check_quality.py       vérifie les métriques contre les seuils
run.sh                     enchaîne toute la chaîne (arrêt à la première erreur)
.github/workflows/ci.yml   intégration continue (run.sh + pytest)
app/main.py                API FastAPI (/health, /predict)
tests/                     tests pytest (données, qualité, prédiction, API)
```

## Installation (Python 3.12 conseillé)

```bash
python -m venv .venv
source .venv/bin/activate          # Windows : .venv\Scripts\activate
pip install -r requirements.txt
```

Sur Mac, `md5sum` n'existe pas : `md5 -r fichier` donne la même empreinte.

## Utilisation (toujours depuis la racine du projet)

Toute la chaîne en une commande (vérifie les données, prépare, entraîne, évalue, contrôle le seuil de qualité) :

```bash
bash run.sh
pytest -v                          # à lancer APRÈS run.sh (les tests de qualité lisent metrics.json)
```

Étape par étape :

```bash
python src/prepare.py
python src/train.py
python src/evaluate.py
python src/predict.py data/raw/releves.csv
uvicorn app.main:app --port 8000   # puis http://127.0.0.1:8000/docs
```

Exemple : sortie de concert, un mardi soir de pluie, 3 vélos restants :

```bash
curl -X POST http://127.0.0.1:8000/predict -H "Content-Type: application/json" \
  -d '{"heure":22,"jour_semaine":"mardi","vacances_scolaires":0,"jour_ferie":0,"meteo":"pluie","temperature":9.5,"velos_dispo":3,"evenement_arena":"concert"}'
```

## Qualité : seuils, tests et CI

**Seuils** (`params.yaml`, section `quality`) : `min_roc_auc: 0.80` et `min_f1: 0.55`. `run.sh` appelle
`src/check_quality.py` en dernière étape : si une métrique est sous son seuil, le script quitte avec le code 1,
`run.sh` s'arrête (`set -e`) et la CI devient rouge.

Justification, à partir des résultats de la v1.0.0 (ROC AUC 0,8588 ; F1 0,5874), pour laquelle les seuils ont été fixés :

- **ROC AUC 0,80** : un classifieur au hasard donne 0,5, donc 0,80 exige un vrai pouvoir de discrimination.
  La marge d'environ 0,06 sous la valeur actuelle laisse passer de petits changements (autres versions de
  bibliothèques, autre réglage raisonnable) mais bloque une vraie dégradation.
- **F1 0,55** : seulement environ 20 % des relevés sont positifs (station vide dans l'heure). Un modèle qui
  répondrait toujours « vide » aurait un F1 d'environ 0,33. Le F1 est donc naturellement plus bas que le ROC AUC
  ici ; 0,55 reste nettement au-dessus de ce modèle naïf, avec une marge d'environ 0,04 sous la valeur actuelle.

**Tests** (`pytest`) :

- `tests/test_data.py` : md5 inchangé, colonnes attendues, 1344 lignes, pas de valeurs manquantes (hors
  `evenement_nom`), pas de doublon de date, valeurs catégorielles autorisées, bornes (`heure` 0-23,
  `velos_dispo` 0-35), deux classes présentes, nom d'événement cohérent avec `evenement_arena`.
- `tests/test_quality.py` : métriques au-dessus des seuils, et le script `check_quality.py` accepte un bon
  modèle et refuse (code 1) un modèle sous le seuil.
- `tests/test_predict.py` : encodage des relevés. `tests/test_api.py` : API.

**CI** (`.github/workflows/ci.yml`) : à chaque `push` et chaque pull request, GitHub Actions installe les
dépendances épinglées, lance `bash run.sh` puis `pytest -v`. Le badge en haut de ce README montre l'état de la
dernière exécution.

## API et Docker

Construire l'image et lancer le service (le modèle est entraîné pendant la construction, `run.sh` compris) :

```bash
docker compose up -d --build
docker compose ps
```

```
NAME             IMAGE            COMMAND                  SERVICE   STATUS                    PORTS
velocite-api-1   velocite:1.0.0   "uvicorn app.main:ap…"   api       Up 50 seconds (healthy)   0.0.0.0:8000->8000/tcp
```

Le healthcheck de `compose.yaml` appelle `/health` toutes les 10 s (avec Python, car l'image slim n'a pas `curl`).

```bash
curl http://localhost:8000/health
# {"status":"ok","version":"1.0.0"}

curl -X POST http://localhost:8000/predict -H "Content-Type: application/json" \
  -d '{"heure":22,"jour_semaine":"mardi","vacances_scolaires":0,"jour_ferie":0,"meteo":"pluie","temperature":9.5,"velos_dispo":3,"evenement_arena":"concert"}'
# {"risque":0.74,"vide_dans_1h":true}

curl -X POST http://localhost:8000/predict -H "Content-Type: application/json" \
  -d '{"heure":22,"jour_semaine":"mardi","vacances_scolaires":0,"jour_ferie":0,"meteo":"neige","temperature":9.5,"velos_dispo":3,"evenement_arena":"concert"}'
# 422 : {"detail":[{"type":"literal_error","loc":["body","meteo"],"msg":"Input should be 'soleil', 'nuageux' or 'pluie'",...}]}
```

Arrêter : `docker compose down`.

## Dépannage

| Message | Cause et solution |
| --- | --- |
| `Modèle absent` | l'API démarre sans modèle entraîné : lancer `bash run.sh` |
| `Modèle illisible ou incompatible` | `models/model.pkl` vient d'une autre version de scikit-learn : `pip install -r requirements.txt`, puis `bash run.sh` |
| `ERREUR : data/raw/releves.csv a changé` | revenir au fichier du dépôt (`git checkout data/raw/releves.csv`) ou le recréer avec `python src/generer_donnees.py` |
| `metrics.json absent` pendant `pytest` | lancer `bash run.sh` avant les tests |

## Versions

Chaque version a son étiquette Git, son image Docker et son entrée dans `CHANGELOG.md`. Le numéro est lu dans le fichier `VERSION` et renvoyé par `/health`.

| Version | Étiquette | Image              | Réglage          | Accuracy | F1     | ROC AUC |
| ------- | ---------- | ------------------ | ----------------- | -------- | ------ | ------- |
| 1.0.0   | `v1.0.0` | `velocite:1.0.0` | `max_depth: 8`  | 0.7807   | 0.5874 | 0.8588  |
| 1.1.0   | `v1.1.0` | `velocite:1.1.0` | `max_depth: 12` | 0.8141   | 0.6154 | 0.8526  |

Passage de la 1.1.0 à la 1.0.0 (retour arrière en quelques secondes, sans rien reconstruire) :

```bash
docker run --rm -d -p 8000:8000 --name velocite velocite:1.1.0
curl http://localhost:8000/health
# {"status":"ok","version":"1.1.0"}
docker stop velocite

docker run --rm -d -p 8000:8000 --name velocite velocite:1.0.0
curl http://localhost:8000/health
# {"status":"ok","version":"1.0.0"}
docker stop velocite
```

**La 1.1.0 est-elle meilleure ?** En partie : le F1 gagne 0,028 et l'accuracy 0,033, donc le modèle repère mieux les stations qui vont se vider ; le ROC AUC perd 0,006, donc le classement global des risques est très légèrement moins bon.

**On la garde ?** Oui : pour VéloCité, rater une station vide (pas de vélos pour les spectateurs en sortie de concert) coûte plus cher qu'une fausse alerte, et c'est ce que mesure le F1 ; la baisse du ROC AUC est faible et reste loin au-dessus du seuil de 0,80.

## Métriques et reproductibilité

Résultat de `bash run.sh` sur les données du dépôt (md5 `085c66ad831a5ad760de91d04b73a920`), version 1.1.0 (`max_depth: 12`) ; pour la 1.0.0, voir la section Versions :

| Métrique | Valeur | Seuil          |
| --------- | ------ | -------------- |
| ROC AUC   | 0,8526 | 0,80           |
| F1        | 0,6154 | 0,55           |
| Accuracy  | 0,8141 | (pas de seuil) |

Preuve qu'elles ne changent plus : deux exécutions successives de `bash run.sh` donnent exactement les mêmes
`metrics.json`. Cela vient des graines lues dans `params.yaml` (`prepare.seed`, `train.seed`), des versions
épinglées dans `requirements.txt` et de la vérification du md5 des données.

## Défauts trouvés

1. **Métriques différentes à chaque exécution (découpage des données).**
   Cause : `train_test_split` dans `src/prepare.py` n'a pas de `random_state`, et la graine `prepare.seed` de `params.yaml` n'est jamais lue.
   Correction : lire la graine dans `params.yaml` et la passer à `random_state`.
   **Statut : corrigé** (`prepare.seed` lu dans `src/prepare.py`).
2. **Métriques différentes à chaque exécution (modèle).**
   Cause : le `RandomForestClassifier` de `src/train.py` n'a pas de `random_state`, et `train.seed` n'est jamais lu.
   Correction : lire `train.seed` dans `params.yaml` et le passer à `random_state`.
   **Statut : corrigé** (`train.seed` lu dans `src/train.py`).
3. **Installation non reproductible.**
   Cause : `requirements.txt` ne fixe aucune version, donc `pip` installera d'autres versions dans six mois.
   Correction : épingler chaque dépendance avec `==` (versions issues de `pip freeze`).
   **Statut : corrigé** (versions épinglées dans `requirements.txt`).
4. **Données modifiables sans que personne le voie.**
   Cause : aucune empreinte des données n'est calculée ni vérifiée.
   Correction : calculer le md5 de `data/raw/releves.csv` (avec `hashlib.md5`) et le vérifier dans `run.sh`.
   **Statut : corrigé** (`src/check_data.py`, appelé en premier par `run.sh`).
5. **Un modèle moins bon peut être livré sans alerte.**
   Cause : `src/evaluate.py` écrit seulement `metrics.json`, sans le comparer à un seuil.
   Correction : mettre des seuils de ROC AUC et de F1 dans `params.yaml` ; `run.sh` s'arrête si le modèle est en dessous.
   **Statut : corrigé** (`quality` dans `params.yaml`, `src/check_quality.py`).
6. **L'API répond 500 pour `"meteo": "neige"`.**
   Cause : `meteo` est une chaîne libre dans `app/main.py`, et la valeur inconnue provoque une `KeyError` dans `preparer`.
   Correction : limiter les valeurs autorisées (`Literal`) pour la météo, le jour et l'événement ; l'API répond alors 422.
   **Statut : corrigé** (`Literal` dans `app/main.py` : 422 au lieu de 500).
7. **L'API accepte `"heure": 25`.**
   Cause : `heure` est un entier sans bornes (idem `velos_dispo`, `vacances_scolaires`, `jour_ferie`).
   Correction : ajouter des bornes avec `Field` (`heure` de 0 à 23, `velos_dispo` de 0 à 35, etc.) ; hors bornes, l'API répond 422.
   **Statut : corrigé** (`Field(ge=0, le=23)` : 422 ; idem vélos négatifs et champs inconnus).
8. **On ne sait pas quelle version du service répond.**
   Cause : `/health` ne renvoie que `{"status": "ok"}`.
   Correction : lire le fichier `VERSION` et l'ajouter à la réponse de `/health`.
   **Statut : corrigé** (fichier `VERSION`, renvoyé par `/health`).
9. **Risque d'incohérence entre l'entraînement et la prédiction.**
   Cause : les dictionnaires d'encodage sont écrits deux fois, dans `src/prepare.py` et `src/predict.py`.
   Correction : n'écrire l'encodage qu'à un seul endroit et le réutiliser des deux côtés.
   **Statut : corrigé** (`src/prepare.py` réutilise `preparer` de `src/predict.py`).
10. **L'API et les données ne sont pas vraiment testées.**
    Cause : les tests de `tests/test_api.py` sont en `skip`, et il n'y a aucun test sur les données ni sur le seuil de qualité.
    Correction : compléter les tests de l'API (cas valides et invalides) et ajouter des tests sur les données et le seuil.
    **Statut : corrigé** (tests des données, du seuil et de l'API).



## Bonus

- **Image non-root** : le `Dockerfile` crée un utilisateur `appuser` (`USER appuser`) après l'entraînement ; l'API ne tourne donc pas en root, ce qui limite les dégâts en cas de faille. Preuve : `docker compose exec api whoami` affiche `appuser`.
- **Dependabot** (`.github/dependabot.yml`) : chaque semaine, GitHub vérifie les dépendances de `requirements.txt` et les actions du workflow, et ouvre une pull request si une mise à jour existe ; la CI la teste avant qu'on décide de la fusionner.
- **ruff + pre-commit** : `ruff.toml` fixe les règles du linter ; `.pre-commit-config.yaml` lance ruff à chaque `git commit` (refusé s'il y a une erreur) et la CI a une étape « Lint (ruff) » avant les tests.
- **Publication GHCR** (`.github/workflows/publish.yml`) : à chaque étiquette `v*`, GitHub Actions construit l'image et la publie sur `ghcr.io/ngoda-boece/velocite:<version>` avec le jeton automatique `GITHUB_TOKEN` ; on peut alors faire `docker pull ghcr.io/ngoda-boece/velocite:1.1.0` sans le code.
