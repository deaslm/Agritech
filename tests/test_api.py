"""Tests unitaires de l'API : endpoints, validation des données et logique de recommandation."""
from fastapi.testclient import TestClient

from api.main import app

client = TestClient(app)   # simule des requêtes vers l'API, sans lancer de serveur

# Parcelle de référence, réutilisée dans plusieurs tests
PARCELLE = {"rainfall_mm": 600, "temperature_celsius": 25, "fertilizer_used": True, "irrigation_used": False}


# ---------- Endpoint d'accueil ----------
def test_accueil_liste_les_cultures():
    reponse = client.get("/")
    assert reponse.status_code == 200
    assert set(reponse.json()["cultures"]) == {"Maize", "Rice", "Soybean", "Wheat"}


# ---------- /predict ----------
def test_predict_renvoie_un_rendement_plausible():
    reponse = client.post("/predict", json={**PARCELLE, "crop": "Rice"})
    assert reponse.status_code == 200
    assert 0 < reponse.json()["rendement_predit_t_ha"] < 20   # plage réaliste en t/ha


def test_predict_refuse_une_culture_inconnue():
    reponse = client.post("/predict", json={**PARCELLE, "crop": "Cotton"})
    assert reponse.status_code == 422


def test_predict_refuse_une_valeur_aberrante():
    reponse = client.post("/predict", json={**PARCELLE, "rainfall_mm": -10, "crop": "Rice"})
    assert reponse.status_code == 422


# ---------- /recommend ----------
def test_recommend_trie_par_rendement_sans_prix():
    reponse = client.post("/recommend", json=PARCELLE)
    assert reponse.status_code == 200
    rendements = [c["rendement_predit_t_ha"] for c in reponse.json()["cultures"]]
    assert len(rendements) == 4
    assert rendements == sorted(rendements, reverse=True)   # ordre décroissant


def test_recommend_trie_par_revenu_avec_prix():
    prix = {"Maize": 200, "Rice": 300, "Soybean": 500, "Wheat": 250}
    reponse = client.post("/recommend", json={**PARCELLE, "prix_euro_t": prix})
    assert reponse.status_code == 200
    revenus = [c["revenu_estime_euro_ha"] for c in reponse.json()["cultures"]]
    assert revenus == sorted(revenus, reverse=True)


def test_recommend_refuse_des_prix_incomplets():
    reponse = client.post("/recommend", json={**PARCELLE, "prix_euro_t": {"Maize": 200}})
    assert reponse.status_code == 422