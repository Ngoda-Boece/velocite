
# Changelog

## [1.0.0] - 2026-12-06

### Ajouté

- Vérification md5 des données (`src/check_data.py`) et `run.sh` qui enchaîne la chaîne.
- Validation des entrées de l'API : valeurs inconnues, heure hors 0-23, vélos négatifs et champs inconnus renvoient 422.
- `/health` renvoie la version lue dans le fichier `VERSION`.
- Tests de l'API (`tests/test_api.py`).
- `Dockerfile` (python:3.12-slim) et `compose.yaml` avec healthcheck.

### Corrigé

- Graines fixées (découpage et modèle) : métriques reproductibles.
- Versions des dépendances épinglées avec `==`.
- `.gitattributes` : le md5 du CSV reste identique sous Windows.

### Métriques

- accuracy 0.7807, F1 0.5874, ROC AUC 0.8588 (`n_estimators=200`, `max_depth=8`).
