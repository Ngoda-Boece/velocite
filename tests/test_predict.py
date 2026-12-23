import pickle
import subprocess
import sys

import pandas as pd
import pytest

sys.path.append("src")
from predict import charger_modele, preparer  # noqa: E402

RELEVE = {"heure": 21, "jour_semaine": "mardi", "vacances_scolaires": 1, "jour_ferie": 0, "meteo": "pluie",
          "temperature": 9.5, "velos_dispo": 3, "evenement_arena": "concert"}


def test_preparer_encode_meteo_jour_evenement():
    df = pd.DataFrame([{"date_heure": "2026-10-20 21:00", "heure": 21, "jour_semaine": "mardi",
                        "vacances_scolaires": 1, "jour_ferie": 0, "meteo": "pluie",
                        "temperature": 9.5, "velos_dispo": 3, "evenement_arena": "concert",
                        "evenement_nom": "Bigflo & Oli"}])
    colonnes = ["heure", "jour_semaine", "vacances_scolaires", "jour_ferie", "meteo",
                "temperature", "velos_dispo", "evenement_arena"]
    X = preparer(df, colonnes)
    assert list(X.columns) == colonnes
    assert X.loc[0, "meteo"] == 2
    assert X.loc[0, "jour_semaine"] == 1
    assert X.loc[0, "evenement_arena"] == 1


def test_preparer_nomme_la_valeur_inconnue_et_la_colonne_absente():
    with pytest.raises(ValueError, match="meteo.*neige"):
        preparer(pd.DataFrame([RELEVE | {"meteo": "neige"}]), list(RELEVE))
    with pytest.raises(ValueError, match="velos_dispo"):
        preparer(pd.DataFrame([RELEVE]).drop(columns="velos_dispo"), list(RELEVE))


def test_modele_absent_ou_abime_donne_un_message_utile(tmp_path):
    with pytest.raises(RuntimeError, match="run.sh"):
        charger_modele(str(tmp_path / "absent.pkl"))
    abime = tmp_path / "abime.pkl"
    abime.write_bytes(b"pas un modele")
    with pytest.raises(RuntimeError, match="run.sh"):
        charger_modele(str(abime))


def test_modele_d_une_autre_version_de_scikit_learn_refuse(tmp_path, monkeypatch):
    import sklearn.base
    from sklearn.tree import DecisionTreeClassifier
    chemin = tmp_path / "ancien.pkl"
    monkeypatch.setattr(sklearn.base, "__version__", "0.0.1")
    chemin.write_bytes(pickle.dumps(DecisionTreeClassifier().fit([[0], [1]], [0, 1])))
    monkeypatch.undo()
    with pytest.raises(RuntimeError, match="incompatible"):
        charger_modele(str(chemin))


def test_predict_sans_fichier_affiche_l_usage():
    resultat = subprocess.run([sys.executable, "src/predict.py"], capture_output=True, text=True)
    assert resultat.returncode == 1 and "Usage" in resultat.stderr
