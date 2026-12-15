# Agritech Answers – Prédiction du rendement agricole

[![CI/CD Agritech](https://github.com/deaslm/Agritech/actions/workflows/ci-cd.yml/badge.svg)](https://github.com/deaslm/Agritech/actions/workflows/ci-cd.yml)

Application d'aide à la décision pour les agriculteurs :
- **Prédiction** : estimer le rendement (t/ha) d'une culture selon les conditions de la parcelle ;
- **Recommandation** : classer les cultures par rendement prédit, ou par revenu estimé si l'agriculteur indique ses prix de vente.

## Architecture

Dossier : Contenu 

`notebooks/` : Préparation des données (01) et modélisation avec suivi MLflow (02)   
`api/` : API FastAPI (`main.py`), modèle entraîné, `Dockerfile`   
`app/` : Interface Streamlit (`app.py`)  
`tests/` : Tests unitaires de l'API  
`rapports/` : Captures MLflow, de l'interface et du pipeline   
`.github/workflows/` : Pipeline CI/CD   

## Lancer le projet en local

```bash
# 1. Installer les dépendances
python -m venv .venv
source .venv/Scripts/activate      # Windows (Git Bash)
pip install -r requirements.txt

# 2. Lancer l'API (dans Docker)
docker build -t agritech-api ./api
docker run --rm -p 8000:8000 agritech-api      # documentation : http://127.0.0.1:8000/docs

# 3. Lancer l'interface (dans un second terminal)
streamlit run app/app.py                       # http://localhost:8501
```

L'image de l'API est aussi disponible directement : `docker pull ghcr.io/deaslm/agritech-api:latest`

## Pipeline CI/CD

Le pipeline est défini dans `.github/workflows/ci-cd.yml` et exécuté par **GitHub Actions**.

### Déclencheurs (triggers)

Événement / Jobs exécutés 

`push` sur `main` / test -> build -> deploy   
`pull_request` vers `main` / test -> build (pas de déploiement : le code n'est pas encore validé)   
`workflow_dispatch` / Lancement manuel depuis l'onglet Actions   

### Étapes

Job / Rôle 

**test** / Vérifier le code : 7 tests unitaires de l'API (`pytest`) et vérification de la syntaxe de l'interface   
**build** / Construire et vérifier l'image : Construction de l'image Docker, puis **test d'intégration** : le conteneur est lancé et les trois endpoints (`/`, `/predict`, `/recommend`) sont interrogés   
**deploy** / Publier l'image : Publication sur le registre GitHub (`ghcr.io/deaslm/agritech-api`), avec deux étiquettes : `latest` et l'identifiant du commit  

Chaque job ne démarre que si le précédent a réussi.

### Sécurité et notifications

- **Aucun secret dans le code** : la connexion au registre utilise un jeton temporaire fourni automatiquement par GitHub (`GITHUB_TOKEN`).  
- **Notifications** : le badge passe au rouge.


## Résultats du modèle

Métrique (jeu de test) : Valeur 

R² : 0,94   
MAE : 0,26 t/ha   
RMSE : 0,34 t/ha  

Le modèle a été entraîné sur des pluviométries de 100 à 1 000 mm et des températures de 15 à 40 °C. L'interface limite ses curseurs à ces plages tandis que l'API, plus générale, ne refuse que les valeurs aberrantes.