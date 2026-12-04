import json
from typing import Literal

from openai import OpenAI
from pydantic import BaseModel, TypeAdapter

from hulp import MAP, naam, toon_stap, zoek_stuk

GOOGLE = "https://generativelanguage.googleapis.com/v1beta/openai/"
llm = OpenAI(base_url=GOOGLE, max_retries=0)
MODEL = "gemini-3.5-flash-lite"


# Wat de tools teruggeven.
class Bestelling(BaseModel):
    bestelnummer: str
    status: Literal["nog niet verzonden", "verzonden",
                    "vertraagd", "geleverd", "geannuleerd"]
    leverdatum: str | None
    artikels: list[str]


class Stuk(BaseModel):
    bron: str
    tekst: str


# De bestellingen uit bestellingen.json. Pydantic leest de
# JSON en maakt er een lijst van Bestelling van. Een veld dat
# niet klopt, geeft een fout; klantnummer laat het weg.
json_tekst = (MAP / "bestellingen.json").read_text(encoding="utf-8")
lijst = TypeAdapter(list[Bestelling])
BESTELLINGEN = lijst.validate_json(json_tekst)


# De tools: gewone Python-functies.
def zoek_bestelling(bestelnummer: str) -> Bestelling | None:
    for bestelling in BESTELLINGEN:
        if bestelling.bestelnummer == bestelnummer:
            return bestelling
    return None


def zoek_in_kennisbank(vraag: str) -> Stuk | None:
    stuk = zoek_stuk(vraag)
    if stuk is None:
        return None
    return Stuk(bron=naam(stuk), tekst=stuk)


# Van de naam die de LLM schrijft naar de functie.
FUNCTIES = {"zoek_bestelling": zoek_bestelling,
            "zoek_in_kennisbank": zoek_in_kennisbank}


# Voert een tool call van de LLM uit. Het resultaat gaat als
# tekst terug: JSON, of een zin als er niets gevonden is.
def voer_uit(call):
    tool = call.function.name
    argumenten = json.loads(call.function.arguments)
    resultaat = FUNCTIES[tool](**argumenten)
    if resultaat is None:
        tekst = "Niets gevonden."
    else:
        tekst = resultaat.model_dump_json()
    toon_stap(tool, argumenten, tekst)
    return tekst


# Wat de LLM over de tools te zien krijgt.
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
]
