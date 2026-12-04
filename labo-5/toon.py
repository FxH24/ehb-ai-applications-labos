from openai import OpenAI
from pydantic import BaseModel
from transformers import pipeline

# De cascade van labo 1: onder DREMPEL beslist de LLM,
# anders het sentimentmodel.
GOOGLE = "https://generativelanguage.googleapis.com/v1beta/openai/"
llm = OpenAI(base_url=GOOGLE)
MODEL = "gemini-3.5-flash-lite"
SENTIMENT = "nlptown/bert-base-multilingual-uncased-sentiment"
model = pipeline("text-classification", model=SENTIMENT)
DREMPEL = 0.8


class Toon(BaseModel):
    toon: str
    door: str
    confidence: float


def kans_positief(tekst):
    kansen = model(tekst, top_k=None)
    positief = 0
    for kans in kansen:
        if kans["label"] in ["4 stars", "5 stars"]:
            positief = positief + kans["score"]
    return positief


def vraag_llm(tekst):
    vraag = "Is dit bericht positief of negatief? "
    vraag = vraag + "Antwoord met één woord.\n\n" + tekst
    antwoord = llm.chat.completions.create(
        model=MODEL,
        messages=[{"role": "user", "content": vraag}],
    )
    return antwoord.choices[0].message.content.lower().strip(" .")


def bepaal_toon(tekst):
    positief = kans_positief(tekst)
    confidence = round(max(positief, 1 - positief), 2)
    if confidence < DREMPEL:
        return Toon(toon=vraag_llm(tekst), door="LLM",
                    confidence=confidence)
    toon = "negatief"
    if positief > 0.5:
        toon = "positief"
    return Toon(toon=toon, door="lokaal", confidence=confidence)
