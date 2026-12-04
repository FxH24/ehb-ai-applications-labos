from hulp import probeer
from tools import MODEL, TOOLS, llm, voer_uit

MAX_STAPPEN = 5

SYSTEEM = """Je bent de helpdesk van een fietsenwinkel.
Zoek bestellingen en de regels van de winkel op met de
tools. Verzin niets. Antwoord in de taal van de klant,
in een of twee zinnen."""


def agent(vraag):
    berichten = [{"role": "system", "content": SYSTEEM},
                 {"role": "user", "content": vraag}]
    for stap in range(MAX_STAPPEN):
        antwoord = llm.chat.completions.create(
            model=MODEL, messages=berichten, tools=TOOLS)
        bericht = antwoord.choices[0].message
        berichten.append(bericht)
        if not bericht.tool_calls:
            return bericht.content
        for call in bericht.tool_calls:
            berichten.append({"role": "tool",
                              "tool_call_id": call.id,
                              "content": voer_uit(call)})
    return None


probeer(agent)
