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

## Lancer le projet

**Prérequis :** Python 3.12, Git, Docker Desktop (ouvert).

```bash
# 1. Récupérer le projet et installer les dépendances  
git clone https://github.com/deaslm/Agritech.git  
cd Agritech  
python -m venv .venv  
source .venv/Scripts/activate      # Windows (Git Bash) ; sous Linux/macOS : source .venv/bin/activate  
pip install -r requirements.txt  

# 2. Lancer les tests  
pytest -v  

# 3. Lancer l'API (dans Docker)  
docker build -t agritech-api ./api  
docker run --rm -p 8000:8000 agritech-api      # documentation : http://127.0.0.1:8000/docs  

# 4. Lancer l'interface  
streamlit run app/app.py                       # http://localhost:8501  
```

L'API et l'interface fonctionnent directement : le modèle entraîné est inclus dans `api/model/`. L'image de l'API est aussi disponible sans le code : `docker pull ghcr.io/deaslm/agritech-api:latest`

## Réentraîner le modèle

Les données ne sont pas versionnées en raison de leur taille. Pour réexécuter les notebooks :

1. Télécharger les deux jeux de données : *Agriculture Crop Yield* et *Crop Yield Prediction Dataset*.  
2. Placer leurs fichiers CSV dans `data/raw/` : `crop_yield.csv`, `yield_df.csv`, `yield.csv`, `rainfall.csv`, `pesticides.csv`, `temp.csv`.  
3. Exécuter dans l'ordre `notebooks/01_preparation_donnees.ipynb` (crée `data/processed/crop_yield_final.csv`), puis `notebooks/02_modelisation.ipynb` (entraîne le modèle, enregistre les expériences MLflow et exporte le modèle dans `api/model/`).  

## Suivi des expériences (MLflow)

Les expériences (modèles testés, réglages, métriques) sont enregistrées avec MLflow dans le notebook `02_modelisation.ipynb`.

```bash
# Depuis la racine du projet
mlflow ui --backend-store-uri sqlite:///mlflow.db     # puis ouvrir http://127.0.0.1:5000
```

Le suivi MLflow est stocké localement et n'est pas versionné : la commande ci-dessus affiche les expériences après avoir exécuté les notebooks 01 et 02, qui créent `mlflow.db` à la racine du projet. Les captures de l'interface MLflow sont disponibles dans `rapports/mlflow_screenshots/`.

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