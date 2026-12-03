"""Vérifie que les données n'ont pas changé (empreinte md5)."""
import hashlib
import sys

import yaml

params = yaml.safe_load(open("params.yaml"))["data"]

with open(params["path"], "rb") as f:
    empreinte = hashlib.md5(f.read()).hexdigest()

if empreinte != params["md5"]:
    sys.exit(f"ERREUR : {params['path']} a changé (md5 {empreinte}, attendu {params['md5']})")

print("Données vérifiées :", empreinte)