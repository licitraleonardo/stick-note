"""Gli endpoint: quota, tetto di spesa, limiti in ingresso, CORS."""
import pytest
from fastapi.testclient import TestClient

from app import config, grafo as G
from app.main import crea_app

CLIENTE = {config.INTESTAZIONE_CLIENTE: "prova-123"}


@pytest.fixture
def con_chiave(monkeypatch):
    monkeypatch.setattr(config, "CHIAVE", "finta-per-i-test")


def client(chiama):
    return TestClient(crea_app(chiama))


def test_salute_non_mostra_la_chiave(con_chiave, registrate, bozza_buona):
    r = client(registrate(bozza_buona)).get("/api/salute")
    assert r.status_code == 200
    assert r.json()["chiave"] is True                      # un sì o un no, mai il valore
    assert "finta-per-i-test" not in r.text


def test_quota_parte_piena(registrate, bozza_buona):
    r = client(registrate(bozza_buona)).get("/api/quota", headers=CLIENTE)
    assert r.json() == {"tipo": "onboarding", "rimaste": config.QUOTA_ONBOARDING,
                        "totale": config.QUOTA_ONBOARDING}


def test_quota_ingest_ha_i_suoi_numeri(registrate, bozza_buona):
    r = client(registrate(bozza_buona)).get("/api/quota", params={"tipo": "ingest"}, headers=CLIENTE)
    assert r.json()["totale"] == config.QUOTA_INGEST


def test_onboarding_manda_le_fasi_e_poi_la_bozza(con_chiave, registrate, bozza_buona, eventi_di):
    c = client(registrate(bozza_buona))
    r = c.post("/api/onboarding", json={"ambiti": ["casa"], "descrizione": "bollette"}, headers=CLIENTE)
    assert r.status_code == 200 and r.headers["content-type"].startswith("text/event-stream")
    ev = eventi_di(r.text)
    assert [n for n, _ in ev] == ["fase", "bozza"]
    assert ev[0][1] == {"nome": "genera"}
    corpo = ev[-1][1]
    assert [g["nome"] for g in corpo["bozza"]["gruppi"]] == ["Tirocinio", "Casa"]
    assert corpo["rimaste"] == config.QUOTA_ONBOARDING - 1
    assert c.get("/api/quota", headers=CLIENTE).json()["rimaste"] == config.QUOTA_ONBOARDING - 1


def test_i_post_it_scritti_arrivano_mentre_il_modello_scrive(con_chiave, monkeypatch, bozza_buona, eventi_di):
    """Senza `chiama` finto si passa da claude.chiedi, che è l'unico punto che parla con l'API:
    lo sostituisco con uno che chiama `avanza` come farebbe il flusso vero."""
    def chiedi_a_pezzi(modello, system, messaggi, schema, max_tokens=None, avanza=None):
        for n in (1, 2, 3): avanza(n)
        return bozza_buona, 0.004
    monkeypatch.setattr(G.claude, "chiedi", chiedi_a_pezzi)
    r = TestClient(crea_app()).post("/api/onboarding", json={"ambiti": ["casa"]}, headers=CLIENTE)
    assert [d for n, d in eventi_di(r.text) if n == "fase"] == [
        {"nome": "genera"}, {"nome": "genera", "postit": 1},
        {"nome": "genera", "postit": 2}, {"nome": "genera", "postit": 3}]


def test_finite_le_prove_risponde_429(con_chiave, registrate, bozza_buona):
    c = client(registrate(bozza_buona))
    for _ in range(config.QUOTA_ONBOARDING):
        assert c.post("/api/onboarding", json={"ambiti": ["casa"]}, headers=CLIENTE).status_code == 200
    r = c.post("/api/onboarding", json={"ambiti": ["casa"]}, headers=CLIENTE)
    assert r.status_code == 429 and r.json()["detail"]["rimaste"] == 0


def test_la_quota_e_di_chi_la_usa(con_chiave, registrate, bozza_buona):
    c = client(registrate(bozza_buona))
    for _ in range(config.QUOTA_ONBOARDING):
        c.post("/api/onboarding", json={"ambiti": ["casa"]}, headers=CLIENTE)
    altro = {config.INTESTAZIONE_CLIENTE: "un-altro"}
    assert c.post("/api/onboarding", json={"ambiti": ["casa"]}, headers=altro).status_code == 200


def test_tetto_di_spesa_chiude_a_tutti(con_chiave, registrate, bozza_buona):
    app = crea_app(registrate(bozza_buona))
    app.state.quota.segna_spesa(config.DAILY_BUDGET_EUR)
    c = TestClient(app)
    assert c.get("/api/quota", headers=CLIENTE).json()["rimaste"] == 0
    r = c.post("/api/onboarding", json={"ambiti": ["casa"]}, headers=CLIENTE)
    assert r.status_code == 429 and r.json()["detail"]["motivo"] == "tetto giornaliero"


def test_la_spesa_si_accumula(con_chiave, registrate, bozza_buona):
    app = crea_app(registrate(bozza_buona, costo=0.01))
    c = TestClient(app)
    c.post("/api/onboarding", json={"ambiti": ["casa"]}, headers=CLIENTE)
    assert app.state.quota.spesa_oggi() == 0.01


def test_descrizione_troppo_lunga_413(con_chiave, registrate, bozza_buona):
    r = client(registrate(bozza_buona)).post(
        "/api/onboarding", json={"ambiti": ["casa"], "descrizione": "a" * (config.MAX_DESCRIZIONE + 1)},
        headers=CLIENTE)
    assert r.status_code == 413


def test_senza_chiave_503_e_non_consuma(monkeypatch, registrate, bozza_buona):
    monkeypatch.setattr(config, "CHIAVE", "")
    c = client(registrate(bozza_buona))
    assert c.post("/api/onboarding", json={"ambiti": ["casa"]}, headers=CLIENTE).status_code == 503
    assert c.get("/api/quota", headers=CLIENTE).json()["rimaste"] == config.QUOTA_ONBOARDING


def test_se_il_modello_rifiuta_arriva_un_errore_e_la_prova_torna(con_chiave, registrate, eventi_di):
    c = client(registrate(G.ErroreModello("rifiutata", 0.002, "rifiuto")))
    r = c.post("/api/onboarding", json={"ambiti": ["casa"]}, headers=CLIENTE)
    assert r.status_code == 200                            # il flusso era già partito
    assert eventi_di(r.text)[-1] == ("errore", {"codice": "rifiuto"})
    # la prova non si consuma: non è colpa di chi la sta usando
    assert c.get("/api/quota", headers=CLIENTE).json()["rimaste"] == config.QUOTA_ONBOARDING


def test_cors_solo_per_le_origini_dichiarate(con_chiave, registrate, bozza_buona, monkeypatch):
    monkeypatch.setattr(config, "ORIGINI", ["https://esempio.github.io"])
    c = client(registrate(bozza_buona))
    buona = c.get("/api/quota", headers={**CLIENTE, "Origin": "https://esempio.github.io"})
    assert buona.headers.get("access-control-allow-origin") == "https://esempio.github.io"
    altra = c.get("/api/quota", headers={**CLIENTE, "Origin": "https://sito-a-caso.example"})
    assert "access-control-allow-origin" not in altra.headers
