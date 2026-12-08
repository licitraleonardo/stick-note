"""Il grafo profilo -> genera -> valida, con risposte registrate: l'API vera non si tocca."""
from app import bozza, config, grafo as G


def esegui(chiama, **extra):
    stato = {"ambiti": ["casa", "studio"], "descrizione": "tirocinio in tribunale"}
    stato.update(extra)
    return G.crea_grafo(chiama).invoke(stato)


def test_profilo_tiene_solo_gli_ambiti_che_esistono():
    s = G.nodo_profilo({"ambiti": ["Studio", "pallanuoto", "casa", "casa"], "descrizione": "  due righe  "})
    assert s["ambiti"] == ["casa", "studio"]               # nell'ordine della lista, senza doppioni
    assert s["descrizione"] == "due righe"
    assert s["giri"] == 0 and s["costo"] == 0.0


def test_profilo_taglia_la_descrizione_lunga():
    s = G.nodo_profilo({"ambiti": [], "descrizione": "a" * (config.MAX_DESCRIZIONE + 500)})
    assert len(s["descrizione"]) == config.MAX_DESCRIZIONE


def test_profilo_mette_ambiti_e_contesto_nel_messaggio():
    s = G.nodo_profilo({"ambiti": ["casa"], "descrizione": "bollette",
                        "esistenti": [{"nome": "Casa", "categorie": ["Spesa"], "titoli": ["Wi-Fi"]}]})
    testo = s["messaggi"][0]["content"]
    assert "casa" in testo and "bollette" in testo and "Wi-Fi" in testo
    assert "Stick Note" in s["system"]


def test_bozza_buona_un_giro_solo(registrate, bozza_buona):
    chiama = registrate(bozza_buona)
    out = esegui(chiama)
    assert len(chiama.chiamate) == 1
    assert not out["errori"] and not out.get("potata")
    assert chiama.chiamate[0]["modello"] == config.MODEL_FAST


def test_bozza_rotta_riprova_e_poi_pota(registrate, bozza_rotta):
    chiama = registrate(bozza_rotta)                       # sbagliata tutte le volte
    out = esegui(chiama)
    assert len(chiama.chiamate) == config.GIRI_VALIDA      # non insiste all'infinito
    assert out["potata"] is True
    assert not out["errori"]                               # quello che resta è valido
    assert bozza.errori(out["bozza"]) == []


def test_al_secondo_giro_le_dico_cosa_non_andava(registrate, bozza_rotta, bozza_buona):
    chiama = registrate(bozza_rotta, bozza_buona)
    out = esegui(chiama)
    assert len(chiama.chiamate) == 2
    secondo = chiama.chiamate[1]["messaggi"]
    assert [m["role"] for m in secondo] == ["user", "assistant", "user"]
    assert "problemi" in secondo[-1]["content"]
    assert "#123456" in secondo[-1]["content"]             # l'errore vero, non un messaggio generico
    assert not out["errori"] and not out.get("potata")     # al secondo giro è andata


def test_il_costo_si_somma_sui_giri(registrate, bozza_rotta, bozza_buona):
    out = esegui(registrate(bozza_rotta, bozza_buona, costo=0.01))
    assert round(out["costo"], 4) == 0.02


def test_errore_del_modello_arriva_fuori(registrate, bozza_buona):
    chiama = registrate(G.ErroreModello("rifiutata", 0.002, "rifiuto"))
    out = esegui(chiama)
    assert out["errore"].codice == "rifiuto"
    assert len(chiama.chiamate) == 1                       # un rifiuto non cambia riprovando: non si ripaga
    assert out["costo"] == 0.002                           # ma quello speso si conta


def test_il_contesto_dei_gruppi_esistenti_arriva_al_modello(registrate, bozza_buona):
    chiama = registrate(bozza_buona)
    esegui(chiama, esistenti=[{"nome": "Tirocinio", "categorie": ["Pratica"], "titoli": ["Registro ore"]}])
    assert "Tirocinio" in chiama.chiamate[0]["messaggi"][0]["content"]


def test_avanza_arriva_fino_alla_chiamata_vera(monkeypatch, bozza_buona):
    """Senza `chiama` finto il grafo passa da claude.chiedi, portandosi dietro `avanza`."""
    def chiedi_a_pezzi(modello, system, messaggi, schema, max_tokens=None, avanza=None):
        avanza(1); avanza(2)
        return bozza_buona, 0.004
    monkeypatch.setattr(G.claude, "chiedi", chiedi_a_pezzi)
    visti = []
    G.crea_grafo(None, visti.append).invoke({"ambiti": ["casa"], "descrizione": "bollette"})
    assert visti == [1, 2]
