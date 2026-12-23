"""Tests du seuil de qualité. À lancer après `bash run.sh` (qui écrit metrics.json)."""
import json
import os
import subprocess
import sys

import pytest
import yaml

SEUILS = yaml.safe_load(open("params.yaml"))["quality"]
SCRIPT = os.path.abspath("src/check_quality.py")


@pytest.fixture(scope="module")
def metrics():
    assert os.path.exists("metrics.json"), "metrics.json absent : lancer d'abord `bash run.sh`"
    return json.load(open("metrics.json"))


def test_seuils_plausibles():
    assert 0.5 < SEUILS["min_roc_auc"] < 1
    assert 0 < SEUILS["min_f1"] < 1


def test_roc_auc_au_dessus_du_seuil(metrics):
    assert metrics["roc_auc"] >= SEUILS["min_roc_auc"]


def test_f1_au_dessus_du_seuil(metrics):
    assert metrics["f1"] >= SEUILS["min_f1"]


def _lancer_check(tmp_path, metrics):
    """Lance check_quality.py dans un dossier temporaire avec de fausses métriques."""
    (tmp_path / "params.yaml").write_text(yaml.dump({"quality": SEUILS}))
    (tmp_path / "metrics.json").write_text(json.dumps(metrics))
    return subprocess.run([sys.executable, SCRIPT], cwd=tmp_path, capture_output=True, text=True)


def test_le_script_accepte_un_bon_modele(tmp_path):
    resultat = _lancer_check(tmp_path, {"roc_auc": 0.95, "f1": 0.90})
    assert resultat.returncode == 0


@pytest.mark.parametrize("mauvaises", [
    {"roc_auc": 0.60, "f1": 0.90},
    {"roc_auc": 0.95, "f1": 0.20},
    {"roc_auc": float("nan"), "f1": 0.90},
])
def test_le_script_refuse_un_modele_sous_le_seuil(tmp_path, mauvaises):
    resultat = _lancer_check(tmp_path, mauvaises)
    assert resultat.returncode == 1
    assert "seuil" in resultat.stderr
