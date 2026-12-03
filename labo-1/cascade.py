from hulp import evalueer
from lokaal import model
from taalmodel import voorspel_met_taalmodel

DREMPEL = 0.8


def lokaal_met_confidence(tekst):
    # Opdracht: vraag het sentimentmodel om alle vijf de kansen.
    # Geef het antwoord van lokaal.py terug, en hoe zeker het daarvan is.
    kansen = model(tekst, top_k=None)

    positief = 0

    for item in kansen:
        if item["label"] in ["4 stars", "5 stars"]:
            positief += item["score"]

    if positief >= 0.5:
        return "positief", round(positief, 2)

    return "negatief", round(1 - positief, 2)

# cascade zorgt ervoor dat niet alles door het lokaal model gedaan wordt om zo de nauwkeurigheid te verbeteren van de antwoorden die je krijgt
def voorspel_met_cascade(tekst):
    # Opdracht: vraag het eerst aan het sentimentmodel.
    # Is de confidence lager dan DREMPEL? Vraag het dan aan de LLM.
    antwoord, confidence =lokaal_met_confidence(tekst)
    if confidence < DREMPEL:
        #volgende regel zal je de LLM laten werkenipv lokaal omdat de confidence onder 0.8 zit
        antwoord = voorspel_met_taalmodel(tekst) 
        return {"sentiment": antwoord, "door": "LLM", "confidence": confidence}
    return {"sentiment": antwoord, "door": "lokaal", "confidence": confidence}
# dictionary moet sentiment bevatten want evalueer zoekt naar deze key voor het antwoord


evalueer(voorspel_met_cascade, "moeilijke_berichten.csv")    
