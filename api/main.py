"""API Agritech : prédiction du rendement agricole et recommandation de cultures."""
from pathlib import Path

import joblib
import pandas as pd
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field, PositiveFloat

# ---------- Chargement du modèle ----------
# Modèle exporté depuis le notebook 02
CHEMIN_MODELE = Path(__file__).parent / "model" / "modele_rendement.joblib"
modele = joblib.load(CHEMIN_MODELE)

# Cultures connues du modèle, lues dans l'encodeur One-Hot : la liste suit automatiquement le modèle
CULTURES = list(modele.named_steps["preprocessing"].named_transformers_["cat"].categories_[0])

app = FastAPI(
    title="API Agritech – Rendement agricole",
    description=(
        "Prédit le rendement d'une culture et recommande les cultures adaptées à une parcelle. "
    ),
)


# ---------- Format des données attendues (validation Pydantic) ----------
class Parcelle(BaseModel):
    """Conditions de la parcelle. Les bornes excluent les valeurs aberrantes."""
    rainfall_mm: float = Field(ge=0, le=5000, description="Pluviométrie sur le cycle de culture (mm)")
    temperature_celsius: float = Field(ge=-20, le=60, description="Température moyenne (°C)")
    fertilizer_used: bool = Field(description="Engrais utilisé")
    irrigation_used: bool = Field(description="Irrigation utilisée")


class ParcelleAvecCulture(Parcelle):
    """Conditions de la parcelle + la culture choisie."""
    crop: str = Field(description="Culture (par exemple : Maize, Rice, Soybean, Wheat)")


class DemandeRecommandation(Parcelle):
    """Conditions de la parcelle + prix de vente optionnels."""
    # dict[str, PositiveFloat] : un dictionnaire {culture : prix}, avec des prix strictement positifs
    # None: champ optionnel
    prix_euro_t: dict[str, PositiveFloat] | None = Field(
        default=None,
        description="Prix de vente par culture (€/t), optionnel. S'ils sont fournis, le classement se fait sur le revenu estimé.",
    )


# ---------- Fonction utilitaire ----------
def preparer_donnees(parcelle: Parcelle, cultures: list[str]) -> pd.DataFrame:
    """Construit un tableau au format attendu par le modèle : une ligne par culture, memes conditions."""
    return pd.DataFrame({
        "Crop": cultures,
        "Rainfall_mm": parcelle.rainfall_mm,
        "Temperature_Celsius": parcelle.temperature_celsius,
        "Fertilizer_Used": parcelle.fertilizer_used,
        "Irrigation_Used": parcelle.irrigation_used,
    })


# ---------- Endpoints ----------
@app.get("/")
def accueil():
    """Vérifie que l'API fonctionne et indique les cultures prises en charge."""
    return {"message": "API Agritech opérationnelle", "cultures": CULTURES}


@app.post("/predict")
def predire(donnees: ParcelleAvecCulture):
    """Prédit le rendement (t/ha) d'une culture donnée, dans les conditions de la parcelle."""
    # Culture inconnue du modèle : on refuse
    if donnees.crop not in CULTURES:
        raise HTTPException(status_code=422, detail=f"Culture inconnue. Cultures possibles : {CULTURES}")

    X = preparer_donnees(donnees, [donnees.crop])
    rendement = float(modele.predict(X)[0])   # float() : convertit le nombre numpy en nombre Python, lisible en JSON
    return {"crop": donnees.crop, "rendement_predit_t_ha": round(rendement, 2)}


@app.post("/recommend")
def recommander(donnees: DemandeRecommandation):
    """Classe toutes les cultures pour une parcelle : par rendement prédit, ou par revenu estimé si des prix sont fournis."""
    X = preparer_donnees(donnees, CULTURES)
    resultats = pd.DataFrame({"crop": CULTURES, "rendement_predit_t_ha": modele.predict(X)})

    # Sans prix : classement par rendement décroissant
    if donnees.prix_euro_t is None:
        resultats = resultats.sort_values("rendement_predit_t_ha", ascending=False)
        critere = "rendement"
    else:
        # Avec prix : il faut un prix pour chaque culture, sinon le classement serait faussé
        manquantes = set(CULTURES) - set(donnees.prix_euro_t)
        if manquantes:
            raise HTTPException(status_code=422, detail=f"Prix manquant pour : {sorted(manquantes)}")

        resultats["prix_euro_t"] = resultats["crop"].map(donnees.prix_euro_t)
        # Revenu = rendement (t/ha) x prix (€/t) -> €/ha
        resultats["revenu_estime_euro_ha"] = resultats["rendement_predit_t_ha"] * resultats["prix_euro_t"]
        resultats = resultats.sort_values("revenu_estime_euro_ha", ascending=False)
        critere = "revenu estimé"

    # to_dict(orient="records") : transforme le tableau en liste de dictionnaires (une par culture), lisible en JSON
    return {"classement_par": critere, "cultures": resultats.round(2).to_dict(orient="records")}