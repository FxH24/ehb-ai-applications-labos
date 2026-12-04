"""De databank van de app: SQLite, in het bestand helpdesk.db. Je hoeft dit bestand niet te wijzigen.

- alle_tickets(): alle tickets, als een lijst van dictionaries
- nieuw_ticket(afzender, tekst): bewaart een nieuw ticket
- handel_af(id, status, antwoord, voorstel): bewaart wat de medewerker met een ticket deed
- vind_bestelling(bestelnummer): een bestelling als dictionary, of None
- annuleer(bestelnummer): zet de status van een bestelling op geannuleerd

De eerste keer zet het de tickets uit voorbeelden.csv en de bestellingen uit
bestellingen.json in de databank.
"""

import json
import sqlite3
from datetime import datetime
from pathlib import Path

from hulp import voorbeelden

db = sqlite3.connect(Path(__file__).parent / "helpdesk.db", check_same_thread=False)
db.row_factory = sqlite3.Row
db.execute("""CREATE TABLE IF NOT EXISTS tickets (
    id INTEGER PRIMARY KEY,
    afzender TEXT, tijd TEXT, tekst TEXT,
    status TEXT, antwoord TEXT, voorstel TEXT)""")
db.execute("""CREATE TABLE IF NOT EXISTS bestellingen (
    bestelnummer TEXT PRIMARY KEY, klantnummer TEXT,
    status TEXT, leverdatum TEXT, artikels TEXT)""")


def alle_tickets():
    rijen = db.execute("SELECT * FROM tickets ORDER BY id DESC")
    return [dict(rij) for rij in rijen]


def nieuw_ticket(afzender, tekst, tijd=None):
    tijd = tijd or datetime.now().strftime("%H:%M")
    db.execute("INSERT INTO tickets (afzender, tijd, tekst) VALUES (?, ?, ?)",
               (afzender, tijd, tekst))
    db.commit()


def handel_af(id, status, antwoord, voorstel):
    db.execute("UPDATE tickets SET status = ?, antwoord = ?, voorstel = ?"
               " WHERE id = ?", (status, antwoord, voorstel, id))
    db.commit()


# Het bestelnummer komt van de LLM. Met ? zet SQLite het
# in de query als waarde, niet als SQL.
def vind_bestelling(bestelnummer):
    rij = db.execute("SELECT * FROM bestellingen WHERE bestelnummer = ?",
                     (bestelnummer,)).fetchone()
    if rij is None:
        return None
    bestelling = dict(rij)
    bestelling["artikels"] = json.loads(bestelling["artikels"])
    return bestelling


def annuleer(bestelnummer):
    db.execute("UPDATE bestellingen SET status = 'geannuleerd' WHERE bestelnummer = ?",
               (bestelnummer,))
    db.commit()


if not alle_tickets():
    for voorbeeld in voorbeelden:
        nieuw_ticket(voorbeeld["afzender"], voorbeeld["tekst"], voorbeeld["tijd"])

if not db.execute("SELECT 1 FROM bestellingen").fetchone():
    with open(Path(__file__).parent / "bestellingen.json", encoding="utf-8") as bestand:
        for b in json.load(bestand):
            db.execute("INSERT INTO bestellingen VALUES (?, ?, ?, ?, ?)",
                       (b["bestelnummer"], b["klantnummer"], b["status"],
                        b["leverdatum"], json.dumps(b["artikels"])))
    db.commit()
