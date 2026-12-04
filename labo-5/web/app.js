// De inbox en het gekozen ticket. Bij een fout: een melding
// voor de medewerker, de details in de console.

const TEAMS = {
  facturatie: "Boekhouding",
  levering: "Logistiek",
  defect: "Werkplaats",
  account: "Klantendienst",
  verhuur: "Verhuur",
};

const TALEN = { nl: "Nederlands", fr: "Frans" };

const lijst = document.querySelector("#tickets");
const detail = document.querySelector("#detail");
let tickets = [];
let gekozen = null;

// Maakt een HTML-element met tekst erin.
function element(tag, tekst, klasse) {
  const el = document.createElement(tag);
  if (tekst !== undefined && tekst !== null) el.textContent = tekst;
  if (klasse) el.className = klasse;
  return el;
}

// Een datum als "11 december 2026".
function datum(tekst) {
  return new Date(tekst).toLocaleDateString("nl-BE", { day: "numeric", month: "long", year: "numeric" });
}

async function laadInbox() {
  try {
    const antwoord = await fetch("/tickets");
    if (!antwoord.ok) throw new Error(`GET /tickets: ${antwoord.status}`);
    tickets = await antwoord.json();
  } catch (fout) {
    console.error(fout);
    lijst.replaceChildren(element("li", "De inbox kon niet geladen worden. Herlaad de pagina.", "fout"));
    return;
  }
  toonLijst();
}

function kies(ticket) {
  gekozen = ticket;
  toonLijst();
  toonDetail(ticket);
}

// Roept /analyse op voor het ticket en toont het resultaat.
async function analyseer(ticket) {
  ticket.fout = null;
  toonDetail(ticket, "Bezig met analyseren…");
  try {
    const antwoord = await fetch(`/analyse?tekst=${encodeURIComponent(ticket.tekst)}`);
    if (!antwoord.ok) throw new Error(`/analyse: ${antwoord.status} ${await antwoord.text()}`);
    ticket.analyse = await antwoord.json();
  } catch (fout) {
    console.error(fout);
    ticket.fout = "De analyse is niet gelukt. Probeer het over een minuut opnieuw, of behandel het ticket zelf.";
  }
  if (gekozen === ticket) toonDetail(ticket);
}

function toonLijst() {
  lijst.replaceChildren();
  for (const ticket of tickets) {
    const li = element("li", null, ticket === gekozen ? "gekozen" : "");
    li.append(element("strong", ticket.afzender), " ", element("small", ticket.tekst));
    if (ticket.status) li.append(element("small", ticket.status));
    li.addEventListener("click", () => kies(ticket));
    lijst.append(li);
  }
}

// Een tabel met de toon en de kenmerken.
function kenmerken(data) {
  const v = data.kenmerken;
  const t = data.toon;
  const rij = [
    ["Team", TEAMS[v.categorie] ?? v.categorie],
    ["Taal", TALEN[v.taal] ?? v.taal],
    ["Toon", t.toon],
    ["Klant", v.klantnummer],
    ["Factuur", v.factuurnummer],
  ];
  const tabel = element("table");
  const kop = tabel.createTHead().insertRow();
  const waarden = tabel.createTBody().insertRow();
  for (const [naam, waarde] of rij) {
    kop.append(element("th", naam));
    waarden.insertCell().textContent = waarde ?? "—";
  }
  if (t.toon === "negatief") waarden.cells[2].className = "negatief";
  const door = t.door === "LLM" ? "het taalmodel" : "het sentimentmodel";
  waarden.cells[2].title = `Ingeschat door ${door}, ${Math.round(t.confidence * 100)}% zeker`;
  return tabel;
}

// Het antwoordvak met het voorstel, de stappen of de bron,
// en de knoppen. Het vak staat er ook zonder analyse.
function antwoord(ticket) {
  const voorstel = ticket.analyse?.voorstel;
  const team = TEAMS[ticket.analyse?.kenmerken.categorie];
  const blok = element("article");
  blok.append(element("header", `Antwoord aan ${ticket.afzender}`));
  const tekstvak = element("textarea");
  tekstvak.rows = 4;
  if (ticket.antwoord) {
    blok.append(element("p", "Dit antwoord is verstuurd."));
    tekstvak.value = ticket.antwoord;
  } else if (voorstel?.antwoord) {
    blok.append(element("p", "Voorstel van AI. Lees het na en pas het aan voor je het verstuurt."));
    tekstvak.value = voorstel.antwoord;
  } else if (voorstel) {
    blok.append(element("p", "Geen voorstel gevonden. Schrijf zelf een antwoord, of stuur het ticket door."));
  }
  blok.append(tekstvak);
  if (voorstel?.stappen?.length) {
    blok.append(element("small", "Opgezocht voor dit voorstel:"));
    blok.append(stappen(voorstel.stappen));
  } else if (voorstel?.bron) {
    blok.append(element("small", "Gebaseerd op deze alinea uit de kennisbank:"));
    blok.append(element("blockquote", voorstel.bron));
  }
  const verstuur = element("button", "Versturen");
  verstuur.onclick = () => {
    if (tekstvak.value.trim()) handelAf(ticket, "beantwoord", tekstvak.value);
    else tekstvak.focus();
  };
  blok.append(verstuur);
  if (team) {
    const door = element("button", `Doorsturen naar ${team}`, "secondary");
    door.onclick = () => handelAf(ticket, `naar ${team}`, null);
    blok.append(" ", door);
  }
  return blok;
}

// De stappen van de agent als lijst.
function stappen(lijst) {
  const ol = element("ol", null, "stappen");
  for (const stap of lijst) {
    const [wat, gevonden] = beschrijf(stap);
    const li = element("li", wat);
    const klein = element("small", gevonden);
    klein.title = gevonden;
    li.append(klein);
    ol.append(li);
  }
  return ol;
}

// Een stap als twee teksten: wat de agent deed, en het resultaat.
function beschrijf(stap) {
  const { tool, argumenten, resultaat } = stap;
  if (tool === "zoek_in_kennisbank") {
    return [`In de kennisbank gezocht: "${argumenten.vraag}"`, resultaat?.tekst ?? "Niets gevonden."];
  }
  const wat = tool === "annuleer_bestelling"
    ? `Bestelling ${argumenten.bestelnummer} annuleren`
    : `Bestelling ${argumenten.bestelnummer} opgezocht`;
  if (!resultaat) return [wat, "Geen bestelling met dit nummer."];
  const levering = resultaat.leverdatum ? `, levering ${datum(resultaat.leverdatum)}` : "";
  return [wat, `${resultaat.artikels.join(", ")}: ${resultaat.status}${levering}`];
}

// POST /tickets/{id}: de status, het antwoord en het voorstel.
async function handelAf(ticket, status, antwoord) {
  const voorstel = ticket.analyse?.voorstel?.antwoord ?? null;
  try {
    const resultaat = await fetch(`/tickets/${ticket.id}`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ status, antwoord, voorstel }),
    });
    if (!resultaat.ok) throw new Error(`POST /tickets/${ticket.id}: ${resultaat.status}`);
  } catch (fout) {
    console.error(fout);
    detail.append(element("p", "Niet bewaard. Probeer het opnieuw.", "fout"));
    return;
  }
  ticket.status = status;
  ticket.antwoord = antwoord;
  toonLijst();
  toonDetail(ticket);
}

function toonDetail(ticket, melding) {
  detail.replaceChildren(element("h2", ticket.afzender));
  if (ticket.analyse) detail.append(kenmerken(ticket.analyse));
  detail.append(element("blockquote", ticket.tekst));
  if (ticket.status) detail.append(element("p", `Status: ${ticket.status}`));
  if (melding) {
    detail.append(element("p", melding));
    return;
  }
  if (ticket.fout) detail.append(element("p", ticket.fout, "fout"));
  const knop = element("button", "Analyseer");
  if (ticket.fout) {
    knop.textContent = "Opnieuw proberen";
  } else if (ticket.analyse) {
    knop.textContent = "Opnieuw analyseren";
    knop.className = "secondary";
  }
  knop.onclick = () => analyseer(ticket);
  detail.append(knop);
  if (ticket.analyse || ticket.fout) detail.append(antwoord(ticket));
}

laadInbox();
