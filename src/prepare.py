"""Prépare les données : encodage, découpage entraînement / test."""
import os

import pandas as pd
import yaml
from sklearn.model_selection import train_test_split

from predict import preparer

config = yaml.safe_load(open("params.yaml", encoding="utf-8"))
params = config["prepare"]

df = pd.read_csv(config["data"]["path"])  # le fichier vérifié par src/check_data.py, pas un autre
df = df.drop(columns=["date_heure", "evenement_nom"])

# Même encodage que l'API : il n'est écrit que dans src/predict.py
cible = "vide_dans_1h"
X = preparer(df, [c for c in df.columns if c != cible])
df = X.assign(**{cible: df[cible]})

train, test = train_test_split(df, test_size=params["test_size"], stratify=df["vide_dans_1h"], random_state=params["seed"])

os.makedirs("data/processed", exist_ok=True)
train.to_csv("data/processed/train.csv", index=False)
test.to_csv("data/processed/test.csv", index=False)
print("train :", train.shape, "test :", test.shape)
