# VéloCité : la station de vélos de l'Accor Arena sera-t-elle vide dans l'heure ?

[![CI](https://github.com/Ngoda-Boece/velocite/actions/workflows/ci.yml/badge.svg)](https://github.com/Ngoda-Boece/velocite/actions/workflows/ci.yml)

TP maison du cours MLOps (aivancity, PGE3), **en binôme**. **Version de départ** : le prototype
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
app/main.py                API FastAPI (/health, /predict)
tests/                     tests pytest (test_api.py : squelette à compléter)
```

## Installation (Python 3.12 conseillé)

```bash
python -m venv .venv
source .venv/bin/activate          # Windows : .venv\Scripts\activate
pip install -r requirements.txt
```

Sur Mac, `md5sum` n'existe pas : `md5 -r fichier` donne la même empreinte.

## Utilisation (toujours depuis la racine du projet)

```bash
python src/prepare.py
python src/train.py
python src/evaluate.py
python src/predict.py data/raw/releves.csv
pytest                             # test_api.py : 2 tests « skipped » à compléter
uvicorn app.main:app --port 8000   # puis http://127.0.0.1:8000/docs
```

Exemple : sortie de concert, un mardi soir de pluie, 3 vélos restants :

```bash
curl -X POST http://127.0.0.1:8000/predict -H "Content-Type: application/json" \
  -d '{"heure":22,"jour_semaine":"mardi","vacances_scolaires":0,"jour_ferie":0,"meteo":"pluie","temperature":9.5,"velos_dispo":3,"evenement_arena":"concert"}'
```

## Défauts trouvés

1. **Métriques différentes à chaque exécution (découpage des données).**
   Cause : `train_test_split` dans `src/prepare.py` n'a pas de `random_state`, et la graine `prepare.seed` de `params.yaml` n'est jamais lue.
   Correction : lire la graine dans `params.yaml` et la passer à `random_state`.
2. **Métriques différentes à chaque exécution (modèle).**
   Cause : le `RandomForestClassifier` de `src/train.py` n'a pas de `random_state`, et `train.seed` n'est jamais lu.
   Correction : lire `train.seed` dans `params.yaml` et le passer à `random_state`.
3. **Installation non reproductible.**
   Cause : `requirements.txt` ne fixe aucune version, donc `pip` installera d'autres versions dans six mois.
   Correction : épingler chaque dépendance avec `==` (versions issues de `pip freeze`).
4. **Données modifiables sans que personne le voie.**
   Cause : aucune empreinte des données n'est calculée ni vérifiée.
   Correction : calculer le md5 de `data/raw/releves.csv` (avec `hashlib.md5`) et le vérifier dans `run.sh`.
5. **Un modèle moins bon peut être livré sans alerte.**
   Cause : `src/evaluate.py` écrit seulement `metrics.json`, sans le comparer à un seuil.
   Correction : mettre des seuils de ROC AUC et de F1 dans `params.yaml` ; `run.sh` s'arrête si le modèle est en dessous.
6. **L'API répond 500 pour `"meteo": "neige"`.**
   Cause : `meteo` est une chaîne libre dans `app/main.py`, et la valeur inconnue provoque une `KeyError` dans `preparer`.
   Correction : limiter les valeurs autorisées (`Literal`) pour la météo, le jour et l'événement ; l'API répond alors 422.
7. **L'API accepte `"heure": 25`.**
   Cause : `heure` est un entier sans bornes (idem `velos_dispo`, `vacances_scolaires`, `jour_ferie`).
   Correction : ajouter des bornes avec `Field` (`heure` de 0 à 23, `velos_dispo` de 0 à 35, etc.) ; hors bornes, l'API répond 422.
8. **On ne sait pas quelle version du service répond.**
   Cause : `/health` ne renvoie que `{"status": "ok"}`.
   Correction : lire le fichier `VERSION` et l'ajouter à la réponse de `/health`.
9. **Risque d'incohérence entre l'entraînement et la prédiction.**
   Cause : les dictionnaires d'encodage sont écrits deux fois, dans `src/prepare.py` et `src/predict.py`.
   Correction : n'écrire l'encodage qu'à un seul endroit et le réutiliser des deux côtés.
10. **L'API et les données ne sont pas vraiment testées.**
    Cause : les tests de `tests/test_api.py` sont en `skip`, et il n'y a aucun test sur les données ni sur le seuil de qualité.
    Correction : compléter les tests de l'API (cas valides et invalides) et ajouter des tests sur les données et le seuil.
