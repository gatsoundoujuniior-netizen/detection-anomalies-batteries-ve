"""Chemins et paramètres utilisés par le modèle 3 et le suivi MLflow.

Sous-ensemble de la configuration du projet d'équipe (mêmes valeurs) :
https://github.com/AMij0101982872/DETECTION-ANOMALIE-BATTERIE/blob/main/src/config.py
"""
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT_DIR / "data"
PROCESSED_DIR = DATA_DIR / "processed"
FIGURES_DIR = ROOT_DIR / "figures"

# Une ligne par session de charge (22 colonnes), produite par le pipeline de l'équipe
SESSIONS_PARQUET = PROCESSED_DIR / "sessions_features.parquet"

# Seuils (décision d'équipe « option D »)
TEMP_ALERTE = 45                 # °C : surchauffe, alerte (99e centile des sessions)
TEMP_CRITIQUE = 48               # °C : surchauffe, critique
ECART_TENSION_ALERTE = 0.060     # V : cellule, alerte (60 mV, rupture de la distribution)
ECART_TENSION_MAX = 0.1          # V : cellule, critique (100 mV)

# Évaluation : 16 véhicules d'entraînement, 4 véhicules de test jamais vus
TEST_VEHICLES = [17, 18, 19, 20]
RANDOM_STATE = 42
