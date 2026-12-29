"""Grafo "carica e riassumi": prepara -> estrai -> raggruppa -> componi -> valida.

I file sono numerati 0, 1, 2… nell'ordine in cui arrivano: sono gli stessi indici
che la bozza usa in `fonti` e `immagine`, e che l'app ritrova nella sua lista di
file. Il testo incollato, se c'è, prende il numero dopo l'ultimo file: così non
ruba un indice a nessuno, e `immagine` non può puntarci perché non è un'immagine.
"""
import base64, concurrent.futures, datetime, json
from typing import Any, Callable, Dict, List, TypedDict

from langgraph.graph import END, START, StateGraph

from . import audio as AU, bozza, claude, config, costi, lingua as LG, prompt, schemi
from .claude import ErroreModello

TIPI_IMG = ("image/jpeg", "image/png", "image/gif", "image/webp")
TIPI_AUDIO = ("audio/mpeg", "audio/mp3", "audio/mp4", "audio/wav", "audio/x-wav", "audio/webm",
              "audio/ogg", "audio/flac", "audio/x-m4a", "video/mp4", "video/webm")
CODE_AUDIO = (".mp3", ".m4a", ".wav", ".webm", ".ogg", ".flac", ".mp4", ".mpga", ".mpeg")

class Annullato(Exception):
    """L'ha fermata chi stava caricando."""

class StatoIngest(TypedDict, total=False):
    arrivati: List[dict]        # [{nome, media, dati}]
    testo: str
    contesto: List[dict]
    vista: str
    pezzi: List[dict]
    appunti: List[dict]
    piano: Dict[str, Any]
    bozza: Dict[str, Any]
    errori: List[str]
    giri: int
    costo: float
    potata: bool
    errore: Any

def vista_di_oggi(lingua=""):
    """Il nome di ripiego della vista, quando non se ne chiede uno.

    Segue la lingua dei file come tutto il resto: una bacheca in inglese
    con dentro una vista che si chiama "Importati" si vede subito, ed e'
    la prima cosa che si legge in cima alla pagina. Se la lingua non si
    capisce resta l'inglese, che e' quella con cui l'app parte.
    """
    d = datetime.date.today()
    testa = "Importati" if lingua == "italiano" else "Imported"
    return "%s – %02d/%02d" % (testa, d.day, d.month)

def tipo_di(media, nome):
    m, n = (media or "").lower(), (nome or "").lower()
    if m in TIPI_IMG: return "immagine"
    if m == "application/pdf" or n.endswith(".pdf"): return "pdf"
    if m in TIPI_AUDIO or n.endswith(CODE_AUDIO): return "audio"
    if n.endswith((".vtt", ".srt")): return "trascrizione"
    return "testo"

def pagine_pdf(dati):
    """Quante pagine ha un PDF. 0 se non si riesce a leggerlo."""
    try:
        import io, pypdf
        return len(pypdf.PdfReader(io.BytesIO(dati)).pages)
    except Exception:
        return 0

def _blocchi(p):
    if p["tipo"] in ("immagine", "pdf"):
        b64 = base64.b64encode(p["dati"]).decode("ascii")
        if p["tipo"] == "immagine":
            return [{"type": "image", "source": {"type": "base64", "media_type": p["media"], "data": b64}}]
        return [{"type": "document", "source": {"type": "base64", "media_type": "application/pdf", "data": b64}}]
    return [{"type": "text", "text": p["testo"]}]

IN_CHE_LINGUA = {
    "italiano": "I file sono in italiano: scrivi in italiano.",
    "inglese": "I file sono in inglese: scrivi in inglese, non in italiano.",
    "": "Guarda tu in che lingua sono i file e scrivi in quella.",
}


def _system(sez, nome, valori):
    """Le istruzioni di un nodo, con davanti quelle che valgono per tutti."""
    testo = sez[nome]
    comune = sez.get("_comune")
    if comune:
        testo = comune + "\n\n" + testo
    return prompt.riempi(testo, valori)


def _lingua_dei_pezzi(stato):
    """La lingua dei file di questo giro, per i nodi che riscrivono.

    I PDF e le immagini qui non hanno testo - vanno al modello come
    allegati - quindi contano solo quelli che ce l'hanno. Se non ne resta
    nessuno si torna "" e decide il modello, che il file ce l'ha davanti.
    """
    return LG.di_piu([p.get("testo") or "" for p in (stato.get("pezzi") or [])])


def nodo_prepara(stato: StatoIngest) -> StatoIngest:
    pezzi = []
    for i, f in enumerate(stato.get("arrivati") or []):
        tipo = tipo_di(f.get("media"), f.get("nome"))
        p = {"indice": i, "nome": f.get("nome") or ("file " + str(i)), "tipo": tipo,
             "media": f.get("media") or "", "dati": f.get("dati") or b""}
        if tipo in ("testo", "trascrizione"):
            p["testo"] = p["dati"].decode("utf-8", "replace")[:config.MAX_TESTO]
            if not p["testo"].strip(): continue           # un file vuoto non si manda a pagamento
        p["blocchi"] = [] if tipo == "audio" else _blocchi(p)   # l'audio li prende da trascrivi
        pezzi.append(p)
    incollato = (stato.get("testo") or "").strip()[:config.MAX_TESTO]
    if incollato:
        i = len(stato.get("arrivati") or [])              # dopo l'ultimo file, così non ruba un indice
        pezzi.append({"indice": i, "nome": "testo incollato", "tipo": "testo", "media": "",
                      "testo": incollato, "blocchi": [{"type": "text", "text": incollato}]})
    # il nome di ripiego si decide qui, che e' dove i testi dei file ci sono
    # gia' tutti: piu' avanti il nodo che scrive vede solo quello che resta.
    return {"pezzi": pezzi, "giri": 0, "costo": 0.0,
            "vista": ((stato.get("vista") or "").strip()[:30]
                      or vista_di_oggi(LG.di_piu([p.get("testo") or "" for p in pezzi])))}

def nodo_trascrivi(stato: StatoIngest, trascrivi: Callable, avvisa: Callable) -> StatoIngest:
    """Le registrazioni diventano testo, poi proseguono come un file di testo qualsiasi.

    Tengono il loro numero: `fonti` deve continuare a puntare alla registrazione.
    """
    pezzi = stato.get("pezzi") or []
    da_fare = [p for p in pezzi if p["tipo"] == "audio"]
    if not da_fare:
        return {}
    totale, costo, guaio = len(da_fare), 0.0, None
    esiti = list(_pool(da_fare, lambda p: _prova(lambda x: trascrivi(x["nome"], x["media"], x["dati"]), p)))
    fatto, riuscite = 0, {}
    for p, esito in zip(da_fare, esiti):
        fatto += 1
        avvisa("trascrivi", {"fatto": fatto, "totale": totale})
        if isinstance(esito, Exception):
            guaio = guaio or esito                         # una registrazione muta non ferma gli altri file
            continue
        testo, secondi = esito
        costo += costi.euro_audio(secondi)
        riuscite[p["indice"]] = (str(testo)[:config.MAX_TESTO], secondi)
    tenuti = []
    for p in pezzi:
        if p["tipo"] != "audio":
            tenuti.append(p); continue
        if p["indice"] not in riuscite: continue
        p["tipo"] = "trascrizione"
        p["testo"] = riuscite[p["indice"]][0]
        p["blocchi"] = [{"type": "text", "text": p["testo"]}]
        tenuti.append(p)
    fuori = {"pezzi": tenuti, "costo": stato.get("costo", 0.0) + costo}
    if not tenuti:
        fuori["errore"] = guaio or ErroreModello("nessuna registrazione si è lasciata trascrivere", 0.0, "audio")
    return fuori

def _pool(roba, fn):
    with concurrent.futures.ThreadPoolExecutor(max_workers=min(4, len(roba))) as pool:
        return list(pool.map(fn, roba))

def nodo_estrai(stato: StatoIngest, chiedi: Callable, avvisa: Callable) -> StatoIngest:
    pezzi, sez = stato.get("pezzi") or [], prompt.sezioni("ingest")
    if not pezzi:
        return {"appunti": [], "errore": ErroreModello("nessun file da leggere", 0.0, "vuoto")}
    totale, costo, appunti, guaio = len(pezzi), 0.0, [], None

    def uno(p):
        system = _system(sez, "estrai", {
            "indice": str(p["indice"]), "tipo": p["tipo"],
            "lingua": IN_CHE_LINGUA[LG.qual_e(p.get("testo") or "")]})
        modello = config.MODEL_VISION if p["tipo"] in ("immagine", "pdf") else config.MODEL_FAST
        return chiedi(modello, system, [{"role": "user", "content": p["blocchi"]}], schemi.APPUNTI)

    fatti = 0
    for p, esito in zip(pezzi, _pool(pezzi, lambda x: _prova(uno, x))):
        fatti += 1
        avvisa("estrai", {"fatto": fatti, "totale": totale})
        if isinstance(esito, Exception):
            guaio = guaio or esito
            costo += getattr(esito, "costo", 0.0)
            continue                                       # un file illeggibile non ferma gli altri
        d, c = esito
        costo += c
        for a in (d.get("appunti") or []):
            if isinstance(a, dict) and str(a.get("titolo") or "").strip():
                a["fonte"] = p["indice"]
                a["e_immagine"] = p["tipo"] == "immagine"
                appunti.append(a)
    speso = stato.get("costo", 0.0) + costo                # trascrivi può aver già speso
    if not appunti:
        return {"appunti": [], "costo": speso,
                "errore": guaio or ErroreModello("nei file non c'era niente da tenere", 0.0, "vuoto")}
    return {"appunti": appunti, "costo": speso}

def _prova(fn, x):
    try: return fn(x)
    except Exception as e: return e

def _appunti_a_testo(appunti, con_dettagli):
    righe = []
    for i, a in enumerate(appunti):
        riga = "%d. [%s] %s — %s (file %s)" % (i, a.get("argomento", ""), a.get("titolo", ""),
                                               a.get("descrizione", ""), a.get("fonte"))
        if con_dettagli:
            for punto in (a.get("punti") or [])[:4]:
                riga += "\n   · " + str(punto)
            if str(a.get("citazione") or "").strip():
                riga += "\n   da riportare esatto: " + str(a["citazione"])[:600]
            if a.get("immagine_utile") and a.get("e_immagine"):
                riga += "\n   (il file %s è un'immagine da allegare)" % a.get("fonte")
        righe.append(riga)
    return "\n".join(righe)

def nodo_raggruppa(stato: StatoIngest, chiedi: Callable) -> StatoIngest:
    sez = prompt.sezioni("ingest")
    system = _system(sez, "raggruppa", {
        "contesto": prompt.contesto_a_testo(stato.get("contesto")),
        "lingua": IN_CHE_LINGUA[_lingua_dei_pezzi(stato)]})
    utente = "Appunti:\n" + _appunti_a_testo(stato.get("appunti") or [], False)
    try:
        piano, costo = chiedi(config.MODEL_MAIN, system, [{"role": "user", "content": utente}], schemi.RAGGRUPPA)
    except ErroreModello as e:
        return {"costo": stato.get("costo", 0.0) + e.costo, "errore": e}
    return {"piano": piano, "costo": stato.get("costo", 0.0) + costo}

def nodo_componi(stato: StatoIngest, chiedi: Callable) -> StatoIngest:
    sez = prompt.sezioni("ingest")
    prima = stato.get("errori") or []
    system = _system(sez, "componi", {
        "lingua": IN_CHE_LINGUA[_lingua_dei_pezzi(stato)],
        "nome_vista": stato.get("vista") or vista_di_oggi(_lingua_dei_pezzi(stato)),
        "errori_precedenti": ("\nLa bozza di prima aveva questi problemi, correggili:\n- "
                              + "\n- ".join(prima)) if prima else "",
    })
    utente = ("Appunti:\n" + _appunti_a_testo(stato.get("appunti") or [], True)
              + "\n\nCome raggrupparli:\n" + json.dumps(stato.get("piano") or {}, ensure_ascii=False))
    try:
        b, costo = chiedi(config.MODEL_MAIN, system, [{"role": "user", "content": utente}], bozza.schema_per_api())
    except ErroreModello as e:
        return {"costo": stato.get("costo", 0.0) + e.costo, "giri": stato.get("giri", 0) + 1, "errore": e}
    return {"bozza": b, "giri": stato.get("giri", 0) + 1, "costo": stato.get("costo", 0.0) + costo}

def nodo_valida(stato: StatoIngest) -> StatoIngest:
    if stato.get("errore") is not None:
        return {}
    err = bozza.errori(stato.get("bozza") or {})
    if err and stato.get("giri", 0) >= config.GIRI_VALIDA:
        potata = bozza.pota(stato.get("bozza") or {})
        return {"bozza": potata, "errori": bozza.errori(potata), "potata": True}
    return {"errori": err}

def dopo(nome, annullato):
    """Fra un nodo e l'altro si guarda se l'hanno fermata, e se c'è stato un guaio si esce."""
    def scegli(stato):
        if annullato and annullato(): raise Annullato()
        if stato.get("errore") is not None: return "fine"
        if nome == "valida":
            return "componi" if stato.get("errori") and stato.get("giri", 0) < config.GIRI_VALIDA else "fine"
        return "avanti"
    return scegli

def crea_grafo(chiedi: Callable = None, avvisa: Callable = None, annullato: Callable = None,
               trascrivi: Callable = None):
    chiedi = chiedi or claude.chiedi
    trascrivi = trascrivi or AU.trascrivi
    avvisa = avvisa or (lambda *a, **k: None)

    def fase(nome, fn):
        def nodo(stato):
            if annullato and annullato(): raise Annullato()
            avvisa(nome, None)
            return fn(stato)
        return nodo

    g = StateGraph(StatoIngest)
    g.add_node("prepara", fase("prepara", nodo_prepara))
    g.add_node("trascrivi", lambda s: nodo_trascrivi(s, trascrivi, avvisa))
    g.add_node("estrai", lambda s: nodo_estrai(s, chiedi, avvisa))
    g.add_node("raggruppa", fase("raggruppa", lambda s: nodo_raggruppa(s, chiedi)))
    g.add_node("componi", fase("componi", lambda s: nodo_componi(s, chiedi)))
    g.add_node("valida", fase("valida", nodo_valida))
    g.add_edge(START, "prepara")
    g.add_edge("prepara", "trascrivi")
    g.add_conditional_edges("trascrivi", dopo("trascrivi", annullato), {"avanti": "estrai", "fine": END})
    g.add_conditional_edges("estrai", dopo("estrai", annullato), {"avanti": "raggruppa", "fine": END})
    g.add_conditional_edges("raggruppa", dopo("raggruppa", annullato), {"avanti": "componi", "fine": END})
    g.add_edge("componi", "valida")
    g.add_conditional_edges("valida", dopo("valida", annullato), {"componi": "componi", "fine": END})
    return g.compile()
