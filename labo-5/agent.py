from pydantic import BaseModel

from antwoord import MODEL, llm
from tools import TOOLS, Stap, voer_uit, voor_de_llm

# De agent van labo 4. MAX_STAPPEN: hoe vaak de lus de
# LLM hoogstens aanroept.
MAX_STAPPEN = 5

SYSTEEM = """Je bent de helpdesk van een fietsenwinkel en
schrijft een antwoord op het ticket van een klant. Zoek
bestellingen en de regels van de winkel op met de tools.
Verzin niets. Antwoord in de taal van de klant, in een of
twee zinnen."""


# Het antwoord (None na MAX_STAPPEN) en de tool calls.
class Voorstel(BaseModel):
    antwoord: str | None
    stappen: list[Stap]


def stel_antwoord_voor(tekst):
    berichten = [{"role": "system", "content": SYSTEEM},
                 {"role": "user", "content": tekst}]
    stappen = []
    for beurt in range(MAX_STAPPEN):
        antwoord = llm.chat.completions.create(
            model=MODEL, messages=berichten, tools=TOOLS)
        bericht = antwoord.choices[0].message
        berichten.append(bericht)
        if not bericht.tool_calls:
            return Voorstel(antwoord=bericht.content,
                            stappen=stappen)
        for call in bericht.tool_calls:
            stap = voer_uit(call)
            stappen.append(stap)
            berichten.append({"role": "tool",
                              "tool_call_id": call.id,
                              "content": voor_de_llm(stap)})
    return Voorstel(antwoord=None, stappen=stappen)
