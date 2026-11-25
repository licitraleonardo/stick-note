"""Il grafo "carica e riassumi" e il suo endpoint SSE, con risposte registrate."""
import io, json

import pytest
from fastapi.testclient import TestClient

from app import bozza, config, ingest as I, schemi
from app.claude import ErroreModello
from app.main import crea_app

CLIENTE = {config.INTESTAZIONE_CLIENTE: "prova-ingest"}
TESTO = ("file", ("appunti.txt", b"due righe di appunti", "text/plain"))
IMG = ("file", ("schema.png", b"\x89PNG finto", "image/png"))


@pytest.fixture
def con_chiave(monkeypatch):
    monkeypatch.setattr(config, "CHIAVE", "finta-per-i-test")


def esegui(chiedi, arrivati=None, testo="", **extra):
    eventi = []
    stato = {"arrivati": arrivati if arrivati is not None else [
        {"nome": "a.txt", "media": "text/plain", "dati": b"ciao"}], "testo": testo}
    stato.update(extra)
    g = I.crea_grafo(chiedi, lambda nome, dati=None: eventi.append((nome, dati)))
    return g.invoke(stato), eventi


# ---------------- prepara ----------------

def test_riconosce_i_tipi():
    assert I.tipo_di("image/png", "a.png") == "immagine"
    assert I.tipo_di("application/pdf", "b.pdf") == "pdf"
    assert I.tipo_di("", "c.pdf") == "pdf"                 # anche solo dall'estensione
    assert I.tipo_di("", "d.vtt") == "trascrizione"
    assert I.tipo_di("text/plain", "e.txt") == "testo"


def test_il_testo_incollato_prende_il_numero_dopo_i_file():
    s = I.nodo_prepara({"arrivati": [{"nome": "a.png", "media": "image/png", "dati": b"x"},
                                     {"nome": "b.txt", "media": "text/plain", "dati": b"ciao"}],
                        "testo": "appunti a mano"})
    assert [p["indice"] for p in s["pezzi"]] == [0, 1, 2]
    assert s["pezzi"][2]["nome"] == "testo incollato"      # non ruba l'indice di un file


def test_un_file_di_testo_vuoto_non_si_manda():
    s = I.nodo_prepara({"arrivati": [{"nome": "vuoto.txt", "media": "text/plain", "dati": b"   \n"}]})
    assert s["pezzi"] == []


def test_la_vista_si_chiama_importati_col_giorno():
    s = I.nodo_prepara({"arrivati": [{"nome": "a.txt", "media": "text/plain", "dati": b"ciao"}]})
    assert s["vista"].startswith("Importati – ")
    scelta = I.nodo_prepara({"arrivati": [], "testo": "x", "vista": "La mia vista"})
    assert scelta["vista"] == "La mia vista"


# ---------------- estrai ----------------

def test_un_file_alla_volta_col_modello_giusto(chiedi_finto):
    chiedi = chiedi_finto()
    out, eventi = esegui(chiedi, arrivati=[
        {"nome": "a.txt", "media": "text/plain", "dati": b"ciao"},
        {"nome": "b.png", "media": "image/png", "dati": b"x"}])
    per_file = {c["indice"]: c["modello"] for c in chiedi.chiamate if c["schema"] is schemi.APPUNTI}
    assert per_file == {0: config.MODEL_FAST, 1: config.MODEL_VISION}
    fasi = [(n, d) for n, d in eventi if n == "estrai"]
    assert [d["fatto"] for n, d in fasi] == [1, 2] and fasi[0][1]["totale"] == 2


def test_raggruppa_e_componi_usano_il_modello_principale(chiedi_finto):
    chiedi = chiedi_finto()
    esegui(chiedi)
    grossi = [c for c in chiedi.chiamate if c["schema"] is not schemi.APPUNTI]
    assert [c["modello"] for c in grossi] == [config.MODEL_MAIN, config.MODEL_MAIN]


def test_ogni_appunto_si_ricorda_da_che_file_viene(chiedi_finto):
    out, _ = esegui(chiedi_finto(), arrivati=[
        {"nome": "a.txt", "media": "text/plain", "dati": b"ciao"},
        {"nome": "b.txt", "media": "text/plain", "dati": b"ciao"}], testo="e questo")
    assert [a["fonte"] for a in out["appunti"]] == [0, 1, 2]


def test_un_file_illeggibile_non_ferma_gli_altri(chiedi_finto):
    chiedi = chiedi_finto(guai={0: ErroreModello("rifiutato", 0.001, "rifiuto")})
    out, _ = esegui(chiedi, arrivati=[
        {"nome": "a.txt", "media": "text/plain", "dati": b"ciao"},
        {"nome": "b.txt", "media": "text/plain", "dati": b"ciao"}])
    assert len(out["appunti"]) == 1                        # l'altro file è passato lo stesso
    assert out["appunti"][0]["fonte"] == 1
    assert not out.get("errori")


def test_se_non_esce_niente_da_nessun_file_si_ferma(chiedi_finto):
    chiedi = chiedi_finto(appunti=[])
    out, _ = esegui(chiedi)
    assert out["errore"].codice == "vuoto"
    assert not [c for c in chiedi.chiamate if c["schema"] is schemi.RAGGRUPPA]   # non si paga oltre


# ---------------- raggruppa, componi, valida ----------------

def test_il_piano_arriva_a_componi(chiedi_finto):
    chiedi = chiedi_finto(piano={"gruppi": [{"nome": "Riunioni",
                                             "categorie": [{"nome": "Decisioni", "colore": "#FFD6E0"}],
                                             "appunti": [{"indici": [0], "categoria": "Decisioni"}]}]})
    esegui(chiedi)
    componi = [c for c in chiedi.chiamate if c["schema"] is not schemi.APPUNTI][-1]
    assert "Riunioni" in componi["messaggi"][0]["content"]
    assert "Importati – " in componi["system"]


def test_il_contesto_dei_gruppi_esistenti_arriva_a_raggruppa(chiedi_finto):
    chiedi = chiedi_finto()
    esegui(chiedi, contesto=[{"nome": "Casa", "categorie": ["Spesa"], "titoli": ["Wi-Fi"]}])
    ragg = [c for c in chiedi.chiamate if c["schema"] is schemi.RAGGRUPPA][0]
    assert "Casa" in ragg["system"] and "Wi-Fi" in ragg["system"]


def test_bozza_rotta_riprova_e_poi_pota(chiedi_finto, bozza_rotta):
    chiedi = chiedi_finto(bozze=[bozza_rotta])
    out, _ = esegui(chiedi)
    componi = [c for c in chiedi.chiamate if c["schema"] is not schemi.APPUNTI and c["schema"] is not schemi.RAGGRUPPA]
    assert len(componi) == config.GIRI_VALIDA
    assert "problemi" in componi[1]["system"]              # al secondo giro sa cosa non andava
    assert out["potata"] is True and not out["errori"]
    assert bozza.errori(out["bozza"]) == []


def test_il_costo_si_somma_su_tutti_i_nodi(chiedi_finto):
    out, _ = esegui(chiedi_finto(costo=0.01), arrivati=[
        {"nome": "a.txt", "media": "text/plain", "dati": b"ciao"},
        {"nome": "b.txt", "media": "text/plain", "dati": b"ciao"}])
    assert round(out["costo"], 4) == 0.04                  # due estrazioni, raggruppa, componi


def test_si_puo_fermare(chiedi_finto):
    g = I.crea_grafo(chiedi_finto(), lambda *a, **k: None, lambda: True)
    with pytest.raises(I.Annullato):
        g.invoke({"arrivati": [{"nome": "a.txt", "media": "text/plain", "dati": b"ciao"}]})


# ---------------- l'endpoint ----------------

def eventi_di(testo):
    """Legge un flusso SSE: [(nome, dati), ...]"""
    fuori = []
    for blocco in testo.strip().split("\n\n"):
        nome = dati = None
        for riga in blocco.splitlines():
            if riga.startswith("event: "): nome = riga[7:]
            elif riga.startswith("data: "): dati = json.loads(riga[6:])
        if nome: fuori.append((nome, dati))
    return fuori


def test_ingest_manda_le_fasi_e_poi_la_bozza(con_chiave, chiedi_finto):
    c = TestClient(crea_app(chiedi=chiedi_finto()))
    r = c.post("/api/ingest", files=[TESTO, IMG], data={"testo": "e due righe a mano"}, headers=CLIENTE)
    assert r.status_code == 200 and r.headers["content-type"].startswith("text/event-stream")
    ev = eventi_di(r.text)
    assert [n for n, _ in ev] == ["fase", "fase", "fase", "fase", "fase", "fase", "fase", "bozza"]
    fasi = [d["nome"] for n, d in ev if n == "fase"]
    assert fasi == ["prepara", "estrai", "estrai", "estrai", "raggruppa", "componi", "valida"]
    assert ev[1][1] == {"nome": "estrai", "fatto": 1, "totale": 3}
    assert ev[-1][1]["bozza"]["gruppi"] and ev[-1][1]["rimaste"] == config.QUOTA_INGEST - 1


def test_ingest_scala_la_quota_e_poi_dice_basta(con_chiave, chiedi_finto):
    c = TestClient(crea_app(chiedi=chiedi_finto()))
    for _ in range(config.QUOTA_INGEST):
        assert c.post("/api/ingest", files=[TESTO], headers=CLIENTE).status_code == 200
    r = c.post("/api/ingest", files=[TESTO], headers=CLIENTE)
    assert r.status_code == 429 and r.json()["detail"]["rimaste"] == 0


def test_se_va_storto_arriva_un_evento_errore_e_la_prova_torna(con_chiave, chiedi_finto):
    app = crea_app(chiedi=chiedi_finto(appunti=[]))        # nei file non c'è niente
    c = TestClient(app)
    r = c.post("/api/ingest", files=[TESTO], headers=CLIENTE)
    assert r.status_code == 200                            # il flusso era già partito
    assert eventi_di(r.text)[-1][0] == "errore"
    assert c.get("/api/quota", params={"tipo": "ingest"}, headers=CLIENTE).json()["rimaste"] == config.QUOTA_INGEST


def test_la_spesa_si_conta_anche_quando_va_storto(con_chiave, chiedi_finto):
    app = crea_app(chiedi=chiedi_finto(appunti=[], costo=0.01))
    TestClient(app).post("/api/ingest", files=[TESTO], headers=CLIENTE)
    assert app.state.quota.spesa_oggi() == 0.01            # i token li abbiamo pagati comunque


def test_troppi_file_413(con_chiave, chiedi_finto):
    c = TestClient(crea_app(chiedi=chiedi_finto()))
    r = c.post("/api/ingest", files=[TESTO] * (config.MAX_FILE + 1), headers=CLIENTE)
    assert r.status_code == 413


def test_testo_troppo_lungo_413(con_chiave, chiedi_finto):
    c = TestClient(crea_app(chiedi=chiedi_finto()))
    r = c.post("/api/ingest", data={"testo": "a" * (config.MAX_TESTO + 1)}, headers=CLIENTE)
    assert r.status_code == 413


def test_troppi_byte_413(con_chiave, chiedi_finto, monkeypatch):
    monkeypatch.setattr(config, "MAX_BYTE", 10)
    c = TestClient(crea_app(chiedi=chiedi_finto()))
    r = c.post("/api/ingest", files=[("file", ("g.txt", b"a" * 50, "text/plain"))], headers=CLIENTE)
    assert r.status_code == 413


def test_pdf_con_troppe_pagine_413(con_chiave, chiedi_finto, monkeypatch):
    import pypdf
    w = pypdf.PdfWriter()
    for _ in range(3): w.add_blank_page(width=200, height=200)
    buf = io.BytesIO(); w.write(buf)
    monkeypatch.setattr(config, "MAX_PAGINE", 2)
    c = TestClient(crea_app(chiedi=chiedi_finto()))
    r = c.post("/api/ingest", files=[("file", ("lungo.pdf", buf.getvalue(), "application/pdf"))], headers=CLIENTE)
    assert r.status_code == 413 and "3 pagine" in r.json()["detail"]


def test_senza_niente_da_leggere_400(con_chiave, chiedi_finto):
    c = TestClient(crea_app(chiedi=chiedi_finto()))
    assert c.post("/api/ingest", data={"testo": "   "}, headers=CLIENTE).status_code == 400


def test_senza_chiave_503(monkeypatch, chiedi_finto):
    monkeypatch.setattr(config, "CHIAVE", "")
    c = TestClient(crea_app(chiedi=chiedi_finto()))
    assert c.post("/api/ingest", files=[TESTO], headers=CLIENTE).status_code == 503


def test_tetto_di_spesa_ferma_anche_ingest(con_chiave, chiedi_finto):
    app = crea_app(chiedi=chiedi_finto())
    app.state.quota.segna_spesa(config.DAILY_BUDGET_EUR)
    c = TestClient(app)
    r = c.post("/api/ingest", files=[TESTO], headers=CLIENTE)
    assert r.status_code == 429 and r.json()["detail"]["motivo"] == "tetto giornaliero"
    assert c.get("/api/quota", params={"tipo": "ingest"}, headers=CLIENTE).json()["rimaste"] == 0


def test_la_spesa_di_un_ingest_riuscito_si_somma(con_chiave, chiedi_finto):
    app = crea_app(chiedi=chiedi_finto(costo=0.02))
    TestClient(app).post("/api/ingest", files=[TESTO, IMG], headers=CLIENTE)
    # due estrazioni, raggruppa, componi
    assert round(app.state.quota.spesa_oggi(), 4) == 0.08


def test_nel_log_finiscono_tempi_e_costi_e_non_i_contenuti(con_chiave, chiedi_finto, caplog):
    import logging
    with caplog.at_level(logging.INFO, logger="stick-note"):
        TestClient(crea_app(chiedi=chiedi_finto(costo=0.01))).post(
            "/api/ingest", files=[TESTO], data={"testo": "cose riservate scritte a mano"}, headers=CLIENTE)
    righe = [r.getMessage() for r in caplog.records if r.name == "stick-note"]
    assert righe and "euro" in righe[-1] and "post-it" in righe[-1]
    assert "cose riservate" not in " ".join(righe)          # nei log solo numeri, mai i contenuti
