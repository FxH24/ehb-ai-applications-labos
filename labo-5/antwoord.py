import numpy as np
from openai import OpenAI
from pydantic import BaseModel

from hulp import bewaarde_vectoren, stukken

# RAG uit labo 3: zoek het best passende stuk met
# embeddings, en laat de LLM ermee antwoorden.
GOOGLE = "https://generativelanguage.googleapis.com/v1beta/openai/"
llm = OpenAI(base_url=GOOGLE)
MODEL = "gemini-3.5-flash-lite"
OLLAMA = "http://localhost:11434/v1"
embedder = OpenAI(base_url=OLLAMA, api_key="ollama")
EMBEDDING_MODEL = "embeddinggemma"
DREMPEL = 0.5

PROMPT = """Je schrijft een antwoord op de vraag van een klant
van een fietsenwinkel. Gebruik alleen de informatie
hieronder. Antwoord in de taal van de vraag, in een of
twee zinnen. Staat het antwoord er niet in, geef dan null.

Informatie: {stuk}

Vraag: {vraag}"""


# Het schema voor de LLM.
class Antwoord(BaseModel):
    antwoord: str | None


# Het antwoord, met het stuk waarop het steunt.
class Voorstel(BaseModel):
    antwoord: str | None
    bron: str | None
    score: float


def embeddings(teksten):
    antwoord = embedder.embeddings.create(model=EMBEDDING_MODEL,
                                          input=teksten)
    return [np.array(d.embedding) for d in antwoord.data]


def gelijkenis(x, y):
    return float(x @ y / (np.linalg.norm(x) * np.linalg.norm(y)))


vectoren = bewaarde_vectoren(embeddings, EMBEDDING_MODEL)


def zoek(vraag):
    v = embeddings([vraag])[0]
    scores = []
    for vector in vectoren:
        scores.append(gelijkenis(vector, v))
    beste = scores.index(max(scores))
    if scores[beste] < DREMPEL:
        return None, scores[beste]
    return stukken[beste], scores[beste]


def stel_antwoord_voor(tekst):
    stuk, score = zoek(tekst)
    if stuk is None:
        return Voorstel(antwoord=None, bron=None, score=score)
    prompt = PROMPT.format(stuk=stuk, vraag=tekst)
    antwoord = llm.chat.completions.parse(
        model=MODEL,
        messages=[{"role": "user", "content": prompt}],
        response_format=Antwoord,
    )
    geschreven = antwoord.choices[0].message.parsed
    return Voorstel(antwoord=geschreven.antwoord, bron=stuk,
                    score=score)
