import json, pathlib, sys

SERVER = pathlib.Path(__file__).resolve().parents[1]
RADICE = SERVER.parent
sys.path.insert(0, str(SERVER))

import pytest

from app import config as _config


@pytest.fixture(autouse=True)
def con_le_prove():
    """Le prove per persona sono spente in produzione, accese qui.

    Il meccanismo esiste ancora e va provato: QUOTA_LIBERA e' solo
    l'interruttore. I test che vogliono il comportamento vero - nessun
    limite - lo riaccendono da se'.
    """
    prima = _config.QUOTA_LIBERA
    _config.QUOTA_LIBERA = 0
    yield
    _config.QUOTA_LIBERA = prima


def _fixture(nome):
    return json.loads((RADICE / "tests" / "fixtures" / nome).read_text(encoding="utf-8"))

@pytest.fixture
def bozza_buona():
    """Risposta registrata buona: la stessa bozza che usano i test dell'app."""
    return _fixture("bozza-esempio.json")

@pytest.fixture
def bozza_rotta():
    """Risposta registrata con problemi: colore fuori palette, categoria inventata, gruppo fuori dalle viste."""
    return _fixture("bozza-rotta.json")

@pytest.fixture
def registrate():
    """Costruisce un `chiama` finto che restituisce le risposte date, una per giro."""
    def fabbrica(*risposte, costo=0.004):
        chiamate = []
        def chiama(modello, system, messaggi):
            chiamate.append({"modello": modello, "system": system, "messaggi": messaggi})
            r = risposte[min(len(chiamate) - 1, len(risposte) - 1)]
            if isinstance(r, Exception): raise r
            return r, costo
        chiama.chiamate = chiamate
        return chiama
    return fabbrica


@pytest.fixture
def chiedi_finto(bozza_buona):
    """Un `chiedi` registrato che risponde in base allo schema che gli chiedono.

    Tiene il conto delle chiamate, così i test guardano quale modello è stato
    usato per quale file.
    """
    import re

    from app import schemi

    def fabbrica(appunti=None, piano=None, bozze=None, costo=0.002, guai=None):
        chiamate = []
        giri_componi = [0]
        def chiedi(modello, system, messaggi, schema, max_tokens=None):
            # estrai gira in parallelo: l'ordine di questa lista non è garantito,
            # quindi il file si riconosce dal numero che sta nel prompt
            dentro = re.search(r"file n\. (\d+)", system)
            indice = int(dentro.group(1)) if dentro else -1
            chiamate.append({"modello": modello, "system": system, "messaggi": messaggi,
                             "schema": schema, "indice": indice})
            if schema is schemi.APPUNTI:
                if guai and indice in guai: raise guai[indice]
                return {"appunti": appunti if appunti is not None else [{
                    "titolo": "Prova", "descrizione": "una riga", "punti": ["primo", "secondo"],
                    "citazione": "", "argomento": "prove", "immagine_utile": False}]}, costo
            if schema is schemi.RAGGRUPPA:
                return piano if piano is not None else {"gruppi": [{
                    "nome": "Prove", "categorie": [{"nome": "Uno", "colore": "#CFF0D8"}],
                    "appunti": [{"indici": [0], "categoria": "Uno"}]}]}, costo
            scelte = bozze if bozze is not None else [bozza_buona]
            r = scelte[min(giri_componi[0], len(scelte) - 1)]
            giri_componi[0] += 1
            if isinstance(r, Exception): raise r
            return r, costo
        chiedi.chiamate = chiamate
        return chiedi
    return fabbrica


@pytest.fixture
def eventi_di():
    """Legge un flusso SSE: [(nome, dati), ...]"""
    def leggi(testo):
        fuori = []
        for blocco in testo.strip().split("\n\n"):
            nome = dati = None
            for riga in blocco.splitlines():
                if riga.startswith("event: "): nome = riga[7:]
                elif riga.startswith("data: "): dati = json.loads(riga[6:])
            if nome: fuori.append((nome, dati))
        return fuori
    return leggi
