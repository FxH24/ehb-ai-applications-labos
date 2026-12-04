"""Hulp bij labo 4. Je hoeft dit bestand niet te wijzigen.

- leest je sleutel uit het bestand .env in de hoofdmap van de repo
- zoek_stuk(vraag): het zoeken op betekenis uit labo 3, met embeddinggemma via Ollama.
  Geeft het beste stuk uit de kennisbank terug, of None als geen stuk boven 0.5 komt
- naam(stuk): waar een stuk vandaan komt, zoals "verhuur.md#2"
- toon_stap(naam, argumenten, resultaat): toont welke tool de agent oproept, en wat ze teruggeeft
- probeer(agent): stuurt elke vraag uit vragen.csv naar je agent en toont de stappen en het antwoord
"""

import csv
import time
from pathlib import Path

import numpy as np
from dotenv import load_dotenv
from openai import InternalServerError, OpenAI, RateLimitError
from rich.console import Console
from rich.markup import escape

MAP = Path(__file__).parent
load_dotenv(MAP.parent / ".env")

console = Console()

# Lees elk document in kennisbank en knip het op bij elke lege regel, zoals in labo 3.
stukken = []
namen = []
for document in sorted((MAP / "kennisbank").glob("*.md")):
    alineas = document.read_text(encoding="utf-8").strip().split("\n\n")
    for nummer, alinea in enumerate(alineas, start=1):
        stukken.append(alinea.strip())
        namen.append(f"{document.name}#{nummer}")


def naam(stuk):
    """Waar een stuk vandaan komt, zoals "verhuur.md#2"."""
    return namen[stukken.index(stuk)]

EMBEDDING_MODEL = "embeddinggemma"
DREMPEL = 0.5
embedder = OpenAI(base_url="http://localhost:11434/v1", api_key="ollama")


def embeddings(teksten):
    antwoord = embedder.embeddings.create(model=EMBEDDING_MODEL, input=teksten)
    return [np.array(d.embedding) for d in antwoord.data]


def gelijkenis(x, y):
    return float(x @ y / (np.linalg.norm(x) * np.linalg.norm(y)))


def bewaarde_vectoren():
    """Een vector voor elk stuk: uit het bestand als dat er al is, anders van embeddinggemma."""
    bestand = MAP / "vectoren" / (EMBEDDING_MODEL + ".npz")
    if bestand.exists():
        bewaard = np.load(bestand)
        if list(bewaard["stukken"]) == stukken:
            return bewaard["vectoren"]
    vectoren = np.array(embeddings(stukken))
    bestand.parent.mkdir(exist_ok=True)
    np.savez(bestand, vectoren=vectoren, stukken=np.array(stukken))
    return vectoren


vectoren = None


def zoek_stuk(vraag):
    """Het stuk uit de kennisbank dat het best bij de vraag past, of None onder DREMPEL."""
    global vectoren
    if vectoren is None:
        vectoren = bewaarde_vectoren()
    v = embeddings([vraag])[0]
    scores = [gelijkenis(vector, v) for vector in vectoren]
    beste = scores.index(max(scores))
    if scores[beste] < DREMPEL:
        return None
    return stukken[beste]


def kort(tekst, lengte=90):
    tekst = " ".join(str(tekst).split())
    if len(tekst) > lengte:
        return tekst[:lengte] + "…"
    return tekst


def toon_stap(naam, argumenten, resultaat):
    """Toont één tool call: welke functie, met welke argumenten, en wat ze teruggaf."""
    console.print(f"  [cyan]tool[/] {naam}({argumenten})")
    console.print(f"  [dim]→ {escape(kort(resultaat))}[/]")


def lees(bestand="vragen.csv"):
    with open(MAP / bestand, encoding="utf-8-sig", newline="") as csv_bestand:
        return list(csv.DictReader(csv_bestand))


def vraag_met_geduld(functie, vraag):
    """Antwoordt Google met 429 (te veel vragen per minuut) of 503 (te druk), dan wachten we en proberen opnieuw."""
    for poging in range(5):
        try:
            return functie(vraag)
        except (RateLimitError, InternalServerError) as fout:
            console.print(f"  [yellow]Google antwoordt {fout.status_code}: 20 seconden wachten[/]")
            time.sleep(20)
    return functie(vraag)


def probeer(agent, bestand="vragen.csv"):
    """Stuurt elke vraag naar agent(vraag) en toont de tool calls en het antwoord."""
    if agent.__module__ != "__main__":
        return  # een ander bestand gebruikt je agent: dan proberen we niets

    for rij in lees(bestand):
        console.rule()
        console.print(f"[bold]{rij['vraag']}[/]")
        start = time.perf_counter()
        antwoord = vraag_met_geduld(agent, rij["vraag"])
        seconden = time.perf_counter() - start
        if antwoord is None:
            console.print("[yellow]geen antwoord: naar een medewerker[/]")
        else:
            console.print(f"[green]{antwoord.strip()}[/]")
        console.print(f"[dim]{seconden:.1f} seconden[/]")
