from esg.enrichment.scraper import lire_lignes


def test_lecture_du_tableau():
    # Une ligne vide et une valeur illisible doivent être ignorées
    df = lire_lignes([[], ["1", "France", "41.5 gCO2eq/kWh"], ["2", "X", "n/a"]])
    assert df.to_dict("records") == [{"pays": "France", "g_co2_par_kwh": 41.5}]

