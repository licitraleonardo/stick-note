# -*- coding: utf-8 -*-
"""La dettatura dal vivo: /api/dettatura, il ponte verso OpenAI.

L'API vera non si chiama mai: al posto di OpenAI c'è `FintoOpenAI`, che tiene
quello che gli arriva e manda indietro gli eventi che gli diciamo.
"""
import asyncio, base64, json

import pytest
from fastapi.testclient import TestClient

from app import config, costi, dettatura as D
from app.main import crea_app

ORIGINE = {"origin": "http://localhost:8000"}
PEZZO = base64.b64encode(b"\x00\x01" * 2400).decode()      # 4800 byte = 100 ms a 24 kHz


class FintoOpenAI:
    """Sta al posto del WebSocket verso OpenAI: raccoglie e risponde a comando."""

    def __init__(self, eventi=None, su_audio=None, chiudi_dopo=True):
        self.ricevuti = []
        self.chiuso = False
        self._eventi = list(eventi or [])
        self._su_audio = list(su_audio or [])
        self._chiudi_dopo = chiudi_dopo
        self._coda = asyncio.Queue()

    async def send(self, testo):
        m = json.loads(testo)
        self.ricevuti.append(m)
        if m.get("type") == "input_audio_buffer.append" and self._su_audio:
            for e in self._su_audio.pop(0):               # i parziali del pezzo appena arrivato
                await self._coda.put(json.dumps(e))
        # alla commit rispondo con quello che il test ha preparato
        if m.get("type") == "input_audio_buffer.commit":
            for e in self._eventi:
                await self._coda.put(json.dumps(e))
            if self._chiudi_dopo:
                await self._coda.put(None)

    def __aiter__(self):
        return self

    async def __anext__(self):
        v = await self._coda.get()
        if v is None:
            raise StopAsyncIteration
        return v

    async def close(self):
        self.chiuso = True

    @property
    def audio(self):
        return [m for m in self.ricevuti if m.get("type") == "input_audio_buffer.append"]


@pytest.fixture
def con_chiave(monkeypatch):
    monkeypatch.setattr(config, "OPENAI_KEY", "finta-per-i-test")


def app_con(finto):
    async def apri():
        await finto.send(json.dumps(D.configurazione()))    # come fa connetti() con OpenAI vero
        return finto
    return crea_app(detta_apri=apri)


FINITO = [{"type": "conversation.item.input_audio_transcription.completed",
           "item_id": "it1", "transcript": "il rubinetto perde"}]


# ---- quello che si manda e quello che torna ----

def test_i_pezzi_arrivano_a_openai_e_il_testo_torna_indietro(con_chiave):
    finto = FintoOpenAI(FINITO)
    with TestClient(app_con(finto)) as c:
        with c.websocket_connect("/api/dettatura", headers=ORIGINE) as ws:
            ws.send_json({"t": "a", "b": PEZZO})
            ws.send_json({"t": "stop"})
            assert ws.receive_json() == {"t": "f", "id": "it1", "testo": "il rubinetto perde"}
    assert len(finto.audio) == 1 and finto.audio[0]["audio"] == PEZZO
    assert finto.ricevuti[0]["type"] == "session.update"       # la configurazione la manda connetti()
    assert finto.chiuso


def test_il_parziale_arriva_mentre_parli(con_chiave):
    """E' tutta la differenza con /api/nota: il testo si vede mentre parli."""
    finto = FintoOpenAI(FINITO, su_audio=[[
        {"type": "conversation.item.input_audio_transcription.delta", "item_id": "it1", "delta": "il rubi"}]])
    with TestClient(app_con(finto)) as c:
        with c.websocket_connect("/api/dettatura", headers=ORIGINE) as ws:
            ws.send_json({"t": "a", "b": PEZZO})
            assert ws.receive_json() == {"t": "p", "id": "it1", "testo": "il rubi"}
            ws.send_json({"t": "stop"})
            assert ws.receive_json()["t"] == "f"


def commit(finto):
    return [m for m in finto.ricevuti if m["type"] == "input_audio_buffer.commit"]


def test_la_commit_non_parte_mentre_parli(con_chiave):
    """Senza commit la trascrizione definitiva non arriva mai: è il motivo per cui
    turn_detection sta a null. Ma non si chiude a ogni pezzo di audio."""
    finto = FintoOpenAI(FINITO)
    with TestClient(app_con(finto)) as c:
        with c.websocket_connect("/api/dettatura", headers=ORIGINE) as ws:
            ws.send_json({"t": "a", "b": PEZZO})
            ws.send_json({"t": "a", "b": PEZZO})
            assert not commit(finto)
            ws.send_json({"t": "stop"})
            ws.receive_json()
    assert len(commit(finto)) == 1


def test_il_taglio_chiude_il_turno_e_la_sessione_resta_aperta(con_chiave):
    """Il browser taglia in pausa e quando correggi la casella a mano. Senza, con
    turn_detection a null l'item è uno solo per tutta la dettatura, e la prima
    correzione a mano scarta tutto quello che viene dopo."""
    finto = FintoOpenAI(FINITO, chiudi_dopo=False)
    with TestClient(app_con(finto)) as c:
        with c.websocket_connect("/api/dettatura", headers=ORIGINE) as ws:
            ws.send_json({"t": "a", "b": PEZZO})
            ws.send_json({"t": "taglia"})
            assert ws.receive_json() == {"t": "f", "id": "it1", "testo": "il rubinetto perde"}
            ws.send_json({"t": "a", "b": PEZZO})          # la sessione è ancora viva
            ws.send_json({"t": "stop"})
            assert ws.receive_json()["t"] == "f"
    assert len(finto.audio) == 2
    assert len(commit(finto)) == 2


def test_un_taglio_a_vuoto_non_arriva_a_openai(con_chiave):
    """Una commit su un buffer vuoto è un errore di OpenAI, e per il browser un
    errore vuol dire che la dettatura è finita: la pausa premuta due volte, o
    premuta subito, non deve spegnere il microfono."""
    finto = FintoOpenAI(FINITO, chiudi_dopo=False)
    with TestClient(app_con(finto)) as c:
        with c.websocket_connect("/api/dettatura", headers=ORIGINE) as ws:
            ws.send_json({"t": "taglia"})                # niente audio: niente da chiudere
            ws.send_json({"t": "a", "b": PEZZO})
            ws.send_json({"t": "taglia"})
            ws.send_json({"t": "taglia"})                # il secondo è a vuoto
            assert ws.receive_json()["t"] == "f"
            ws.send_json({"t": "stop"})                  # a vuoto anche questo
    assert len(commit(finto)) == 1


def test_un_errore_di_openai_torna_come_codice(con_chiave):
    finto = FintoOpenAI([{"type": "error", "error": {"code": "qualcosa"}}])
    with TestClient(app_con(finto)) as c:
        with c.websocket_connect("/api/dettatura", headers=ORIGINE) as ws:
            ws.send_json({"t": "a", "b": PEZZO})
            ws.send_json({"t": "stop"})
            assert ws.receive_json() == {"t": "err", "codice": "openai"}


# ---- chi può aprire il ponte ----

def test_origine_sconosciuta_viene_respinta(con_chiave):
    """Il CORSMiddleware non protegge i WebSocket: senza questo controllo chiunque
    apre il ponte dalla sua pagina e consuma la nostra chiave."""
    finto = FintoOpenAI()
    with TestClient(app_con(finto)) as c:
        with pytest.raises(Exception):
            with c.websocket_connect("/api/dettatura", headers={"origin": "https://chissa.example"}) as ws:
                ws.receive_json()
    assert not finto.ricevuti


def test_senza_origine_niente_ponte(con_chiave):
    finto = FintoOpenAI()
    with TestClient(app_con(finto)) as c:
        with pytest.raises(Exception):
            with c.websocket_connect("/api/dettatura") as ws:
                ws.receive_json()


def test_senza_chiave_lo_dice_e_chiude(monkeypatch):
    monkeypatch.setattr(config, "OPENAI_KEY", "")
    finto = FintoOpenAI()
    with TestClient(app_con(finto)) as c:
        with c.websocket_connect("/api/dettatura", headers=ORIGINE) as ws:
            assert ws.receive_json() == {"t": "err", "codice": "senza-chiave"}
    assert not finto.ricevuti


# ---- quota, limite di durata e spesa ----

def test_oltre_il_limite_di_secondi_si_chiude(con_chiave, monkeypatch):
    monkeypatch.setattr(config, "MAX_DETTATURA_SEC", 0.15)      # un pezzo e mezzo
    finto = FintoOpenAI(FINITO, chiudi_dopo=False)
    with TestClient(app_con(finto)) as c:
        with c.websocket_connect("/api/dettatura", headers=ORIGINE) as ws:
            ws.send_json({"t": "a", "b": PEZZO})
            ws.send_json({"t": "a", "b": PEZZO})
            assert ws.receive_json() == {"t": "fine", "motivo": "limite"}
    # il secondo pezzo non viene girato, ma la commit sì: il parlato già mandato si usa
    assert len(finto.audio) == 1
    assert any(m["type"] == "input_audio_buffer.commit" for m in finto.ricevuti)


def test_i_secondi_di_audio_entrano_nella_spesa(con_chiave):
    finto = FintoOpenAI(FINITO)
    app = app_con(finto)
    with TestClient(app) as c:
        with c.websocket_connect("/api/dettatura", headers=ORIGINE) as ws:
            ws.send_json({"t": "a", "b": PEZZO})
            ws.send_json({"t": "stop"})
            ws.receive_json()
    atteso = costi.euro_live(0.1)
    assert abs(app.state.quota.spesa_oggi() - round(atteso, 4)) < 0.0001
    assert atteso > costi.euro_audio(0.1)       # dal vivo costa più di whisper


def test_finite_le_prove_non_si_detta_piu(con_chiave, monkeypatch):
    monkeypatch.setattr(config, "QUOTA_DETTATURA", 1)
    app = app_con(FintoOpenAI(FINITO))
    with TestClient(app) as c:
        with c.websocket_connect("/api/dettatura?cliente=tizio", headers=ORIGINE) as ws:
            ws.send_json({"t": "a", "b": PEZZO}); ws.send_json({"t": "stop"}); ws.receive_json()
        with c.websocket_connect("/api/dettatura?cliente=tizio", headers=ORIGINE) as ws:
            assert ws.receive_json() == {"t": "err", "codice": "prove-finite"}


def test_col_tetto_pieno_non_si_apre_niente(con_chiave):
    finto = FintoOpenAI()
    app = app_con(finto)
    app.state.quota.segna_spesa(config.DAILY_BUDGET_EUR + 1)
    with TestClient(app) as c:
        with c.websocket_connect("/api/dettatura", headers=ORIGINE) as ws:
            assert ws.receive_json() == {"t": "err", "codice": "tetto"}
    assert not finto.ricevuti


def test_se_il_ponte_non_si_apre_la_prova_non_si_consuma(con_chiave, monkeypatch):
    monkeypatch.setattr(config, "QUOTA_DETTATURA", 1)
    async def apri():
        raise D.ErroreDettatura("niente", "rete")
    app = crea_app(detta_apri=apri)
    with TestClient(app) as c:
        with c.websocket_connect("/api/dettatura?cliente=tizio", headers=ORIGINE) as ws:
            assert ws.receive_json() == {"t": "err", "codice": "rete"}
    assert app.state.quota.rimaste("tizio|testclient", "dettatura") == 1


# ---- il protocollo, com'è scritto in SPEC-agenti ----

def test_la_configurazione_e_quella_della_sessione_di_trascrizione():
    c = D.configurazione()
    assert c["type"] == "session.update"                    # non transcription_session.update
    ingresso = c["session"]["audio"]["input"]
    assert c["session"]["type"] == "transcription"
    assert ingresso["format"] == {"type": "audio/pcm", "rate": 24000}
    assert ingresso["turn_detection"] is None               # il turno lo chiudiamo noi
    assert ingresso["transcription"]["model"] == config.MODEL_DETTATURA


def test_i_secondi_si_contano_sui_byte():
    assert abs(D.secondi(48000) - 1.0) < 1e-9               # 24000 campioni da due byte
