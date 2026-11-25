import json, pathlib, sys

SERVER = pathlib.Path(__file__).resolve().parents[1]
RADICE = SERVER.parent
sys.path.insert(0, str(SERVER))

import pytest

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
