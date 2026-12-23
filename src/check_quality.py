"""Compare metrics.json aux seuils de params.yaml.

Code de sortie 1 (donc arrêt de run.sh) si une métrique est sous son seuil.
"""
import json
import sys

import yaml

seuils = yaml.safe_load(open("params.yaml"))["quality"]
metrics = json.load(open("metrics.json"))

echecs = []
# « not >= » et non « < » : une métrique NaN doit aussi être refusée
if not metrics["roc_auc"] >= seuils["min_roc_auc"]:
    echecs.append(f"ROC AUC {metrics['roc_auc']} < seuil {seuils['min_roc_auc']}")
if not metrics["f1"] >= seuils["min_f1"]:
    echecs.append(f"F1 {metrics['f1']} < seuil {seuils['min_f1']}")

if echecs:
    sys.exit("ERREUR : modèle sous le seuil de qualité : " + " ; ".join(echecs))

print(f"Qualité OK : ROC AUC {metrics['roc_auc']} >= {seuils['min_roc_auc']}, "
      f"F1 {metrics['f1']} >= {seuils['min_f1']}")
