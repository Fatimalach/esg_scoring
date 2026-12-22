"""Scrape avec Selenium l'intensité carbone de l'électricité par pays."""
import re
from datetime import datetime
from urllib.robotparser import RobotFileParser

import httpx
import pandas as pd
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait

from esg.settings import RACINE

URL = "https://lowcarbonpower.org/ranking?metric=ci"
SORTIE = RACINE / "data" / "raw" / "intensite_carbone_pays.csv"


def autorise(url: str) -> bool:
    """Respecte le fichier robots.txt du site avec un User-Agent standard."""
    headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"}
    reponse = httpx.get(
        "https://lowcarbonpower.org/robots.txt",
        headers=headers,
        follow_redirects=True,
        timeout=15,
    )
    if reponse.status_code != 200:
        return False
    robots = RobotFileParser()
    robots.parse(reponse.text.splitlines())
    return robots.can_fetch("*", url)


def lire_lignes(lignes: list[list[str]]) -> pd.DataFrame:
    """Transforme les cellules [rang, pays, valeur] en tableau propre."""
    donnees = []
    for cellules in lignes:
        if len(cellules) < 3:
            continue
        nombre = re.match(r"\s*([\d,]+(?:\.\d+)?)", cellules[-1])
        if nombre and cellules[1].strip():
            donnees.append({
                "pays": cellules[1].strip(),
                "g_co2_par_kwh": float(nombre[1].replace(",", "")),
            })
    return pd.DataFrame(donnees, columns=["pays", "g_co2_par_kwh"]).drop_duplicates("pays")


def scraper(url: str = URL) -> pd.DataFrame:
    options = webdriver.ChromeOptions()
    options.add_argument("--headless=new")  # Chrome sans fenêtre
    navigateur = webdriver.Chrome(options=options)
    try:
        navigateur.get(url)
        WebDriverWait(navigateur, 30).until(
            lambda n: len(n.find_elements(By.CSS_SELECTOR, "table tr")) > 1
        )
        lignes = [
            [c.get_attribute("textContent") for c in tr.find_elements(By.TAG_NAME, "td")]
            for tr in navigateur.find_elements(By.CSS_SELECTOR, "table tr")
        ]
    finally:
        navigateur.quit()
    return lire_lignes(lignes)


if __name__ == "__main__":
    if not autorise(URL):
        raise SystemExit("robots.txt interdit cette page : choisissez une autre source.")
    tableau = scraper()
    if len(tableau) < 50:
        raise SystemExit(f"Seulement {len(tableau)} lignes : la page a peut-être changé.")
    tableau["source"] = URL
    tableau["date_collecte"] = datetime.now().astimezone().date().isoformat()
    SORTIE.parent.mkdir(parents=True, exist_ok=True)
    tableau.to_csv(SORTIE, index=False)
    print(f"{len(tableau)} lignes écrites dans {SORTIE}")
    print("\n--- Maroc ---")
    print(tableau[tableau["pays"] == "Morocco"].to_string(index=False))
    print("\n--- Top 5 pays les moins carbonés ---")
    print(tableau.sort_values("g_co2_par_kwh").head(5).to_string(index=False))
