"""L'unico punto che parla con l'API di Claude.

I test gli passano al posto suo una risposta registrata, così la suite non
chiama mai l'API vera e non costa niente.
"""
import json

from . import config, costi

class ErroreModello(Exception):
    def __init__(self, messaggio, costo=0.0, codice="modello"):
        super().__init__(messaggio)
        self.costo, self.codice = costo, codice

MARCA = '"fonti":'            # l'ultima chiave di un post-it: quando arriva, quel post-it c'è

class Contatore:
    """Conta i post-it finiti mentre il JSON arriva a pezzi.

    Cerca `"fonti":`, l'ultima chiave di ogni post-it nello schema, e tiene una
    coda di caratteri perché la chiave può arrivare spezzata tra due pezzi.
    """

    def __init__(self, marca=MARCA):
        self.marca, self.coda, self.visti = marca, "", 0

    def aggiungi(self, pezzo):
        testo = self.coda + pezzo
        self.visti += testo.count(self.marca)
        # tengo meno di una marca: così quella già contata non si conta di nuovo
        self.coda = testo[1 - len(self.marca):] if len(self.marca) > 1 else ""
        return self.visti

_client = None

def _cliente():
    global _client
    if _client is None:
        import anthropic
        _client = anthropic.Anthropic(api_key=config.CHIAVE)
    return _client

def chiedi(modello, system, messaggi, schema, max_tokens=None, avanza=None):
    """Una chiamata con output strutturato. Torna (dizionario, costo in euro).

    Con `avanza` la risposta arriva a pezzi e `avanza(n)` viene chiamata ogni
    volta che un altro post-it è finito, così l'attesa si vede mentre scrive.
    """
    opzioni = dict(
        model=modello, max_tokens=max_tokens or config.MAX_TOKENS, system=system, messages=messaggi,
        output_config={"format": {"type": "json_schema", "schema": schema}, "effort": config.EFFORT},
    )
    if avanza is None:
        r = _cliente().messages.create(**opzioni)
    else:
        conta = Contatore()
        with _cliente().messages.stream(**opzioni) as flusso:
            for pezzo in flusso.text_stream:
                prima = conta.visti
                if conta.aggiungi(pezzo) > prima:
                    avanza(conta.visti)
            r = flusso.get_final_message()
    costo = costi.euro(modello, r.usage)
    if r.stop_reason == "refusal":
        quale = getattr(getattr(r, "stop_details", None), "category", None)
        raise ErroreModello(f"richiesta rifiutata dal modello ({quale or 'senza categoria'})", costo, "rifiuto")
    if r.stop_reason == "max_tokens":
        raise ErroreModello("risposta troncata: alza MAX_TOKENS", costo, "troncata")
    testo = next((b.text for b in r.content if getattr(b, "type", "") == "text"), "")
    try:
        return json.loads(testo), costo
    except ValueError:
        raise ErroreModello("il modello non ha risposto con JSON valido", costo, "json")
