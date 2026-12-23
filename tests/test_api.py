"""Tests de l'API : SQUELETTE À COMPLÉTER (étape 4 du TP).

À lancer après l'entraînement : l'API charge models/model.pkl à son démarrage.
Lancer : pytest tests/test_api.py -v   (depuis la racine du projet)
"""
import json
import sys

import pytest

sys.path.insert(0, ".")          # pour que « from app.main import app » fonctionne

# Un relevé valide : sortie de concert, mardi soir de pluie, 3 vélos restants.
# Pour fabriquer un cas invalide : RELEVE | {"meteo": "neige"}
RELEVE = {"heure": 22, "jour_semaine": "mardi", "vacances_scolaires": 0, "jour_ferie": 0,
          "meteo": "pluie", "temperature": 9.5, "velos_dispo": 3,
          "evenement_arena": "concert"}


@pytest.fixture(scope="module")
def api():
    """Un faux client HTTP qui appelle l'API sans lancer uvicorn."""
    from fastapi.testclient import TestClient

    from app.main import app
    return TestClient(app)


def test_health(api):
    reponse = api.get("/health")
    assert reponse.status_code == 200
    assert reponse.json()["status"] == "ok"
    assert reponse.json()["version"] == open("VERSION").read().strip()


def test_predict(api):
    reponse = api.post("/predict", json=RELEVE)
    assert reponse.status_code == 200
    assert 0 <= reponse.json()["risque"] <= 1


def test_refuse_une_meteo_inconnue(api):
    reponse = api.post("/predict", json=RELEVE | {"meteo": "neige"})
    assert reponse.status_code == 422
    
@pytest.mark.parametrize("changement", [
    {"heure": 25},
    {"heure": -1},
    {"velos_dispo": -3},
    {"velos_dispo": 36},
    {"velos_dispo": 10**400},
    {"jour_semaine": "lundy"},
    {"evenement_arena": "match"},
    {"vacances_scolaires": 2},
    {"champ_inconnu": 1},
])
def test_refuse_les_entrees_invalides(api, changement):
    reponse = api.post("/predict", json=RELEVE | changement)
    assert reponse.status_code == 422


@pytest.mark.parametrize("valeur", ["NaN", "Infinity", "1e999"])
def test_temperature_non_finie_donne_422_et_non_500(valeur):
    from fastapi.testclient import TestClient

    from app.main import app
    corps = json.dumps(RELEVE).replace("9.5", valeur)
    reponse = TestClient(app, raise_server_exceptions=False).post(
        "/predict", content=corps, headers={"content-type": "application/json"})
    assert reponse.status_code == 422
