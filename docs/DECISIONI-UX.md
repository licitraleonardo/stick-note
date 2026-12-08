# Decisioni di interfaccia già prese

Sono state discusse e provate una per una. Se una nuova funzione le tocca, chiedi prima.

## Generale
- Interfaccia in italiano, minimale. Nessun testo d'aiuto in grigio che spiega la schermata.
- Tema: automatico, chiaro o scuro (pulsante a mezza luna).
- Il nome "Stick Note" non compare in alto: c'è il nome della vista.
- Nell'interfaccia un biglietto si chiama **stick**, mai "post-it": la parola resta solo nei dati (chiavi `postit-*`, campo `postit` degli schemi), dove cambiarla romperebbe i salvataggi già fatti.

## Viste (in alto a sinistra)
- Pila delle viste, una per riga, nel loro ordine. Quella attiva è grande, con il "+" alla sua sinistra.
- Si vedono al massimo 3 viste; se sono di più compare una riga "…" che le mostra tutte.
- Clic su un'altra vista: ci passi. Clic sul nome della vista attiva: menu dei gruppi. Doppio clic sul nome: rinomina sul posto (nome vuoto = si chiama come i suoi gruppi).
- Le righe si riordinano trascinandole.
- "+" crea una vista vuota subito sotto e apre il menu con "Aggiungi gruppo".
- Nel menu: Duplica questa vista (copia gruppi, filtri, disposizione), Elimina questa vista (finestra di conferma; se porta via gruppi che esistono solo lì, lo dice).
- Ogni vista ricorda: gruppi, filtri accesi, ordine, stick aperti, misure.

## Gruppi
- Ogni gruppo vive in almeno una vista; un gruppo può stare in più viste (stessi stick).
- Menu della vista: solo i gruppi di quella vista (clic sul nome = rinomina, numero di stick, cestino), poi "+ Nuovo gruppo", "+ Aggiungi gruppo" (gli altri gruppi, più "Tutti i gruppi").
- Cestino: finestra in sovrimpressione. Se il gruppo sta anche in altre viste: "Solo questa vista" / "In tutte le viste". Se sta solo lì: "Eliminare «X» (N stick)?" con Elimina.
- I gruppi rimasti fuori da ogni vista (dati vecchi, import) prendono una vista loro; quelli vuoti spariscono.

## Filtri (sotto la barra)
- Riga dei gruppi (solo se la vista ne ha più di uno): "Gruppi N" + un interruttore per gruppo.
- Riga delle categorie: "Categorie N" + un interruttore per categoria. Con più gruppi, le categorie con lo stesso nome si sommano.
- Più interruttori accesi insieme; spento l'ultimo = tutti.
- "+ Stick" usa il primo gruppo acceso e, se è accesa una sola categoria, la propone. Uno stick appena salvato accende il suo gruppo e la sua categoria.

## Stick
- Titolo + descrizione + sezioni stile quaderno: "+ Sezione", "+ Codice", "+ Immagine"; ogni sezione con titolo facoltativo e icona copia dentro la cella; immagini piccola/standard, "+" per aggiungerne altre, clic per ingrandire.
- Chiuso: una colonna, forma piccola. Aperto: quadrato di due colonne con scorrimento interno; se l'hai ridimensionato si riapre all'ultima misura. "Chiudi" lo riporta piccolo.
- In basso a destra da aperto: matita (modifica), cestino (primo clic "Conferma"), chiudi (frecce verso l'interno).
- Ridimensionamento dai bordi destro/inferiore e dall'angolo, a scatti di colonna; doppio clic sul bordo = misura di base. Solo da aperto.
- Spostamento: trascinamento, oppure frecce che compaiono avvicinandosi a un bordo (ferme a metà lato); dopo un clic anche Invio e frecce della tastiera.
- La modifica si apre al posto dello stick, con la stessa misura.

## Barra in alto
- Cerca, "⋯", Carica e riassumi (scintilla), Carica (freccia), Salva (floppy), tema.
- Nei "⋯" ci sta solo quello che non ha un posto suo: "Crea una bacheca" (col backend) e, sul telefono, i tre pulsanti che la barra non ha spazio di mostrare. "Ordine alfabetico" e "Chiudi tutti gli stick" stanno in fondo alla riga dei filtri, dove si vedono senza aprire niente; "Chiave tua" non c'è — nessuno incolla la propria chiave API per provare un'app di appunti — e torna solo con `?chiave` nell'indirizzo. Se dentro non resta niente, i "⋯" si nascondono.
- I "⋯" prima sul computer comparivano solo con Ordine alfabetico / Chiudi tutti. Da quando il menu contiene "Chiave tua", qualcosa da fare c'è sempre, quindi si vedono sempre: la regola era "compare quando serve", e non è cambiata.
- La scintilla c'è solo con un backend configurato (`data-api`), come l'onboarding: senza, sarebbe un pulsante che non fa niente. Sul telefono sta nel "⋯", insieme a Carica e Salva.
- Sul telefono Carica e Salva stanno nel "⋯".
- Salva scarica `Stick Note AAAA-MM-GG HH-MM.json`. Carica chiede: Annulla / Aggiungi a quelli che ho / Sostituisci tutto.
- Dopo un import dall'anteprima, la vista appena creata diventa quella attiva: è quella che l'utente si aspetta di vedere.
- Nel menu "⋯": "Crea una bacheca" (solo con un backend o una chiave propria) e "Chiave tua". La finestra della chiave dice in una riga, a piena leggibilità e non in grigio, dove va a finire: è una cosa che chi incolla una chiave ha il diritto di sapere, quindi non è un testo d'aiuto di quelli che evitiamo.

## Attesa dell'agente
- Onboarding e «Carica e riassumi» non mostrano una barra di avanzamento finta: dicono cosa sta succedendo davvero. Nell'onboarding è il numero di stick già scritti, letto dal flusso di risposta; in «Carica e riassumi» sono le fasi del grafo. Se il numero non si può sapere (chiave propria, nessuno streaming), si dice solo che si sta preparando.
- Accanto al messaggio di stato tre puntini pulsano finché sta lavorando. Non misurano niente — i primi secondi sono il modello che ragiona e non si possono contare — ma senza di loro lo schermo sembra fermo. Si fermano con `prefers-reduced-motion`.

## Primo avvio
- **Dove c'è un backend configurato** (`data-api` sull'`<html>`) il primo avvio mostra la schermata di onboarding (`docs/SPEC-agenti.md` §5) e **la bacheca dietro resta vuota**. Nessun esempio addosso: una bacheca piena di roba che non è tua, senza un modo per tornare indietro, è peggio della sorpresa di vedere la propria nascere. Il pulsante secondario è "Inizia da zero", che chiude e lascia la bacheca vuota con la sua carta "+ Stick".
- **Senza `data-api`** niente cambia: se il file contiene `<script type="application/json" id="demo">` il primo avvio lo carica (il file che si scarica, e la pagina pubblica se un giorno la pubblichiamo senza backend); altrimenti partono i pacchetti di esempio. Così resta `app/stick-note.html` aperto da `file://`, e con lui i test.
