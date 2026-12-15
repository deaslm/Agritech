"""Interface Agritech : interroge l'API pour prédire le rendement et recommander des cultures."""
import os

import altair as alt
import pandas as pd
import requests
import streamlit as st

API_URL = os.getenv("API_URL", "http://127.0.0.1:8000")   # adresse de l'API
NOMS_FR = {"Maize": "Maïs", "Rice": "Riz", "Soybean": "Soja", "Wheat": "Blé"}
LIBELLES = {"crop": "Culture", "rendement_predit_t_ha": "Rendement prédit (t/ha)",
            "prix_euro_t": "Prix (€/t)", "revenu_estime_euro_ha": "Revenu estimé (€/ha)"}
# Curseurs limités aux plages d'entraînement : l'interface, destinée à l'agriculteur, est plus encadrée que l'API.
# À mettre à jour en cas de réentraînement.
PLAGE_PLUIE, PLAGE_TEMPERATURE = (100, 1000), (15.0, 40.0)


def appeler_api(methode, route, donnees=None):
    """Interroge l'API ; en cas d'échec, affiche une erreur et arrête la page."""
    try:
        reponse = requests.request(methode, f"{API_URL}{route}", json=donnees, timeout=10)
        reponse.raise_for_status()   # déclenche une erreur si l'API renvoie un code d'erreur
        return reponse.json()
    except requests.exceptions.RequestException as erreur:
        st.error(f"Erreur lors de l'appel à l'API : {erreur}")
        st.stop()


st.title("Agritech Answers")
cultures = appeler_api("GET", "/")["cultures"]   # liste des cultures fournie par l'API
mode = st.radio("Que souhaitez-vous faire ?", ["Prédiction", "Recommandation"], horizontal=True)

st.subheader("Conditions de votre parcelle")
parcelle = {
    "rainfall_mm": st.slider("Pluviométrie sur le cycle de culture (mm)", *PLAGE_PLUIE, value=600, step=10),
    "temperature_celsius": st.slider("Température moyenne (°C)", *PLAGE_TEMPERATURE, value=25.0, step=0.5),
    "fertilizer_used": st.checkbox("J'utilise de l'engrais"),
    "irrigation_used": st.checkbox("J'irrigue ma parcelle"),
}

if mode == "Prédiction":
    # format_func : affiche le nom français, mais la valeur envoyée reste le nom anglais attendu par l'API
    culture = st.selectbox("Culture", cultures, format_func=lambda c: NOMS_FR.get(c, c))
    if st.button("Estimer le rendement", type="primary"):
        resultat = appeler_api("POST", "/predict", {**parcelle, "crop": culture})
        st.metric(f"Rendement estimé – {NOMS_FR.get(culture, culture)}", f"{resultat['rendement_predit_t_ha']} t/ha")

else:
    prix = None
    if st.checkbox("Indiquer mes prix de vente (classement par revenu estimé)"):
        # Un champ de saisie par culture, côte à côte
        prix = {c: col.number_input(f"{NOMS_FR.get(c, c)} (€/t)", min_value=1.0, value=200.0, step=10.0)
                for c, col in zip(cultures, st.columns(len(cultures)))}

    if st.button("Recommander", type="primary"):
        resultat = appeler_api("POST", "/recommend", {**parcelle, "prix_euro_t": prix})
        tableau = pd.DataFrame(resultat["cultures"]).replace({"crop": NOMS_FR})   # noms des cultures en français
        critere = "revenu_estime_euro_ha" if prix else "rendement_predit_t_ha"

        st.success(f"Culture recommandée : **{tableau['crop'].iloc[0]}**")
        # Graphique à barres, trié par valeur décroissante (sort="-y")
        st.altair_chart(alt.Chart(tableau).mark_bar().encode(
            x=alt.X("crop:N", sort="-y", title="Culture"), y=alt.Y(f"{critere}:Q", title=LIBELLES[critere])))
        st.dataframe(tableau.rename(columns=LIBELLES), hide_index=True)
        if prix:
            st.caption("Revenu brut estimé : rendement × prix de vente.")