"""L'appunto rapido: /api/nota, scritto o dettato."""
import pytest
from fastapi.testclient import TestClient

from app import audio as AU, config, schemi
from app.main import crea_app

CLIENTE = {config.INTESTAZIONE_CLIENTE: "prova-nota"}
NOTA = {"titolo": "Idraulico", "descrizione": "Il rubinetto della cucina perde: chiamare l'idraulico."}
RISPOSTA = {"note": [NOTA]}


@pytest.fixture
def con_chiave(monkeypatch):
    monkeypatch.setattr(config, "CHIAVE", "finta-per-i-test")
    monkeypatch.setattr(config, "OPENAI_KEY", "finta-per-i-test")


@pytest.fixture
def chiedi_nota():
    """Un `chiedi` finto che risponde con un appunto e tiene il conto."""
    def fabbrica(risposta=None, costo=0.0001):
        chiamate = []

        def chiedi(modello, system, messaggi, schema, max_tokens=None):
            chiamate.append({"modello": modello, "system": system, "messaggi": messaggi,
                             "schema": schema, "max_tokens": max_tokens})
            r = risposta if risposta is not None else RISPOSTA
            if isinstance(r, Exception):
                raise r
            return r, costo
        chiedi.chiamate = chiamate
        return chiedi
    return fabbrica


@pytest.fixture
def trascrivi_finto():
    def fabbrica(testo="il rubinetto della cucina perde", secondi=30, guaio=None):
        chiamate = []

        def trascrivi(nome, media, dati):
            chiamate.append({"nome": nome, "media": media, "byte": len(dati)})
            if guaio:
                raise guaio
            return testo, secondi
        trascrivi.chiamate = chiamate
        return trascrivi
    return fabbrica


def client(chiedi=None, trascrivi=None):
    return TestClient(crea_app(chiedi=chiedi, trascrivi=trascrivi))


def test_appunto_scritto_torna_titolo_e_descrizione(con_chiave, chiedi_nota):
    chiedi = chiedi_nota()
    r = client(chiedi).post("/api/nota", data={"testo": "il rubinetto perde"}, headers=CLIENTE)
    assert r.status_code == 200
    assert r.json()["note"] == [NOTA]
    assert r.json()["rimaste"] == config.QUOTA_NOTA - 1
    assert len(chiedi.chiamate) == 1
    c = chiedi.chiamate[0]
    assert c["modello"] == config.MODEL_FAST            # un appunto non merita il modello grosso
    assert c["schema"] is schemi.NOTA
    assert "il rubinetto perde" in c["messaggi"][0]["content"]
    assert "Stick Note" in c["system"]


def test_il_titolo_lungo_viene_tagliato(con_chiave, chiedi_nota):
    lunga = {"note": [{"titolo": "t" * 200, "descrizione": "d" * 900}]}
    r = client(chiedi_nota(lunga)).post("/api/nota", data={"testo": "x"}, headers=CLIENTE)
    assert len(r.json()["note"][0]["titolo"]) == 60
    assert len(r.json()["note"][0]["descrizione"]) == 400


def test_senza_titolo_e_un_errore_e_la_prova_torna(con_chiave, chiedi_nota):
    c = client(chiedi_nota({"note": [{"titolo": "  ", "descrizione": "qualcosa"}]}))
    r = c.post("/api/nota", data={"testo": "x"}, headers=CLIENTE)
    assert r.status_code == 502 and r.json()["codice"] == "bozza"
    assert c.get("/api/quota", params={"tipo": "nota"}, headers=CLIENTE).json()["rimaste"] == config.QUOTA_NOTA


def test_un_appunto_con_cose_diverse_diventa_piu_stick(con_chiave, chiedi_nota):
    """Prima tornava sempre un solo stick, e tre cose infilate in un appunto
    finivano schiacciate insieme."""
    tre = {"note": [{"titolo": "Idraulico", "descrizione": "chiamarlo domani"},
                    {"titolo": "Spesa", "descrizione": "pane e caffè"},
                    {"titolo": "Dentista", "descrizione": "spostare l'appuntamento"}]}
    r = client(chiedi_nota(tre)).post("/api/nota", data={"testo": "tre cose"}, headers=CLIENTE)
    assert r.status_code == 200
    assert [n["titolo"] for n in r.json()["note"]] == ["Idraulico", "Spesa", "Dentista"]


def test_oltre_cinque_stick_si_tagliano(con_chiave, chiedi_nota):
    """Oltre non è un appunto preso di fretta."""
    molte = {"note": [{"titolo": "t%d" % i, "descrizione": "d"} for i in range(9)]}
    r = client(chiedi_nota(molte)).post("/api/nota", data={"testo": "x"}, headers=CLIENTE)
    assert len(r.json()["note"]) == schemi.MAX_NOTE == 5


def test_gli_stick_senza_titolo_si_buttano(con_chiave, chiedi_nota):
    due = {"note": [{"titolo": "  ", "descrizione": "niente"},
                    {"titolo": "Spesa", "descrizione": "pane"}]}
    r = client(chiedi_nota(due)).post("/api/nota", data={"testo": "x"}, headers=CLIENTE)
    assert [n["titolo"] for n in r.json()["note"]] == ["Spesa"]


def test_lo_schema_chiede_una_lista_di_note(con_chiave, chiedi_nota):
    chiedi = chiedi_nota()
    client(chiedi).post("/api/nota", data={"testo": "x"}, headers=CLIENTE)
    schema = chiedi.chiamate[0]["schema"]
    assert schema["required"] == ["note"] and schema["properties"]["note"]["type"] == "array"


def test_appunto_dettato_passa_dalla_trascrizione(con_chiave, chiedi_nota, trascrivi_finto):
    chiedi, trascrivi = chiedi_nota(), trascrivi_finto(testo="detto a voce", secondi=42)
    r = client(chiedi, trascrivi).post(
        "/api/nota", files={"audio": ("appunto.webm", b"RIFF-finto", "audio/webm")}, headers=CLIENTE)
    assert r.status_code == 200 and r.json()["note"] == [NOTA]
    assert len(trascrivi.chiamate) == 1
    assert trascrivi.chiamate[0]["nome"] == "appunto.webm"
    assert "detto a voce" in chiedi.chiamate[0]["messaggi"][0]["content"]


def test_i_minuti_di_trascrizione_vanno_nel_tetto_di_spesa(con_chiave, chiedi_nota, trascrivi_finto):
    c = client(chiedi_nota(costo=0.0), trascrivi_finto(secondi=600))
    prima = c.get("/api/salute").json()["spesa_oggi"]
    c.post("/api/nota", files={"audio": ("a.webm", b"x", "audio/webm")}, headers=CLIENTE)
    dopo = c.get("/api/salute").json()["spesa_oggi"]
    assert dopo > prima                                  # dieci minuti di Whisper si pagano


def test_se_la_trascrizione_fallisce_arriva_il_suo_codice(con_chiave, chiedi_nota, trascrivi_finto):
    guaio = AU.ErroreAudio("niente parlato", "vuoto")
    c = client(chiedi_nota(), trascrivi_finto(guaio=guaio))
    r = c.post("/api/nota", files={"audio": ("a.webm", b"x", "audio/webm")}, headers=CLIENTE)
    assert r.status_code == 502 and r.json()["codice"] == "vuoto"
    assert c.get("/api/quota", params={"tipo": "nota"}, headers=CLIENTE).json()["rimaste"] == config.QUOTA_NOTA


def test_senza_chiave_openai_l_audio_viene_rifiutato(monkeypatch, chiedi_nota):
    monkeypatch.setattr(config, "CHIAVE", "finta")
    monkeypatch.setattr(config, "OPENAI_KEY", "")
    r = client(chiedi_nota()).post(
        "/api/nota", files={"audio": ("a.webm", b"x", "audio/webm")}, headers=CLIENTE)
    assert r.status_code == 503


def test_un_appunto_troppo_lungo_non_parte(con_chiave, chiedi_nota):
    chiedi = chiedi_nota()
    r = client(chiedi).post("/api/nota", data={"testo": "x" * (config.MAX_NOTA + 1)}, headers=CLIENTE)
    assert r.status_code == 413 and not chiedi.chiamate


def test_una_registrazione_troppo_grossa_non_parte(con_chiave, chiedi_nota, trascrivi_finto):
    trascrivi = trascrivi_finto()
    grossa = b"x" * (config.MAX_NOTA_BYTE + 1)
    r = client(chiedi_nota(), trascrivi).post(
        "/api/nota", files={"audio": ("a.webm", grossa, "audio/webm")}, headers=CLIENTE)
    assert r.status_code == 413 and not trascrivi.chiamate


def test_niente_da_leggere(con_chiave, chiedi_nota):
    r = client(chiedi_nota()).post("/api/nota", data={"testo": "   "}, headers=CLIENTE)
    assert r.status_code == 400


def test_le_prove_finiscono(con_chiave, chiedi_nota, monkeypatch):
    monkeypatch.setattr(config, "QUOTA_NOTA", 2)
    c = client(chiedi_nota())
    for _ in range(2):
        assert c.post("/api/nota", data={"testo": "x"}, headers=CLIENTE).status_code == 200
    r = c.post("/api/nota", data={"testo": "x"}, headers=CLIENTE)
    assert r.status_code == 429 and r.json()["detail"]["motivo"] == "prove finite"


def test_la_quota_delle_note_si_puo_chiedere(chiedi_nota):
    r = client(chiedi_nota()).get("/api/quota", params={"tipo": "nota"}, headers=CLIENTE)
    assert r.json() == {"tipo": "nota", "rimaste": config.QUOTA_NOTA, "totale": config.QUOTA_NOTA}


def test_senza_chiave_api_il_server_lo_dice(chiedi_nota, monkeypatch):
    monkeypatch.setattr(config, "CHIAVE", "")
    r = client(chiedi_nota()).post("/api/nota", data={"testo": "x"}, headers=CLIENTE)
    assert r.status_code == 503
