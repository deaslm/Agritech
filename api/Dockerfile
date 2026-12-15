# Image de départ (même version que celle de l'entraînement)
FROM python:3.12-slim

# Dossier de travail dans le conteneur : toutes les commandes suivantes s'y exécutent
WORKDIR /app

# On copie d'abord uniquement requirements.txt et on installe les dépendances :
# étape refaite que si requirements.txt change
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Puis on copie le reste : main.py et le dossier model/ (sauf ce qui est exclu par .dockerignore)
COPY . .

# Port sur lequel l'API écoute dans le conteneur
EXPOSE 8000

# Commande lancée au démarrage du conteneur
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]