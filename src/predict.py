"""Prédit le risque « station vide dans l'heure » pour un fichier CSV de relevés.

Usage : python src/predict.py data/raw/releves.csv
"""
import os
import pickle
import sys
import warnings

import pandas as pd
from sklearn.exceptions import InconsistentVersionWarning

# Encodage : écrit ici seulement, et réutilisé par src/prepare.py (même codage à l'entraînement et en prédiction)
METEO = {"soleil": 0, "nuageux": 1, "pluie": 2}
JOURS = {"lundi": 0, "mardi": 1, "mercredi": 2, "jeudi": 3, "vendredi": 4,
         "samedi": 5, "dimanche": 6}
EVENEMENT = {"aucun": 0, "concert": 1, "spectacle": 2}


def preparer(df, colonnes_modele):
    """Encode un DataFrame de relevés comme à l'entraînement."""
    X = df.drop(columns=["date_heure", "evenement_nom", "vide_dans_1h"], errors="ignore").copy()
    manquantes = [c for c in colonnes_modele if c not in X.columns]
    if manquantes:
        raise ValueError(f"colonnes absentes : {', '.join(manquantes)}")
    for colonne, codes in (("meteo", METEO), ("jour_semaine", JOURS), ("evenement_arena", EVENEMENT)):
        inconnues = sorted({str(v) for v in X[colonne] if v not in codes})
        if inconnues:
            raise ValueError(f"valeurs inconnues dans « {colonne} » : {', '.join(inconnues)}")
        X[colonne] = [codes[v] for v in X[colonne]]
    return X[list(colonnes_modele)]


def charger_modele(chemin="models/model.pkl"):
    """Charge le modèle, ou s'arrête avec un message utile s'il manque ou vient d'un autre scikit-learn.

    Un modèle entraîné avec une autre version de scikit-learn peut se charger et donner des risques faux.
    """
    if not os.path.exists(chemin):
        raise RuntimeError(f"Modèle absent ({chemin}). Lancer « bash run.sh » depuis la racine du projet.")
    try:
        with open(chemin, "rb") as f, warnings.catch_warnings():
            warnings.simplefilter("error", InconsistentVersionWarning)
            model = pickle.load(f)
    except Exception as e:
        raise RuntimeError(f"Modèle illisible ou incompatible ({chemin}) : {e}. "
                           "Relancer « bash run.sh » avec les versions de requirements.txt.") from e
    if not hasattr(model, "predict_proba") or not hasattr(model, "feature_names_in_"):
        raise RuntimeError(f"{chemin} ne contient pas un modèle de VéloCité. Relancer « bash run.sh ».")
    return model


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit("Usage : python src/predict.py data/raw/releves.csv")
    try:
        model = charger_modele()
        df = pd.read_csv(sys.argv[1])
        X = preparer(df, model.feature_names_in_)
    except (OSError, ValueError, RuntimeError) as e:
        sys.exit(f"ERREUR : {e}")
    df["risque"] = model.predict_proba(X)[:, 1].round(3)
    print(df[["date_heure", "evenement_nom", "velos_dispo", "risque"]]
          .sort_values("risque", ascending=False).head(10).to_string(index=False))
