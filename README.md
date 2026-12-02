# Détection d'anomalies de batteries de véhicules électriques, sans aucune étiquette de panne

Un détecteur **non supervisé** des charges anormales (surchauffe, cellule qui décroche), construit sur **16 millions de mesures réelles** de 20 voitures électriques BAIC EU500 (2019-2021), puis **industrialisé** : suivi des expériences et registre des modèles avec MLflow, tests automatiques, intégration continue et image Docker.

[![Tests](https://github.com/gatsoundoujuniior-netizen/detection-anomalies-batteries-ve/actions/workflows/tests.yml/badge.svg)](https://github.com/gatsoundoujuniior-netizen/detection-anomalies-batteries-ve/actions/workflows/tests.yml)
![Python](https://img.shields.io/badge/Python_3.12-3776AB?style=flat&logo=python&logoColor=white)
![scikit-learn](https://img.shields.io/badge/scikit--learn-F7931E?style=flat&logo=scikitlearn&logoColor=white)
![MLflow](https://img.shields.io/badge/MLflow-0194E2?style=flat&logo=mlflow&logoColor=white)
![Docker](https://img.shields.io/badge/Docker-2496ED?style=flat&logo=docker&logoColor=white)
![GitHub Actions](https://img.shields.io/badge/GitHub_Actions-2088FF?style=flat&logo=githubactions&logoColor=white)

## Le problème

Les données du système de gestion de batterie ne contiennent **aucune panne étiquetée** : impossible d'entraîner un classifieur classique. Le modèle doit repérer seul les charges qui **ne ressemblent pas aux autres**, y compris sous les seuils fixes, et son évaluation doit se faire sans connaître la réponse.

## Résultats

Mesurés sur les **4 véhicules de test**, jamais vus pendant l'entraînement :

| Mesure | Isolation Forest | Seuils fixes (45 °C, 60 mV) | Ce que ça veut dire |
|---|---|---|---|
| Surchauffe discrète (**+6 °C**) | **75 %** détectées | 23 % | Une charge à 36 °C qui monte à 42 °C : sous le seuil, mais anormale |
| Cellule qui décroche (**+30 mV**) | **93 %** détectées | 93 % | Avant la taille de la vraie dégradation observée (+34 mV) |
| Anomalie combinée (**+4 °C et +20 mV**) | **83 %** détectées | 63 % | Deux petites dérives ensemble : le point fort d'un détecteur multivarié |
| Fausses alarmes | **1,5 %** des charges normales | — | Environ 90 charges sur 6 000 |
| **Contrôle sur une vraie dégradation** | **véhicule 9 classé 1ᵉʳ / 20** | — | Taux d'alertes multiplié par 21 entre 2019-2020 et 2021, 91 % des alertes expliquées par la cellule |

![Sensibilité du modèle selon la taille de l'anomalie](figures/if_sensibilite.png)

*Rappel = part des anomalies injectées que le modèle retrouve. Les mesures ont été refaites après une correction des sessions par l'équipe (30 855 charges au lieu de 31 035) : écart maximal de 1,7 point, le véhicule 9 reste 1ᵉʳ.*

## Ce que j'ai construit

```
16 M de mesures BMS ──► 30 855 sessions de charge (pipeline de l'équipe)
                                   │
              temp_max · vitesse d'échauffement · écart de tension max
                                   │
   imputation (médiane) ──► écrêtage bas à la médiane ──► normalisation ──► Isolation Forest
                                   │                                         (300 arbres)
                    score de bizarrerie par session
                                   │
         vote = 1 si parmi les 2 % les plus atypiques  +  raison (cellule / température / montée rapide)
                                   │
        votes_isolation_forest.parquet ──► fusion par vote des 4 détecteurs de l'équipe ──► tableau de bord
```

**Le modèle** ([`src/models/isolation_forest.py`](src/models/isolation_forest.py)) : un *Isolation Forest unilatéral*. Une étape `EcretageBas`, écrite pour ce projet, remplace toute valeur inférieure à la médiane d'entraînement par la médiane : seules les déviations **vers le haut**, les seules dangereuses, peuvent déclencher une alerte. Chaque vote est accompagné de sa **raison** (z-score robuste), pour le tableau de bord.

**L'industrialisation (MLOps)** :
- [`src/mlops.py`](src/mlops.py) : `log_run`, la fonction de suivi MLflow **utilisée par toute l'équipe** (paramètres, métriques, figures, modèle, inscription au registre). Les modèles sont sauvegardés au format *skops* plutôt que pickle, avec une liste explicite de types autorisés ;
- [`src/registry.py`](src/registry.py) : inscrit au **Model Registry** les modèles finaux de l'équipe **avec leur seuil de vote** (un modèle seul ne suffit pas pour décider), sans modifier le code des autres membres ;
- [`tests/`](tests/) : 13 tests sur des données synthétiques (écrêtage, sessions non évaluables, contrat du fichier de votes, rechargement à l'identique depuis le registre). Ils tournent dans GitHub Actions sans aucune donnée locale ;
- [`deploiement/Dockerfile`](deploiement/Dockerfile) : l'image du tableau de bord Streamlit du projet (Python 3.11 slim, utilisateur non administrateur, vérification de santé, données montées en volume), construite par la CI de l'équipe après les tests.

## La démarche

Chaque étape suit le même déroulé : **objectif → principe de data science → au moins trois hypothèses écrites avant d'exécuter → vérification → correction si l'hypothèse est réfutée**. 51 hypothèses au total, dont 14 réfutées ; plusieurs réfutations ont changé le modèle. Le détail est dans le [journal](JOURNAL_PROJET.md) et le [notebook 04](notebooks/04_modele3_isolation_forest.ipynb).

1. **Exploration** : les données sont propres, mais une feature de vitesse produit des artefacts sur les charges de moins de 5 minutes. Le véhicule 9 montre une **dégradation progressive** de sa cellule, visible surtout batterie presque vide.
2. **Choix des variables** : avec les 10 variables disponibles, la détection tombe à **7 %**, contre **88 %** avec 3 variables. L'Isolation Forest tire au hasard la variable de chaque coupure : les variables inutiles diluent le signal.
3. **Un biais dans mon propre banc d'essai** : la fausse panne « cellule » ne modifiait qu'une variable, ce qui pénalisait une configuration (55 % de détection). Calibrée sur la vraie dégradation du véhicule 9, elle donne **99 %** à cette même configuration.
4. **Sensibilité** : le modèle bat nettement les seuils sur la surchauffe, mais **pas sur une anomalie cellule seule**. Mesure de la « coupure effective » du modèle (73 mV contre un seuil à 60 mV) : sur une variable seule, une règle bien placée est imbattable. C'est la raison d'être de la fusion par vote.
5. **Contrôle métier** : **38 % des alertes** venaient de valeurs anormalement **basses** (batterie très bien équilibrée, charge par grand froid), donc sans danger. L'écrêtage unilatéral les supprime et **améliore tous les rappels** (jusqu'à +12 points), à fausses alarmes égales.
6. **Passage en production** : le code de `src/` reproduit le notebook à **100 %** des votes ; le modèle rechargé depuis le registre MLflow donne **exactement** les mêmes scores.
7. **Registre de l'équipe** ([notebook 05](notebooks/05_mlops_registry.ipynb)) : les résultats d'un coéquipier sont reproduits à 0,002 près avant l'inscription de ses 3 modèles ; le registre contient les **4 modèles finaux** du projet.

**Les règles suivies tout au long :**
- séparation entraînement / test **par véhicule** (pas de fuite entre charges d'un même véhicule) ;
- tout critère de décision est **fixé avant** de voir le résultat ; une hypothèse ratée de peu reste réfutée ;
- chaque comparaison se fait **sur les mêmes charges**, et toujours face à une référence simple (les seuils).

## Limites et suite

- **Anomalies simulées** : elles montrent ce que le modèle sait détecter, pas ce qu'il détecte sur de vraies pannes. D'où les deux contrôles réels : la dégradation du véhicule 9, et la validation de l'indicateur cellule sur 55 vraies pannes publiées (travail de l'équipe).
- **Un véhicule « différent de naissance »** (écart de tension haut mais stable) est plus souvent signalé, car chaque charge est comparée à toute la flotte. *Piste :* comparer chaque véhicule à son propre historique.
- **Une anomalie qui ne toucherait que le courant ou la durée** n'est pas vue : ce raisonnement « compte tenu du contexte » est confié au modèle de régression de l'équipe.
- **En cours dans le projet :** surveillance de la dérive des données avec Evidently (2019-2020 contre 2021).

## Contexte

Ce dépôt rassemble **ma partie** du projet d'ingénierie (PIC, 5ᵉ année Big Data & IA, HESTIM, 2026-2027) : *Détection intelligente d'anomalies des batteries de véhicules électriques*, réalisé en équipe de quatre ([dépôt de l'équipe](https://github.com/AMij0101982872/DETECTION-ANOMALIE-BATTERIE)). Mon rôle : le modèle non supervisé (modèle 3) et toute la partie MLOps (MLflow, Model Registry, tests, intégration continue, Docker). Les autres membres ont réalisé les données et les sessions, l'analyse exploratoire, la fusion par vote et le tableau de bord, et les modèles supervisés.

**Données :** *Battery Charging Data of On-Road Electric Vehicles* (Deng et al., *Applied Energy*, 2023). Elles ne sont pas incluses dans ce dépôt.

## Reproduire

Les sessions de charge sont produites par le pipeline de l'équipe :

```bash
git clone https://github.com/AMij0101982872/DETECTION-ANOMALIE-BATTERIE.git   # avec git lfs install
cd DETECTION-ANOMALIE-BATTERIE && pip install -r requirements.txt && python main.py
# copier data/processed/sessions_features.parquet dans data/processed/ de ce dépôt
```

Puis, dans ce dépôt :

```bash
pip install -r requirements.txt
python -m pytest                                  # 13 tests, aucune donnée nécessaire
python -m src.models.isolation_forest             # entraîne, écrit les votes, enregistre dans MLflow
mlflow ui --backend-store-uri sqlite:///mlflow.db # http://127.0.0.1:5000
```

Le [notebook 05](notebooks/05_mlops_registry.ipynb) relance aussi les modèles d'un coéquipier : il s'exécute dans le dépôt de l'équipe, et il est présenté ici avec ses résultats.

## Pour aller plus loin

- [`JOURNAL_PROJET.md`](JOURNAL_PROJET.md) : chaque étape, les hypothèses, ce qui a été confirmé ou réfuté, et ce que ça a changé ;
- [`notebooks/04_modele3_isolation_forest.ipynb`](notebooks/04_modele3_isolation_forest.ipynb) : toute la démarche du modèle, exécutée, avec ses figures ;
- [`notebooks/05_mlops_registry.ipynb`](notebooks/05_mlops_registry.ipynb) : le registre des modèles de l'équipe.
