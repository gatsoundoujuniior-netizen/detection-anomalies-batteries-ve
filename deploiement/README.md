# Déploiement

[`Dockerfile`](Dockerfile) : l'image du tableau de bord de supervision du projet d'équipe, que j'ai écrite. Elle se construit **dans le [dépôt de l'équipe](https://github.com/AMij0101982872/DETECTION-ANOMALIE-BATTERIE)**, qui contient le tableau de bord Streamlit (`dashboard/`). Sa CI la construit automatiquement à chaque push, une fois les tests passés.

Choix principaux :
- base `python:3.11-slim`, avec `libgomp1` pour scikit-learn et XGBoost ;
- exécution sous un **utilisateur non administrateur** ;
- **vérification de santé** (`HEALTHCHECK`) sur l'endpoint de Streamlit ;
- **données montées en volume**, jamais copiées dans l'image : elles sont lourdes, se régénèrent avec le pipeline et restent hors de l'image publiée.

```bash
# depuis le dépôt de l'équipe, après python main.py
docker build -t batterie-dashboard .
docker run -p 8501:8501 -v "$(pwd)/data:/app/data" batterie-dashboard   # http://localhost:8501
```
