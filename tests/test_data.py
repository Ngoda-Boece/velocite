"""Tests des données brutes (data/raw/releves.csv). À lancer depuis la racine du projet."""
import hashlib
import os
import shutil
import subprocess
import sys

import pandas as pd
import pytest
import yaml

PARAMS = yaml.safe_load(open("params.yaml"))
COLONNES = ["date_heure", "heure", "jour_semaine", "vacances_scolaires", "jour_ferie", "meteo",
            "temperature", "velos_dispo", "evenement_arena", "evenement_nom", "vide_dans_1h"]


@pytest.fixture(scope="module")
def df():
    return pd.read_csv(PARAMS["data"]["path"])


def test_empreinte_md5_inchangee():
    with open(PARAMS["data"]["path"], "rb") as f:
        assert hashlib.md5(f.read()).hexdigest() == PARAMS["data"]["md5"]


def test_le_generateur_recree_le_meme_fichier(tmp_path):
    """Lancé dans une copie : le script écrit dans data/raw/."""
    (tmp_path / "data/raw").mkdir(parents=True)
    shutil.copy("data/raw/meteo_bercy.csv", tmp_path / "data/raw")
    subprocess.run([sys.executable, os.path.abspath("src/generer_donnees.py")], cwd=tmp_path, check=True, capture_output=True)
    with open(tmp_path / "data/raw/releves.csv", "rb") as f:
        assert hashlib.md5(f.read()).hexdigest() == PARAMS["data"]["md5"]


def test_colonnes_attendues(df):
    assert list(df.columns) == COLONNES


def test_nombre_de_lignes(df):
    assert len(df) == 1344  # un relevé par heure, 1er octobre au 25 novembre 2026


def test_pas_de_valeurs_manquantes_hors_nom_evenement(df):
    assert df.drop(columns=["evenement_nom"]).isna().sum().sum() == 0


def test_pas_de_doublon_de_date(df):
    assert not df["date_heure"].duplicated().any()


@pytest.mark.parametrize("colonne, autorisees", [
    ("meteo", {"soleil", "nuageux", "pluie"}),
    ("evenement_arena", {"aucun", "concert", "spectacle"}),
    ("jour_semaine", {"lundi", "mardi", "mercredi", "jeudi", "vendredi", "samedi", "dimanche"}),
    ("vacances_scolaires", {0, 1}),
    ("jour_ferie", {0, 1}),
    ("vide_dans_1h", {0, 1}),
])
def test_valeurs_autorisees(df, colonne, autorisees):
    assert set(df[colonne].unique()) <= autorisees


@pytest.mark.parametrize("colonne, mini, maxi", [
    ("heure", 0, 23),
    ("velos_dispo", 0, 35),
    ("temperature", -20, 45),
])
def test_bornes(df, colonne, mini, maxi):
    assert df[colonne].between(mini, maxi).all()


def test_les_deux_classes_sont_presentes(df):
    # Sans exemples positifs, impossible d'entraîner ni de calculer ROC AUC / F1.
    assert 0.05 < df["vide_dans_1h"].mean() < 0.95


def test_nom_evenement_coherent(df):
    sans_evenement = df["evenement_arena"] == "aucun"
    assert df.loc[sans_evenement, "evenement_nom"].isna().all()
    assert df.loc[~sans_evenement, "evenement_nom"].notna().all()
