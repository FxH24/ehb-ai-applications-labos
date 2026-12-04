import re
from typing import Literal

from openai import OpenAI
from pydantic import BaseModel

# Zoals in labo 2: categorie en taal met structured
# output, de nummers met een regex.
GOOGLE = "https://generativelanguage.googleapis.com/v1beta/openai/"
llm = OpenAI(base_url=GOOGLE)
MODEL = "gemini-3.5-flash-lite"


# Het schema voor de LLM.
class Indeling(BaseModel):
    categorie: Literal["facturatie", "levering", "defect",
                       "account", "verhuur"]
    taal: Literal["nl", "fr"]


# Het resultaat van lees_ticket.
class Kenmerken(BaseModel):
    categorie: str | None
    taal: str | None
    klantnummer: str | None
    factuurnummer: str | None


def zoek(patroon, tekst):
    gevonden = re.search(patroon, tekst)
    if gevonden:
        return gevonden.group()
    return None


def lees_ticket(tekst):
    prompt = "Lees dit helpdeskticket.\n\n" + tekst
    antwoord = llm.chat.completions.parse(
        model=MODEL,
        messages=[{"role": "user", "content": prompt}],
        response_format=Indeling,
    )
    indeling = antwoord.choices[0].message.parsed
    return Kenmerken(categorie=indeling.categorie, taal=indeling.taal,
                     klantnummer=zoek(r"K\d{5}", tekst),
                     factuurnummer=zoek(r"F\d{4}-\d{4}", tekst))
