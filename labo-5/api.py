from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from hulp import altijd_vers
from lezen import Kenmerken, lees_ticket
from opslag import alle_tickets, handel_af, nieuw_ticket
from toon import Toon, bepaal_toon

# Voor RAG zonder agent, zoals in les 5:
# from antwoord import Voorstel, stel_antwoord_voor
from agent import Voorstel, stel_antwoord_voor

app = FastAPI(title="Helpdesk")


# Het antwoord van /analyse.
class Analyse(BaseModel):
    toon: Toon
    kenmerken: Kenmerken
    voorstel: Voorstel


@app.get("/analyse")
def analyse(tekst: str) -> Analyse:
    return Analyse(toon=bepaal_toon(tekst),
                   kenmerken=lees_ticket(tekst),
                   voorstel=stel_antwoord_voor(tekst))


# Een ticket uit de databank.
class Ticket(BaseModel):
    id: int
    afzender: str
    tijd: str
    tekst: str
    status: str | None
    antwoord: str | None
    voorstel: str | None


class NieuwTicket(BaseModel):
    afzender: str
    tekst: str


class Afhandeling(BaseModel):
    status: str
    antwoord: str | None
    voorstel: str | None


@app.get("/tickets")
def toon_tickets() -> list[Ticket]:
    return alle_tickets()


@app.post("/tickets")
def maak_ticket(ticket: NieuwTicket):
    nieuw_ticket(ticket.afzender, ticket.tekst)


@app.post("/tickets/{id}")
def bewaar_afhandeling(id: int, afhandeling: Afhandeling):
    handel_af(id, afhandeling.status, afhandeling.antwoord,
              afhandeling.voorstel)


# Geen cache: de browser laadt web/ altijd opnieuw.
altijd_vers(app)
app.mount("/", StaticFiles(directory="web", html=True))
