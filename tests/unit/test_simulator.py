from esg.ingestion.simulator import CONSOMMATIONS, simuler


def test_volumes():
    df = simuler()
    assert len(df) == 1200
    assert df["entreprise_id"].nunique() == 50
    assert df["est_anomalie"].sum() == 60
    assert df[CONSOMMATIONS].isna().sum().sum() == 96


def test_reproductible():
    assert simuler().equals(simuler())


def test_valeurs_coherentes():
    df = simuler()
    assert (df[CONSOMMATIONS].min() >= 0).all()
    assert (df["nb_femmes"] <= df["nb_employes"]).all()
    assert (df["employes_formes"] <= df["nb_employes"]).all()
    assert (df["achats_responsables_mad"] <= df["achats_total_mad"]).all()
    assert not df.duplicated(["entreprise_id", "mois"]).any()
