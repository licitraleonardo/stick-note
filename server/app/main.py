"""Il backend di Stick Note: onboarding e quota.

Non conserva niente di quello che arriva: elabora in memoria e risponde.
Nei log finiscono solo numeri (token, durata, costo), mai i testi.
"""
import asyncio, json, logging, queue, threading, time
from typing import List

from fastapi import FastAPI, File, Form, Header, HTTPException, Query, Request, UploadFile, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, StreamingResponse
from pydantic import BaseModel, Field

from . import audio as AU, claude, config, costi, dettatura as D, grafo as G, ingest as I, prompt as P, schemi
from .quota import Quota

log = logging.getLogger("stick-note")

def _log_acceso():
    """Senza questo, sotto uvicorn le righe a livello INFO non si vedono:
    la radice sta a WARNING e i nostri costi e tempi sparirebbero."""
    if not logging.getLogger().handlers:
        logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    log.setLevel(logging.INFO)

class GruppoEsistente(BaseModel):
    nome: str = ""
    categorie: List[str] = Field(default_factory=list)
    titoli: List[str] = Field(default_factory=list)

class RichiestaOnboarding(BaseModel):
    ambiti: List[str] = Field(default_factory=list)
    descrizione: str = ""
    esistenti: List[GruppoEsistente] = Field(default_factory=list)

def chi(request, cliente: str) -> str:
    """Identità per la quota: l'id anonimo dell'app più l'IP.

    `request` è una Request o un WebSocket: hanno gli stessi campi che servono.
    """
    avanti = request.headers.get("x-forwarded-for", "")
    ip = (avanti.split(",")[0].strip() if avanti else "") or (request.client.host if request.client else "?")
    return f"{(cliente or '').strip()[:64]}|{ip}"

def crea_app(chiama=None, chiedi=None, trascrivi=None, detta_apri=None,
             da_deposito=None, archivio_quota=None) -> FastAPI:
    _log_acceso()
    app = FastAPI(title="Stick Note", docs_url=None, redoc_url=None)
    app.add_middleware(CORSMiddleware, allow_origins=config.ORIGINI,
                       allow_methods=["GET", "POST"], allow_headers=["*"])
    # Con un archivio il consumo finisce su disco e diventa uno storico da
    # mostrare; senza, resta in memoria e si azzera al riavvio.
    app.state.quota = Quota(archivio_quota)
    app.state.chiama = chiama                  # il grafo si monta a ogni richiesta: porta le fasi con sé
    app.state.chiedi = chiedi or claude.chiedi
    app.state.trascrivi = trascrivi or AU.trascrivi
    app.state.detta_apri = detta_apri or D.connetti   # nei test al suo posto c'e' un finto OpenAI
    # Un "deposito" e' un posto da cui prendere file senza passare dal disco di
    # chi guarda: chi monta l'app ci mette quello che ha - qui sopra c'e' Box.
    # Si chiama come da_deposito(ids, request): la richiesta c'e' perche' il
    # deposito puo' dipendere da chi chiede. Senza deposito, la richiesta che
    # ne vuole uno riceve un 503 e basta.
    app.state.da_deposito = da_deposito

    @app.get("/api/salute")
    def salute():
        return {"ok": True, "modello": config.MODEL_FAST, "chiave": bool(config.CHIAVE),
                "spesa_oggi": app.state.quota.spesa_oggi(), "tetto": config.DAILY_BUDGET_EUR}

    @app.get("/api/quota")
    def quota(request: Request, tipo: str = Query("onboarding"),
              cliente: str = Header("", alias=config.INTESTAZIONE_CLIENTE)):
        q = app.state.quota
        if tipo not in ("onboarding", "ingest", "nota"):
            raise HTTPException(400, "tipo sconosciuto")
        rimaste = 0 if q.spesa_finita() else q.rimaste(chi(request, cliente), tipo)
        return {"tipo": tipo, "rimaste": rimaste, "totale": q.totale(tipo)}

    @app.get("/api/consumi")
    def consumi(request: Request, giorni: int = Query(30),
                cliente: str = Header("", alias=config.INTESTAZIONE_CLIENTE)):
        """Quanto e' costato, giorno per giorno: il tuo consumo dentro il totale.

        Niente nomi e niente dettaglio per richiesta: a chi guarda serve sapere
        se sta per finire la benzina, non cosa ha chiesto il mese scorso.
        """
        q = app.state.quota
        return {"giorni": q.andamento(chi(request, cliente), max(1, min(90, giorni))),
                "tetto": config.DAILY_BUDGET_EUR, "oggi": q.spesa_oggi(),
                "finita": q.spesa_finita(), "libera": bool(config.QUOTA_LIBERA)}

    @app.post("/api/onboarding")
    async def onboarding(request: Request, corpo: RichiestaOnboarding,
                         cliente: str = Header("", alias=config.INTESTAZIONE_CLIENTE)):
        if not config.CHIAVE:
            raise HTTPException(503, "il server non ha una chiave API")
        if len(corpo.descrizione) > config.MAX_DESCRIZIONE:
            raise HTTPException(413, f"descrizione oltre {config.MAX_DESCRIZIONE} caratteri")
        q, id_cliente = app.state.quota, chi(request, cliente)
        if q.spesa_finita():
            raise HTTPException(429, detail={"rimaste": 0, "motivo": "tetto giornaliero"})
        if not q.prendi(id_cliente, "onboarding"):
            raise HTTPException(429, detail={"rimaste": 0, "motivo": "prove finite"})

        coda = queue.Queue()

        def lavora():
            """Il grafo gira qui, fuori dal loop: le fasi passano dalla coda."""
            partito = time.monotonic()
            costo = 0.0
            try:
                grafo = G.crea_grafo(app.state.chiama,
                                     lambda n: coda.put(("fase", {"nome": "genera", "postit": n})))
                coda.put(("fase", {"nome": "genera"}))
                out = grafo.invoke({
                    "ambiti": corpo.ambiti, "descrizione": corpo.descrizione,
                    "esistenti": [g.model_dump() for g in corpo.esistenti],
                })
                costo = out.get("costo", 0.0)
                durata = time.monotonic() - partito
                errore = out.get("errore")
                if errore is not None or out.get("errori"):
                    # niente bacheca, niente prova consumata: contro gli abusi c'è già il tetto di
                    # spesa, che si alza comunque perché i token spesi li abbiamo pagati
                    q.rendi(id_cliente, "onboarding")
                    log.warning("onboarding non riuscito in %.1fs, %.4f euro: %s", durata, costo,
                                getattr(errore, "codice", None) or out.get("errori"))
                    coda.put(("errore", {"codice": getattr(errore, "codice", None) or "bozza"}))
                    return
                b = out["bozza"]
                log.info("onboarding: %.1fs, %.4f euro, %d giri, %d gruppi, %d post-it%s", durata,
                         costo, out.get("giri", 0), len(b["gruppi"]),
                         sum(len(g["postit"]) for g in b["gruppi"]), ", potata" if out.get("potata") else "")
                coda.put(("bozza", {"bozza": b, "rimaste": q.rimaste(id_cliente, "onboarding")}))
            except Exception as e:
                q.rendi(id_cliente, "onboarding")          # colpa nostra: la prova non si consuma
                log.exception("onboarding: il grafo si è fermato")
                coda.put(("errore", {"codice": getattr(e, "codice", "modello")}))
            finally:
                q.segna_spesa(costo, id_cliente)           # i token spesi si pagano comunque
                coda.put(None)

        async def manda():
            threading.Thread(target=lavora, daemon=True).start()
            while True:
                voce = await asyncio.to_thread(coda.get)
                if voce is None: break
                yield ("event: %s\ndata: %s\n\n" % (voce[0], json.dumps(voce[1], ensure_ascii=False)))

        return StreamingResponse(manda(), media_type="text/event-stream",
                                 headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"})

    @app.post("/api/ingest")
    async def ingest(request: Request,
                     file: List[UploadFile] = File(default=[]),
                     testo: str = Form(""),
                     contesto: str = Form(""),
                     vista: str = Form(""),
                     deposito: str = Form(""),
                     cliente: str = Header("", alias=config.INTESTAZIONE_CLIENTE)):
        if not config.CHIAVE:
            raise HTTPException(503, "il server non ha una chiave API")
        if len(file) > config.MAX_FILE:
            raise HTTPException(413, "al massimo %d file" % config.MAX_FILE)
        if len(testo) > config.MAX_TESTO:
            raise HTTPException(413, "testo oltre %d caratteri" % config.MAX_TESTO)

        arrivati, totale = [], 0
        for f in file:
            dati = await f.read()
            totale += len(dati)
            if totale > config.MAX_BYTE:
                raise HTTPException(413, "oltre %d MB in tutto" % (config.MAX_BYTE // 1024 // 1024))
            arrivati.append({"nome": f.filename or "", "media": f.content_type or "", "dati": dati})
        # file scelti in un deposito: arrivano come identificativi, i byte li
        # prende chi il deposito ce l'ha. Contano nei limiti come gli altri.
        scelti = [x.strip() for x in (deposito or "").split(",") if x.strip()]
        if scelti:
            if not app.state.da_deposito:
                raise HTTPException(503, "questo server non ha un deposito da cui prendere file")
            if len(scelti) + len(arrivati) > config.MAX_FILE:
                raise HTTPException(413, "al massimo %d file" % config.MAX_FILE)
            try:
                # La richiesta serve a chi monta l'app: il deposito puo'
                # essere diverso per ognuno - il Box di chi chiede, non
                # quello di chi ospita. Chi non ne ha bisogno la ignora.
                presi = app.state.da_deposito(scelti, request)
            except Exception as e:
                raise HTTPException(502, "il deposito non risponde: %s" % e)
            for a in presi:
                totale += len(a.get("dati") or b"")
                if totale > config.MAX_BYTE:
                    raise HTTPException(413, "oltre %d MB in tutto" % (config.MAX_BYTE // 1024 // 1024))
            arrivati.extend(presi)
        if not config.OPENAI_KEY and any(I.tipo_di(a["media"], a["nome"]) == "audio" for a in arrivati):
            raise HTTPException(503, "questo server non sa trascrivere l'audio")
        for a in arrivati:
            if I.tipo_di(a["media"], a["nome"]) == "pdf":
                n = I.pagine_pdf(a["dati"])
                if n > config.MAX_PAGINE:
                    raise HTTPException(413, "«%s»: %d pagine, il massimo è %d" % (a["nome"], n, config.MAX_PAGINE))
        if not arrivati and not testo.strip():
            raise HTTPException(400, "niente da leggere")
        try:
            fuori = json.loads(contesto) if contesto.strip() else []
            if not isinstance(fuori, list): fuori = []
        except ValueError:
            fuori = []

        q, id_cliente = app.state.quota, chi(request, cliente)
        if q.spesa_finita():
            raise HTTPException(429, detail={"rimaste": 0, "motivo": "tetto giornaliero"})
        if not q.prendi(id_cliente, "ingest"):
            raise HTTPException(429, detail={"rimaste": 0, "motivo": "prove finite"})

        fermo, speso, coda = {"si": False}, {"euro": 0.0}, queue.Queue()

        def chiedi_contando(modello, system, messaggi, schema, max_tokens=None):
            try:
                d, c = app.state.chiedi(modello, system, messaggi, schema, max_tokens)
            except claude.ErroreModello as e:
                speso["euro"] += e.costo
                raise
            speso["euro"] += c
            return d, c

        def trascrivi_contando(nome, media, dati):
            """Anche i minuti di trascrizione vanno nel tetto di spesa: li paghiamo noi."""
            testo, secondi = app.state.trascrivi(nome, media, dati)
            speso["euro"] += costi.euro_audio(secondi)
            return testo, secondi

        def lavora():
            partito = time.monotonic()
            try:
                grafo = I.crea_grafo(chiedi_contando,
                                     lambda nome, dati=None: coda.put(("fase", dict(dati or {}, nome=nome))),
                                     lambda: fermo["si"], trascrivi_contando)
                out = grafo.invoke({"arrivati": arrivati, "testo": testo, "contesto": fuori, "vista": vista})
                errore = out.get("errore")
                if errore is not None or out.get("errori"):
                    raise claude.ErroreModello(str(errore or out.get("errori")), 0.0,
                                               getattr(errore, "codice", None) or "bozza")
                b = out["bozza"]
                log.info("ingest: %.1fs, %.4f euro, %d file, %d appunti, %d post-it%s",
                         time.monotonic() - partito, speso["euro"], len(arrivati), len(out.get("appunti") or []),
                         sum(len(g["postit"]) for g in b["gruppi"]), ", potata" if out.get("potata") else "")
                coda.put(("bozza", {"bozza": b}))
            except I.Annullato:
                log.info("ingest annullato dopo %.1fs, %.4f euro", time.monotonic() - partito, speso["euro"])
            except Exception as e:
                q.rendi(id_cliente, "ingest")              # niente bozza, niente prova consumata
                log.warning("ingest non riuscito in %.1fs, %.4f euro: %s",
                            time.monotonic() - partito, speso["euro"], getattr(e, "codice", None) or e)
                coda.put(("errore", {"codice": getattr(e, "codice", "modello")}))
            finally:
                q.segna_spesa(speso["euro"], id_cliente)   # i token spesi si pagano comunque
                coda.put(None)

        async def manda():
            threading.Thread(target=lavora, daemon=True).start()
            try:
                while True:
                    voce = await asyncio.to_thread(coda.get)
                    if voce is None: break
                    dati = voce[1]
                    if voce[0] == "bozza": dati = dict(dati, rimaste=q.rimaste(id_cliente, "ingest"))
                    yield ("event: %s\ndata: %s\n\n" % (voce[0], json.dumps(dati, ensure_ascii=False)))
            finally:
                fermo["si"] = True                         # se ne è andato: il grafo si ferma al prossimo nodo

        return StreamingResponse(manda(), media_type="text/event-stream",
                                 headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"})

    @app.post("/api/nota")
    async def nota(request: Request,
                   testo: str = Form(""),
                   audio: UploadFile = File(default=None),
                   cliente: str = Header("", alias=config.INTESTAZIONE_CLIENTE)):
        """Un appunto preso di fretta -> un titolo e una descrizione.

        Una chiamata sola al modello veloce, un paio di secondi: niente grafo e
        niente SSE, qui non c'e' nessuna fase da raccontare.
        """
        if not config.CHIAVE:
            raise HTTPException(503, "il server non ha una chiave API")
        if len(testo) > config.MAX_NOTA:
            raise HTTPException(413, "appunto oltre %d caratteri" % config.MAX_NOTA)
        dati = await audio.read() if audio is not None else b""
        if len(dati) > config.MAX_NOTA_BYTE:
            raise HTTPException(413, "registrazione oltre %d MB" % (config.MAX_NOTA_BYTE // 1024 // 1024))
        if dati and not config.OPENAI_KEY:
            raise HTTPException(503, "questo server non sa trascrivere l'audio")
        if not dati and not testo.strip():
            raise HTTPException(400, "niente da leggere")

        q, id_cliente = app.state.quota, chi(request, cliente)
        if q.spesa_finita():
            raise HTTPException(429, detail={"rimaste": 0, "motivo": "tetto giornaliero"})
        if not q.prendi(id_cliente, "nota"):
            raise HTTPException(429, detail={"rimaste": 0, "motivo": "prove finite"})

        partito, speso = time.monotonic(), 0.0
        try:
            detto = ""
            if dati:
                detto, secondi = await asyncio.to_thread(
                    app.state.trascrivi, audio.filename or "appunto", audio.content_type or "", dati)
                speso += costi.euro_audio(secondi)
            quello_che_dice = (detto or testo).strip()
            system, modello = P.carica("nota")
            d, costo = await asyncio.to_thread(
                app.state.chiedi, config.MODEL_FAST, system,
                [{"role": "user", "content": P.riempi(modello, {"testo": quello_che_dice})}],
                schemi.NOTA, 1200)        # fino a cinque stick, non uno
            speso += costo
        except AU.ErroreAudio as e:
            q.rendi(id_cliente, "nota")
            log.warning("nota: trascrizione non riuscita in %.1fs: %s", time.monotonic() - partito, e.codice)
            q.segna_spesa(speso, id_cliente)
            return JSONResponse(status_code=502, content={"codice": e.codice})
        except Exception as e:
            q.rendi(id_cliente, "nota")              # colpa nostra: la prova non si consuma
            log.warning("nota non riuscita in %.1fs, %.4f euro: %s",
                        time.monotonic() - partito, speso, getattr(e, "codice", None) or e)
            q.segna_spesa(speso, id_cliente)
            return JSONResponse(status_code=502, content={"codice": getattr(e, "codice", "modello")})
        q.segna_spesa(speso, id_cliente)
        note = []
        for n in (d.get("note") or [])[:schemi.MAX_NOTE]:
            titolo = str((n or {}).get("titolo") or "").strip()[:60]
            if not titolo: continue
            note.append({"titolo": titolo,
                         "descrizione": str((n or {}).get("descrizione") or "").strip()[:400]})
        if not note:
            q.rendi(id_cliente, "nota")
            return JSONResponse(status_code=502, content={"codice": "bozza"})
        log.info("nota: %.1fs, %.4f euro, %s, %d stick", time.monotonic() - partito, speso,
                 "dettata" if dati else "scritta", len(note))
        return {"note": note, "rimaste": q.rimaste(id_cliente, "nota")}

    @app.websocket("/api/dettatura")
    async def dettatura(ws: WebSocket, cliente: str = Query("")):
        """Il ponte verso la trascrizione dal vivo di OpenAI.

        L'id del cliente arriva come parametro e non come intestazione: un
        WebSocket aperto dal browser non puo' portare intestazioni sue.
        """
        if not D.origine_ammessa(ws.headers.get("origin")):
            await ws.close(code=1008)                 # vedi D.origine_ammessa: qui il CORS non vale
            return
        q, id_cliente = app.state.quota, chi(ws, cliente)
        if not config.OPENAI_KEY:
            await ws.accept(); await ws.send_json({"t": "err", "codice": "senza-chiave"})
            await ws.close(code=1011); return
        if q.spesa_finita():
            await ws.accept(); await ws.send_json({"t": "err", "codice": "tetto"})
            await ws.close(code=1013); return
        if not q.prendi(id_cliente, "dettatura"):
            await ws.accept(); await ws.send_json({"t": "err", "codice": "prove-finite"})
            await ws.close(code=1013); return

        await ws.accept()
        # "taglio": i byte al momento dell'ultimo commit. Serve a non mandare mai un
        # commit a vuoto: OpenAI risponderebbe con un errore, e per il browser un
        # errore vuol dire "la dettatura e' finita".
        # "attesa": abbiamo chiesto una trascrizione definitiva e vale aspettarla.
        partito = time.monotonic()
        conto = {"byte": 0, "taglio": 0, "chiuso": False, "attesa": False}
        try:
            oa = await app.state.detta_apri()
        except D.ErroreDettatura as e:
            q.rendi(id_cliente, "dettatura")           # colpa nostra: la prova non si consuma
            log.warning("dettatura: non si apre (%s)", e.codice)
            await ws.send_json({"t": "err", "codice": e.codice}); await ws.close(code=1011); return

        async def taglia():
            """Chiude il turno, ma solo se c'e' audio nuovo da chiudere."""
            if conto["byte"] <= conto["taglio"]: return
            conto["taglio"] = conto["byte"]
            conto["attesa"] = True
            await oa.send(D.COMMIT)

        async def dal_browser():
            while True:
                try:
                    m = json.loads(await ws.receive_text())
                except (WebSocketDisconnect, RuntimeError, ValueError):
                    conto["chiuso"] = True; return
                t = m.get("t")
                if t == "a":
                    b64 = m.get("b") or ""
                    conto["byte"] += len(b64) // 4 * 3 - b64.count("=")
                    if D.secondi(conto["byte"]) > config.MAX_DETTATURA_SEC:
                        await taglia()
                        await ws.send_json({"t": "fine", "motivo": "limite"})
                        conto["chiuso"] = True; return
                    await oa.send(D.messaggio_audio(b64))
                elif t == "taglia":
                    # Chiude il turno in corso e lascia aperta la sessione: il pezzo
                    # detto fin qui torna come definitiva e le parole dopo nascono su
                    # un item nuovo. Il browser lo chiede quando metti in pausa e
                    # quando correggi la casella a mano: senza, con turn_detection a
                    # null l'item resta uno solo per tutta la dettatura.
                    await taglia()
                elif t == "stop":
                    await taglia(); conto["chiuso"] = True; return

        async def da_openai():
            async for grezzo in oa:
                try:
                    ev = json.loads(grezzo)
                except ValueError:
                    continue
                fuori = D.traduci(ev)
                if not fuori: continue
                await ws.send_json(fuori)
                if fuori["t"] in ("f", "err"): conto["attesa"] = False
                # dopo il commit la definitiva e' l'ultima cosa che ci serve
                if fuori["t"] in ("f", "err") and conto["chiuso"]: return

        try:
            a = asyncio.create_task(dal_browser()); b = asyncio.create_task(da_openai())
            fatti, restano = await asyncio.wait({a, b}, return_when=asyncio.FIRST_COMPLETED)
            if a in fatti and b not in fatti and conto["attesa"]:
                # il browser ha finito: lascio a OpenAI il tempo di mandare la definitiva.
                # Senza "attesa" non c'e' niente da aspettare (commit mai mandato, o
                # l'ultimo pezzo era gia' stato chiuso da un taglio): si chiude subito.
                try:
                    await asyncio.wait_for(b, timeout=config.TIMEOUT_DETTATURA)
                except (asyncio.TimeoutError, Exception):
                    pass
            for t in (a, b):
                if not t.done(): t.cancel()
        finally:
            speso = D.spesa(conto["byte"])
            q.segna_spesa(speso, id_cliente)
            log.info("dettatura: %.1fs di collegamento, %.1fs di audio, %.4f euro",
                     time.monotonic() - partito, D.secondi(conto["byte"]), speso)
            try: await oa.close()
            except Exception: pass
            try: await ws.close()
            except Exception: pass

    return app

app = crea_app()
