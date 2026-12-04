from hulp import evalueer
from lokaal_taalmodel import lees_met_lokaal_taalmodel

NUMMERS = ["klantnummer", "factuurnummer"]


def controleer(antwoord, tekst):
    
    for veld in NUMMERS:                              # klantnummer en factuurnummer
        nummer = antwoord[veld]                       # bv. "K12345" of None
        if nummer is not None and nummer not in tekst:  # er is een nummer, maar niet in het ticket
            antwoord[veld] = None                     # verzonnen nummer wordt hier verwijderd 
    return antwoord


def lees_met_controle(tekst):
    # Opdracht: vraag het aan het lokale taalmodel,
    # en controleer dan het antwoord.
    antwoord = lees_met_lokaal_taalmodel(tekst)       # eerst het lokale model
    return controleer(antwoord, tekst)                # dan nakijken of de nummers in het antwoord wel echt in de tekst voorkomen zo niet worden ze op None gezet


evalueer(lees_met_controle)
