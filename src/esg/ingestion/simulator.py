"""Simule des données ESG mensuelles pour des TPE/PME fictives.

Toutes les moyennes sectorielles sont des HYPOTHÈSES pour la démo,
pas des statistiques officielles.
"""
from pathlib import Path

import numpy as np
import pandas as pd

SEED = 42
N_ENTREPRISES = 50
N_MOIS = 24
N_ANOMALIES = 60
N_MANQUANTES = 96

# Consommation mensuelle par employé (hypothèses)
SECTEURS = {
    "boulangerie": {"electricite_kwh": 450, "eau_m3": 6, "dechets_kg": 60, "carburant_l": 20},
    "commerce": {"electricite_kwh": 220, "eau_m3": 2, "dechets_kg": 40, "carburant_l": 30},
    "atelier": {"electricite_kwh": 380, "eau_m3": 4, "dechets_kg": 80, "carburant_l": 45},
    "services": {"electricite_kwh": 130, "eau_m3": 1.5, "dechets_kg": 12, "carburant_l": 25},
    "restauration": {"electricite_kwh": 400, "eau_m3": 9, "dechets_kg": 90, "carburant_l": 15},
}
CONSOMMATIONS = ["electricite_kwh", "eau_m3", "dechets_kg", "carburant_l"]


def simuler(seed: int = SEED) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    mois = pd.period_range("2025-01", periods=N_MOIS, freq="M")
    lignes = []

    for i in range(N_ENTREPRISES):
        secteur = list(SECTEURS)[i % len(SECTEURS)]
        employes = int(rng.integers(3, 50))
        # Chaque entreprise a son propre niveau, plus ou moins sobre
        niveau = {c: rng.lognormal(0, 0.25) for c in CONSOMMATIONS}
        femmes = int(rng.binomial(employes, rng.uniform(0.15, 0.65)))
        charte = bool(rng.random() < 0.4)
        part_responsable = rng.uniform(0.05, 0.6)
        taux_formation = {2025: rng.uniform(0, 0.6), 2026: rng.uniform(0, 0.7)}

        for m in mois:
            ete = 1.10 if m.month in (6, 7, 8) else 1.0
            ligne = {
                "entreprise_id": f"PME{i + 1:02d}",
                "secteur": secteur,
                "mois": str(m),
                "nb_employes": employes,
            }
            for c in CONSOMMATIONS:
                saison = ete if c in ("electricite_kwh", "eau_m3") else 1.0
                base = SECTEURS[secteur][c] * employes * niveau[c] * saison
                ligne[c] = round(base * rng.normal(1, 0.07), 1)
            achats = employes * 3000 * rng.normal(1, 0.1)
            part = float(np.clip(part_responsable + rng.normal(0, 0.03), 0, 1))
            ligne.update(
                employes_formes=round(taux_formation[m.year] * employes),
                nb_femmes=femmes,
                accidents=int(rng.poisson(0.004 * employes)),
                achats_total_mad=round(achats, 0),
                achats_responsables_mad=round(achats * part, 0),
                charte_ethique=int(charte),
                est_anomalie=0,
            )
            lignes.append(ligne)

    df = pd.DataFrame(lignes)

    # Anomalies : une consommation multipliée par 1,6 à 2,5
    idx_anomalies = rng.choice(len(df), N_ANOMALIES, replace=False)
    for idx in idx_anomalies:
        colonne = rng.choice(CONSOMMATIONS)
        df.loc[idx, colonne] = round(df.loc[idx, colonne] * rng.uniform(1.6, 2.5), 1)
        df.loc[idx, "est_anomalie"] = 1

    # Valeurs effacées, uniquement sur des lignes sans anomalie
    normales = df.index[df["est_anomalie"] == 0].to_numpy()
    cellules = rng.choice(len(normales) * len(CONSOMMATIONS), N_MANQUANTES, replace=False)
    for cellule in cellules:
        ligne, col = divmod(int(cellule), len(CONSOMMATIONS))
        df.loc[normales[ligne], CONSOMMATIONS[col]] = np.nan

    return df


if __name__ == "__main__":
    sortie = Path(__file__).resolve().parents[3] / "data" / "simulated" / "pme_mensuel.csv"
    sortie.parent.mkdir(parents=True, exist_ok=True)
    donnees = simuler()
    donnees.to_csv(sortie, index=False)
    print(f"{len(donnees)} lignes écrites dans {sortie}")