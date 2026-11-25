"""Il backend di Stick Note: onboarding e quota.

Non conserva niente di quello che arriva: elabora in memoria e risponde.
Nei log finiscono solo numeri (token, durata, costo), mai i testi.
"""
import logging, time
from typing import List

from fastapi import FastAPI, Header, HTTPException, Query, Request
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from . import config, grafo as G
from .quota import Quota

log = logging.getLogger("stick-note")

class GruppoEsistente(BaseModel):
    nome: str = ""
    categorie: List[str] = Field(default_factory=list)
    titoli: List[str] = Field(default_factory=list)

class RichiestaOnboarding(BaseModel):
    ambiti: List[str] = Field(default_factory=list)
    descrizione: str = ""
    esistenti: List[GruppoEsistente] = Field(default_factory=list)

def chi(request: Request, cliente: str) -> str:
    """Identità per la quota: l'id anonimo dell'app più l'IP."""
    avanti = request.headers.get("x-forwarded-for", "")
    ip = (avanti.split(",")[0].strip() if avanti else "") or (request.client.host if request.client else "?")
    return f"{(cliente or '').strip()[:64]}|{ip}"

def crea_app(chiama=None) -> FastAPI:
    app = FastAPI(title="Stick Note", docs_url=None, redoc_url=None)
    app.add_middleware(CORSMiddleware, allow_origins=config.ORIGINI,
                       allow_methods=["GET", "POST"], allow_headers=["*"])
    app.state.quota = Quota()
    app.state.grafo = G.crea_grafo(chiama)

    @app.get("/api/salute")
    def salute():
        return {"ok": True, "modello": config.MODEL_FAST, "chiave": bool(config.CHIAVE),
                "spesa_oggi": app.state.quota.spesa_oggi(), "tetto": config.DAILY_BUDGET_EUR}

    @app.get("/api/quota")
    def quota(request: Request, tipo: str = Query("onboarding"),
              cliente: str = Header("", alias=config.INTESTAZIONE_CLIENTE)):
        q = app.state.quota
        if tipo not in ("onboarding", "ingest"):
            raise HTTPException(400, "tipo sconosciuto")
        rimaste = 0 if q.spesa_finita() else q.rimaste(chi(request, cliente), tipo)
        return {"tipo": tipo, "rimaste": rimaste, "totale": q.totale(tipo)}

    @app.post("/api/onboarding")
    def onboarding(request: Request, corpo: RichiestaOnboarding,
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

        partito = time.monotonic()
        try:
            out = app.state.grafo.invoke({
                "ambiti": corpo.ambiti, "descrizione": corpo.descrizione,
                "esistenti": [g.model_dump() for g in corpo.esistenti],
            })
        except Exception:
            q.rendi(id_cliente, "onboarding")              # colpa nostra: la prova non si consuma
            log.exception("onboarding: il grafo si è fermato")
            raise HTTPException(502, "generazione non riuscita")
        q.segna_spesa(out.get("costo", 0.0))
        durata = time.monotonic() - partito

        errore = out.get("errore")
        if errore is not None or out.get("errori"):
            # niente bacheca, niente prova consumata: contro gli abusi c'è già il tetto di spesa,
            # che si alza comunque perché i token spesi li abbiamo pagati
            q.rendi(id_cliente, "onboarding")
            log.warning("onboarding non riuscito in %.1fs, %.4f euro: %s", durata, out.get("costo", 0.0),
                        getattr(errore, "codice", None) or out.get("errori"))
            raise HTTPException(502, "il modello non ha prodotto una bozza valida")

        b = out["bozza"]
        log.info("onboarding: %.1fs, %.4f euro, %d giri, %d gruppi, %d post-it%s", durata,
                 out.get("costo", 0.0), out.get("giri", 0), len(b["gruppi"]),
                 sum(len(g["postit"]) for g in b["gruppi"]), ", potata" if out.get("potata") else "")
        return {"bozza": b, "rimaste": q.rimaste(id_cliente, "onboarding")}

    return app

app = crea_app()
