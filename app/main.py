"""API de prédiction VéloCité (version de départ)."""
import sys
import pandas as pd
from fastapi import FastAPI
from typing import Literal
from pydantic import BaseModel, ConfigDict, Field

sys.path.append("src")
from predict import charger_modele, preparer  # noqa: E402

app = FastAPI(title="VéloCité - station Accor Arena vide dans l'heure")
model = charger_modele("models/model.pkl")
VERSION = open("VERSION").read().strip()


class Releve(BaseModel):
    model_config = ConfigDict(extra="forbid")
    heure: int = Field(ge=0, le=23)
    jour_semaine: Literal["lundi", "mardi", "mercredi", "jeudi", "vendredi", "samedi", "dimanche"]
    vacances_scolaires: Literal[0, 1]
    jour_ferie: Literal[0, 1]
    meteo: Literal["soleil", "nuageux", "pluie"]
    temperature: float = Field(ge=-30, le=50)
    velos_dispo: int = Field(ge=0)
    evenement_arena: Literal["aucun", "concert", "spectacle"]


@app.get("/health")
def health():
    return {"status": "ok", "version": VERSION}


@app.post("/predict")
def predict(releve: Releve):
    X = preparer(pd.DataFrame([releve.model_dump()]), model.feature_names_in_)
    risque = float(model.predict_proba(X)[0, 1])
    return {"risque": round(risque, 3), "vide_dans_1h": risque >= 0.5}
