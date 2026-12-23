
# Changelog

## [Non publié]

### Corrigé

- API : `temperature: NaN` et un nombre de vélos énorme renvoyaient 500 ; ils renvoient 422, comme plus de 35 vélos.
- Modèle absent, abîmé ou d'une autre version de scikit-learn : arrêt avec un message qui dit quoi faire.
- `src/generer_donnees.py` recrée le même fichier sous Windows (fins de ligne).
- Encodage écrit à un seul endroit ; `src/prepare.py` lit le fichier dont l'empreinte est vérifiée.



## [1.1.0] - 2026-12-06

### Modifié

- `max_depth` du modèle : 8 → 12 (seul réglage changé).

### Métriques (avant 1.0.0 → après 1.1.0)

| Métrique | 1.0.0  | 1.1.0  | Écart   |
| --------- | ------ | ------ | -------- |
| Accuracy  | 0.7807 | 0.8141 | +0.0334  |
| F1        | 0.5874 | 0.6154 | +0.0280  |
| ROC AUC   | 0.8588 | 0.8526 | −0.0062 |

## [1.0.0] - 2026-12-06

### Ajouté

- Vérification md5 des données (`src/check_data.py`) et `run.sh` qui enchaîne la chaîne.
- Validation des entrées de l'API : valeurs inconnues, heure hors 0-23, vélos négatifs et champs inconnus renvoient 422.
- `/health` renvoie la version lue dans le fichier `VERSION`.
- Tests de l'API (`tests/test_api.py`).
- `Dockerfile` (python:3.12-slim) et `compose.yaml` avec healthcheck.
- Seuils de qualité dans `params.yaml` (ROC AUC ≥ 0.80, F1 ≥ 0.55) : `run.sh` s'arrête si le modèle est en dessous (`src/check_quality.py`).
- Tests des données (`tests/test_data.py`) et de la porte de qualité (`tests/test_quality.py`).
- CI GitHub Actions (`run.sh` + `pytest` à chaque push et pull request) et badge dans le README.

### Corrigé

- Graines fixées (découpage et modèle) : métriques reproductibles.
- Versions des dépendances épinglées avec `==`.
- `.gitattributes` : le md5 du CSV reste identique sous Windows.

### Métriques

- accuracy 0.7807, F1 0.5874, ROC AUC 0.8588 (`n_estimators=200`, `max_depth=8`).
