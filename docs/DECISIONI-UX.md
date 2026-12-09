# Decisioni di interfaccia già prese

Sono state discusse e provate una per una. Se una nuova funzione le tocca, chiedi prima.

## Generale
- Interfaccia in italiano, minimale. Nessun testo d'aiuto in grigio che spiega la schermata.
- Tema: automatico, chiaro o scuro (pulsante a mezza luna).
- Il nome "Stick Note" non compare in alto: c'è il nome della vista.
- Nell'interfaccia un biglietto si chiama **stick**, mai "post-it": la parola resta solo nei dati (chiavi `postit-*`, campo `postit` degli schemi), dove cambiarla romperebbe i salvataggi già fatti.

## Viste (in alto a sinistra)
- **Nella barra c'è una riga sola: la vista che stai guardando, che fa da titolo.** Prima la pila era sempre aperta (3 viste, poi "…", poi "+ Nuova vista"): 142 px di intestazione sempre lì, anche mentre guardi gli stick, e accanto la casella "Cerca" lasciava 100 px di vuoto. Ora l'intestazione sta in ~140 px invece di ~240.
- Clic sul titolo: **il pannello delle viste**, che è tutto quello che riguarda le viste e nient'altro — l'elenco completo (clic per cambiarla, trascinamento per riordinarle), "+ Nuova vista", "Duplica questa vista", "Elimina questa vista". Doppio clic sul titolo: rinomina sul posto (nome vuoto = si chiama come i suoi gruppi).
- Niente più "…": dentro un pannello ci stanno tutte, e si scorre se sono tante.
- **"+ Nuova vista" è l'ultima riga dell'elenco**: non è una vista, quindi non sta dentro la riga di nessuna. Crea una vista vuota **in fondo** — sempre nello stesso posto, qualunque sia quella attiva — e apre il pannellino dei gruppi da aggiungere, perché una vista senza gruppi non mostra niente.
- Il **duplicato** invece nasce subito sotto il suo originale: si chiama "X · 2" e quel nome si capisce solo lì accanto.
- Elimina questa vista: finestra di conferma; se porta via gruppi che esistono solo lì, lo dice.
- Ogni vista ricorda: gruppi, filtri accesi, ordine, stick aperti, misure.

## Gruppi
- Ogni gruppo vive in almeno una vista; un gruppo può stare in più viste (stessi stick).
- **Dei gruppi ci si occupa sulla riga dei gruppi**, non in un menu sotto il titolo della vista: interagisci con la vista e ti occupi della vista, interagisci con il gruppo e ti occupi del gruppo. (Nei dati «quali gruppi stanno in questa vista» resta una proprietà della vista — `vista.sel` — ma il posto dove quella cosa la senti è la riga dei gruppi.)
- Il chip filtra. La **×**, che si fa vedere passandoci sopra, **toglie il gruppo da questa vista**: il gruppo resta al mondo, con i suoi stick, e lo rimetti col "+". Se però questa è la sua **unica** vista, toglierlo lo farebbe sparire: allora la × chiede conferma ("Eliminare «X» (N stick)?", primo clic arma, secondo esegue) e lo elimina davvero.
- **Doppio clic sul nome**: rinomina sul posto. Il campo prende il posto del chip intero, non del nome dentro: dentro un pulsante la barra spaziatrice lo premerebbe a ogni parola.
- Il **"+"** in fondo alla riga apre i gruppi che non sono in questa vista (coi loro stick) e "Nuovo gruppo". Aggiungere un gruppo non lo crea né lo copia: lo mette a disposizione di questa vista.
- I gruppi rimasti fuori da ogni vista (dati vecchi, import) prendono una vista loro; quelli vuoti spariscono.

## Filtri (sotto la barra)
- **La ricerca sta a destra, in cima alla riga dei filtri**: cerca dentro la vista che guardi, quindi sta coi filtri e non col titolo. Sul telefono resta la sua riga intera, sopra i filtri, perché là la riga dei chip scorre di lato e la casella scomparirebbe scorrendo.
- Riga dei gruppi: c'è **sempre**, anche con un gruppo solo, perché è la casa dei gruppi. "Gruppi N" compare solo da due gruppi in su; il "+" sempre.
- Riga delle categorie: "Categorie N" + un interruttore per categoria. Con più gruppi, le categorie con lo stesso nome si sommano.
- Più interruttori accesi insieme; spento l'ultimo = tutti.
- "+ Stick" usa il primo gruppo acceso e, se è accesa una sola categoria, la propone. Uno stick appena salvato accende il suo gruppo e la sua categoria.

## Stick
- Titolo + descrizione + sezioni stile quaderno: "+ Sezione", "+ Codice", "+ Immagine"; ogni sezione con titolo facoltativo e icona copia dentro la cella; immagini piccola/standard, "+" per aggiungerne altre, clic per ingrandire.
- Chiuso: una colonna, forma piccola. Aperto: quadrato di due colonne con scorrimento interno; se l'hai ridimensionato si riapre all'ultima misura. "Chiudi" lo riporta piccolo.
- In basso a destra da aperto: matita (modifica), freccia che esce (inoltra), cestino (primo clic "Conferma"), chiudi (frecce verso l'interno).
- **Inoltra** apre un pannellino dentro lo stick: i gruppi divisi **per vista**, col nome della vista come etichetta («mandarlo in un'altra vista» vuol dire metterlo in un gruppo che sta là, e senza il nome non sai quale). Un gruppo che vive in più viste compare una volta sola, sotto la prima. Il nome del gruppo lo **sposta**, la doppia scatola accanto lo **copia**. La categoria non lo segue: nel gruppo nuovo si cerca una categoria con lo stesso nome, come fa l'import, e se non c'è lo stick diventa una Nota. Le immagini sono condivise per id, quindi una copia non le duplica. Con un gruppo solo il comando non compare: non c'è dove mandarlo.
- Ridimensionamento dai bordi destro/inferiore e dall'angolo, a scatti di colonna; doppio clic sul bordo = misura di base. Solo da aperto.
- Spostamento: trascinamento, oppure frecce che compaiono avvicinandosi a un bordo (ferme a metà lato); dopo un clic anche Invio e frecce della tastiera.
- **Il modulo è sempre una finestra centrata**, sia per uno stick nuovo sia per la modifica, e finché è aperta non si tocca il resto. Prima la modifica prendeva il posto dello stick dentro la griglia, con la stessa misura: bastava cambiare vista perché restasse lì sopra, aperta su uno stick che in quella bacheca non c'è.
- Da quella finestra si esce con Annulla. **Escape e il clic sul fondale la chiudono solo se non hai scritto niente**: con della roba dentro un Escape distratto ti butterebbe via le correzioni.

## Barra in alto
- Cerca, "⋯", Crea una bacheca (una griglia con il "+"), Carica e riassumi (scintilla), Carica (freccia), Salva (floppy), tema.
- **Sul computer il menu "⋯" non c'è.** Ogni comando ha un pulsante suo nella barra, e un menu che si apre su una voce sola è un clic buttato. "Ordine alfabetico" e "Chiudi tutti gli stick" stanno in fondo alla riga dei filtri, dove si vedono senza aprire niente, e sono **due interruttori, non due comandi a senso unico**: "A–Z" diventa "Il mio ordine" e l'ordine fatto a mano si mette da parte invece di cancellarsi, "Chiudi tutti" diventa "Riapri" e rimette quelli che hai chiuso (si ricorda nella disposizione della vista, quindi resiste a un ricaricamento; apri uno stick a mano e il "riapri" si azzera, perché hai scelto tu). Prima si potevano premere una volta sola: sparivano, e non si tornava indietro; "Chiave tua" non c'è — nessuno incolla la propria chiave API per provare un'app di appunti — e torna solo con `?chiave` nell'indirizzo, che è anche l'unica cosa capace di far ricomparire i "⋯" su un computer.
- **Sul telefono il "⋯" resta**, perché sotto i 600 px la barra non ha spazio per i pulsanti: dentro ci va quello che da fuori sparisce — Crea una bacheca, Carica e riassumi, Carica, Salva.
- "Crea una bacheca" e la scintilla ci sono solo con un backend configurato (`data-api`) o con una chiave propria: senza, sarebbero pulsanti che non fanno niente. L'icona della bacheca è una griglia di riquadri con un "+" nell'angolo: dice "bacheca" e "crea" senza prendere in prestito le scintille, che vogliono dire "ci pensa il modello".
- Salva scarica `Stick Note AAAA-MM-GG HH-MM.json`. Carica chiede: Annulla / Aggiungi a quelli che ho / Sostituisci tutto. **A bacheca vuota c'è un pulsante solo, "Crea la bacheca"**: non c'è niente da sostituire né a cui aggiungere, e due pulsanti che fanno la stessa cosa sono una domanda finta.
- Dopo un import dall'anteprima, la vista appena creata diventa quella attiva: è quella che l'utente si aspetta di vedere.
- La finestra della chiave, che si raggiunge con `?chiave`, dice in una riga, a piena leggibilità e non in grigio, dove va a finire: è una cosa che chi incolla una chiave ha il diritto di sapere, quindi non è un testo d'aiuto di quelli che evitiamo.

## Il gruppo in basso a destra
- Tre pulsanti sovrapposti nell'angolo, dal basso: **"+"** (nuovo stick, il pulsante che stava in alto a destra), **microfono** (detti un appunto), **foglio** (scrivi un appunto). Il "+" è il più grande e sta dove arriva il pollice.
- Appunto e microfono **ci sono solo con un backend** (`data-api`), come la scintilla: senza, sarebbero pulsanti che non fanno niente. Il "+" c'è sempre.
- **L'appunto è un biglietto scritto di fretta**: scrivi (o detti) due righe, il server ci mette un titolo, e nasce uno stick con titolo e descrizione e nessuna sezione, nella vista "Bozze". Niente gruppo da scegliere, niente categoria: se serve di più c'è il "+". Dopo si finisce sulla vista "Bozze", con lo stick aperto: è lì che si corregge il titolo se non piace.
- **Mentre registra** il microfono diventa una pastiglia con il quadratino di stop e i secondi che salgono; si ferma da sé a due minuti ("oltre non è un appunto"), e Escape butta via la registrazione senza mandarla.
- **La dettatura è dal vivo**: il testo compare nella casella mentre parli, e il pannello si apre solo quando il ponte risponde. "Crea" chiude il microfono, aspetta l'ultima trascrizione e manda. Il microfono flottante resta il tasto per fermare solo nel ripiego, perché lì il pannello non è aperto: con il pannello aperto lo coprirebbe.
- **I tasti della dettatura stanno dentro la casella**, in basso a destra, come nel composer di Claude. A riposo c'è solo il **microfono**; mentre detti al suo posto compaiono il **quadrato** (pausa, che diventa ▶ per riprendere) e l'**invio** — pallino rosso e secondi accanto. L'invio fa la cosa principale del pannello e si chiama come il suo pulsante: "Crea" nell'appunto, "Crea la mia bacheca" nell'onboarding, "Riassumi" in carica e riassumi; è spento quando è spento quello.
- **Il microfono è in tre caselle**: l'appunto, "Raccontami in due righe" dell'onboarding, "Oppure incolla del testo" di carica e riassumi. Serve solo a scrivere più in fretta. Una **traccia audio caricata** non passa di qui: va a Whisper tutta insieme, che per un file è più efficace e costa un terzo.
- **Dettare non cancella quello che hai scritto**: si detta in coda. E l'avviso su dove va la registrazione si dice **una volta sola per tutte e tre le caselle**, non una per casella.
- **Correggere a mano, o mettere in pausa, chiude il turno** (`{t:"taglia"}` al server, che gira una commit a OpenAI). Non è un dettaglio di protocollo: la sessione è configurata senza `turn_detection`, quindi il turno lo chiudiamo noi, e finché non lo chiudiamo l'item è sempre lo stesso. Siccome una correzione a mano scarta l'item in volo — se no la trascrizione ti riscriverebbe sopra — senza il taglio la **prima correzione ammazzava la dettatura per il resto della sessione**: microfono acceso, secondi che contano, testo che non arriva più. In pausa il taglio serve anche a far diventare testo la mezza frase rimasta appesa. Un taglio senza audio nuovo non si manda: a buffer vuoto OpenAI risponde con un errore, e un errore qui spegne la dettatura.
- **Se il ponte non si apre** (rete, server vecchio, origine rifiutata) si registra e si trascrive alla fine, come prima, e un toast lo dice. La funzione non sparisce mai del tutto.
- **Il pannello è nudo**: la casella in cui scrivere e i due pulsanti, nient'altro. Un appunto di fretta non si spiega.
- Dove va a finire la roba si dice lo stesso, ma una volta sola e nel momento giusto: a appunto fatto, "è in Bozze, il testo è passato da Claude"; e **prima** di aprire il microfono, che la registrazione va a OpenAI — lì con Annulla e Detta, perché è il momento in cui si decide. Tutti e due si zittiscono con "Non mostrare più questo messaggio" e tornano a essere un toast. Non una casella da spuntare a ogni giro come in "Carica e riassumi": per un appunto da dieci secondi sarebbe un ostacolo ogni volta.

## Attesa dell'agente
- Onboarding e «Carica e riassumi» non mostrano una barra di avanzamento finta: dicono cosa sta succedendo davvero. Nell'onboarding è il numero di stick già scritti, letto dal flusso di risposta; in «Carica e riassumi» sono le fasi del grafo. Se il numero non si può sapere (chiave propria, nessuno streaming), si dice solo che si sta preparando.
- Accanto al messaggio di stato tre puntini pulsano finché sta lavorando. Non misurano niente — i primi secondi sono il modello che ragiona e non si possono contare — ma senza di loro lo schermo sembra fermo. Si fermano con `prefers-reduced-motion`.

## Primo avvio
- **Dove c'è un backend configurato** (`data-api` sull'`<html>`) il primo avvio mostra la schermata di onboarding (`docs/SPEC-agenti.md` §5) e **la bacheca dietro resta vuota**. Nessun esempio addosso: una bacheca piena di roba che non è tua, senza un modo per tornare indietro, è peggio della sorpresa di vedere la propria nascere. Il pulsante secondario è "Inizia da zero", che chiude e lascia la bacheca vuota con la sua carta "+ Stick"; **se degli stick ci sono già, quel pulsante diventa "Torna alla bacheca"** — con due soli pulsanti che vanno avanti, riaprire l'onboarding sembrava aver fatto perdere la bacheca di prima (non è così: dopo la generazione l'anteprima offre "Aggiungi", e la scelta forte è quella che non cancella).
- **Dopo "Inizia da zero" non si apre una finestra**: una riga che passa da sola dice che la bacheca la puoi far scrivere dal pulsante in alto a destra, e **quel pulsante lampeggia** per un paio di secondi, così la frase indica una cosa che vedi invece di descrivere dov'è. Sul telefono il comando sta nel menu "⋯", e lampeggia il "⋯". Chi ha chiesto meno animazioni (`prefers-reduced-motion`) lo vede acceso fisso. Tornando alla propria bacheca non si dice niente: il comando l'hai appena usato.
- **Dalla seconda bacheca in poi** (il pulsante "Crea una bacheca", a bacheca già piena) l'anteprima offre anche "Aggiungi a quelli che ho", ed è quella la scelta forte: la seconda bacheca non deve cancellare la prima per sbaglio. "Sostituisci tutto" dice quanti stick e quante viste butta via e vuole un secondo clic — non una seconda finestra, perché l'anteprima è già un modale e se la coprirebbe.
- L'onboarding segna di essere stato offerto (`postit-esempi` a "1") e si rioffre a ogni avvio finché non è finito, cioè finché non crei la bacheca o premi "Inizia da zero" (che scrivono "4"). Annullare l'anteprima non brucia il primo avvio. Il segno serve anche a non far ripartire i pacchetti di esempio: subito dopo il primo avvio esiste già il gruppo "Generale", quindi la bacheca non risulta più vuota.
- **Senza `data-api`** niente cambia: se il file contiene `<script type="application/json" id="demo">` il primo avvio lo carica (il file che si scarica, e la pagina pubblica se un giorno la pubblichiamo senza backend); altrimenti partono i pacchetti di esempio. Così resta `app/stick-note.html` aperto da `file://`, e con lui i test.
