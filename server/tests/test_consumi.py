# -*- coding: utf-8 -*-
"""Il consumo: nessun limite per persona, un tetto solo, e uno storico che resta."""
import pytest

from app import config
from app.quota import Quota, SENZA_LIMITE


@pytest.fixture
def libera():
    """Il comportamento vero: le prove sono spente."""
    prima = config.QUOTA_LIBERA
    config.QUOTA_LIBERA = 1
    yield
    config.QUOTA_LIBERA = prima


class ArchivioFinto:
    def __init__(self, dentro=None):
        self.dentro = dentro or {}
        self.scritture = 0

    def leggi(self):
        return self.dentro

    def scrivi(self, stato):
        self.dentro = stato
        self.scritture += 1


def test_senza_limiti_le_prove_non_finiscono(libera):
    q = Quota()
    for _ in range(200):
        assert q.prendi("tizio", "nota") is True
    assert q.rimaste("tizio", "nota") == SENZA_LIMITE
    assert q.totale("nota") == SENZA_LIMITE


def test_il_tetto_vale_anche_senza_prove(libera):
    """Togliere le prove non vuol dire spendere all'infinito."""
    q = Quota()
    assert q.spesa_finita() is False
    q.segna_spesa(config.DAILY_BUDGET_EUR + 1, "tizio")
    assert q.spesa_finita() is True


def test_la_spesa_si_attribuisce_a_chi_la_fa(libera):
    q = Quota()
    q.segna_spesa(0.10, "tizio")
    q.segna_spesa(0.25, "caio")
    oggi = q.andamento("tizio")[-1]
    assert oggi["spesa"] == 0.35, "il totale e' di tutti"
    assert oggi["tua"] == 0.10, "la parte e' di chi chiede"
    assert q.andamento("caio")[-1]["tua"] == 0.25
    assert q.andamento("sempronio")[-1]["tua"] == 0.0


def test_senza_archivio_il_consumo_sta_in_memoria(libera):
    q = Quota()
    q.segna_spesa(0.5, "tizio")
    assert Quota().spesa_oggi() == 0.0, "un riavvio azzera"


def test_con_archivio_il_consumo_sopravvive(libera):
    a = ArchivioFinto()
    q = Quota(archivio=a)
    q.segna_spesa(0.5, "tizio")
    assert a.scritture == 1
    dopo = Quota(archivio=a)        # il riavvio
    assert dopo.spesa_oggi() == 0.5
    assert dopo.andamento("tizio")[-1]["tua"] == 0.5


def test_un_archivio_rotto_non_ferma_il_lavoro(libera):
    class Rotto:
        def leggi(self): raise IOError("disco pieno")
        def scrivi(self, stato): raise IOError("disco pieno")

    q = Quota(archivio=Rotto())      # non deve alzare
    q.segna_spesa(0.5, "tizio")      # nemmeno qui
    assert q.spesa_oggi() == 0.5, "il conto resta in memoria"


def test_lo_storico_tiene_i_giorni_vecchi(libera):
    a = ArchivioFinto({"giorni": {
        "2026-12-01": {"spesa": 1.0, "chi": {"tizio": 0.4}},
        "2026-12-02": {"spesa": 2.0, "chi": {"tizio": 1.5}},
    }})
    q = Quota(archivio=a)
    g = q.andamento("tizio", giorni=90)
    assert [x["giorno"] for x in g][:2] == ["2026-12-01", "2026-12-02"]
    assert g[0]["tua"] == 0.4 and g[1]["spesa"] == 2.0
    assert len(g) == 3, "i due vecchi piu' oggi"


def test_si_chiedono_meno_giorni_di_quanti_ce_ne_sono(libera):
    a = ArchivioFinto({"giorni": {
        "2026-12-%02d" % n: {"spesa": 0.1 * n, "chi": {}} for n in range(1, 11)
    }})
    assert len(Quota(archivio=a).andamento("tizio", giorni=3)) == 3


def test_le_prove_si_possono_riaccendere():
    """QUOTA_LIBERA=0: il meccanismo di prima, intatto."""
    prima = config.QUOTA_LIBERA
    config.QUOTA_LIBERA = 0
    try:
        q = Quota()
        for _ in range(config.QUOTA_NOTA):
            assert q.prendi("tizio", "nota") is True
        assert q.prendi("tizio", "nota") is False
        assert q.rimaste("tizio", "nota") == 0
        q.rendi("tizio", "nota")
        assert q.rimaste("tizio", "nota") == 1
    finally:
        config.QUOTA_LIBERA = prima


# ---- l'endpoint ----

from fastapi.testclient import TestClient          # noqa: E402
from app.main import crea_app                      # noqa: E402

CLIENTE = {config.INTESTAZIONE_CLIENTE: "prova-123"}
ALTRO = {config.INTESTAZIONE_CLIENTE: "prova-999"}


def test_i_consumi_si_chiedono(libera, registrate, bozza_buona):
    c = TestClient(crea_app(registrate(bozza_buona)))
    r = c.get("/api/consumi", headers=CLIENTE)
    assert r.status_code == 200
    d = r.json()
    assert d["libera"] is True and d["finita"] is False
    assert d["tetto"] == config.DAILY_BUDGET_EUR
    assert len(d["giorni"]) >= 1 and "giorno" in d["giorni"][-1]


def test_i_consumi_mostrano_la_tua_parte(libera, registrate, bozza_buona):
    # L'identita' per la quota non e' l'id del browser da solo: e' quello piu'
    # l'IP (app.main.chi). Il test deve usare la stessa, se no confronta
    # due chiavi diverse e vede sempre zero.
    app = crea_app(registrate(bozza_buona))
    app.state.quota.segna_spesa(0.30, "prova-123|testclient")
    app.state.quota.segna_spesa(0.70, "prova-999|testclient")
    c = TestClient(app)
    mia = c.get("/api/consumi", headers=CLIENTE).json()["giorni"][-1]
    sua = c.get("/api/consumi", headers=ALTRO).json()["giorni"][-1]
    assert mia["spesa"] == sua["spesa"] == 1.0, "il totale lo vedono tutti"
    assert mia["tua"] == 0.3 and sua["tua"] == 0.7, "la parte e' di ciascuno"


def test_quanti_giorni_si_chiedono(libera, registrate, bozza_buona):
    c = TestClient(crea_app(registrate(bozza_buona)))
    assert len(c.get("/api/consumi?giorni=1", headers=CLIENTE).json()["giorni"]) == 1
    assert len(c.get("/api/consumi?giorni=9000", headers=CLIENTE).json()["giorni"]) <= 90
