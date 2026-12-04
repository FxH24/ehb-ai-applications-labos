import json
from typing import Literal

from pydantic import BaseModel

from antwoord import zoek
from hulp import naam
from opslag import annuleer, vind_bestelling

# De tools van labo 4. zoek_bestelling leest de databank
# (opslag.py), zoek_in_kennisbank gebruikt zoek uit
# antwoord.py.


# De resultaten van de tools.
class Bestelling(BaseModel):
    bestelnummer: str
    status: Literal["nog niet verzonden", "verzonden",
                    "vertraagd", "geleverd", "geannuleerd"]
    leverdatum: str | None
    artikels: list[str]


class Stuk(BaseModel):
    bron: str
    tekst: str


def zoek_bestelling(bestelnummer: str) -> Bestelling | None:
    rij = vind_bestelling(bestelnummer)
    if rij is None:
        return None
    return Bestelling(**rij)


def zoek_in_kennisbank(vraag: str) -> Stuk | None:
    stuk, score = zoek(vraag)
    if stuk is None:
        return None
    return Stuk(bron=naam(stuk), tekst=stuk)


# Zet de status in de databank op geannuleerd.
def annuleer_bestelling(bestelnummer: str) -> Bestelling | None:
    bestelling = zoek_bestelling(bestelnummer)
    if bestelling and bestelling.status == "nog niet verzonden":
        annuleer(bestelnummer)
        bestelling.status = "geannuleerd"
    return bestelling


# De naam in een tool call, en de functie die erbij hoort.
FUNCTIES = {"zoek_bestelling": zoek_bestelling,
            "zoek_in_kennisbank": zoek_in_kennisbank,
            "annuleer_bestelling": annuleer_bestelling}


# Eén uitgevoerde tool call, voor de pagina. resultaat
# is None als er niets gevonden is.
class Stap(BaseModel):
    tool: str
    argumenten: dict
    resultaat: Bestelling | Stuk | None


def voer_uit(call):
    tool = call.function.name
    argumenten = json.loads(call.function.arguments)
    resultaat = FUNCTIES[tool](**argumenten)
    return Stap(tool=tool, argumenten=argumenten,
                resultaat=resultaat)


# De tekst voor het bericht met "role": "tool": het
# resultaat als JSON, of "Niets gevonden."
def voor_de_llm(stap):
    if stap.resultaat is None:
        return "Niets gevonden."
    return stap.resultaat.model_dump_json()


# De beschrijving van de tools voor de LLM; parameters
# is een JSON Schema.
TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "zoek_bestelling",
            "description": "Zoekt een bestelling op: status, "
                           "leverdatum en artikels.",
            "parameters": {
                "type": "object",
                "properties": {
                    "bestelnummer": {"type": "string"},
                },
                "required": ["bestelnummer"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "zoek_in_kennisbank",
            "description": "Zoekt in de regels van de winkel: "
                           "levering, retour, verhuur, garantie.",
            "parameters": {
                "type": "object",
                "properties": {
                    "vraag": {
                        "type": "string",
                        "description": "een volledige zin",
                    },
                },
                "required": ["vraag"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "annuleer_bestelling",
            "description": "Annuleert een bestelling die nog niet "
                           "verzonden is.",
            "parameters": {
                "type": "object",
                "properties": {
                    "bestelnummer": {"type": "string"},
                },
                "required": ["bestelnummer"],
            },
        },
    },
]
