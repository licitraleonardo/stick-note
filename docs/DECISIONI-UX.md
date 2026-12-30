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

## La prima riga: vista, gruppi, categorie
- **Stanno tutti e tre sulla stessa riga**, in quest'ordine, col "+" dei gruppi in mezzo: la vista contiene i gruppi, i gruppi contengono le categorie, e leggerlo da sinistra a destra è leggere la gerarchia. A destra, in fondo, le solite icone.
- Quando non ci sta — undici categorie non ci stanno — **la riga va a capo da sola**: su un computer è meglio dello scorrimento laterale, che nasconde le cose senza dirlo.
- Il **chevron sull'etichetta** ("Gruppi N", "Categorie N") **chiude il suo blocco** e lascia solo l'etichetta; il clic sul nome resta "tutti", com'era. Col blocco dei gruppi chiuso se ne va anche il "+": per aggiungere un gruppo prima lo riapri. Ogni vista si ricorda cos'ha chiuso.
- Riga dei gruppi: c'è **sempre**, anche con un gruppo solo, perché è la casa dei gruppi. "Gruppi N" compare solo da due gruppi in su; il "+" sempre.

## La riga sotto: cerca, ordine, annulla
- **Nella barra due chip soli: «Gruppi» e «Categorie».** Il clic apre un pannello — come la pila delle viste — dove ogni gruppo e ogni categoria ha la sua casella da spuntare. **Le spunte funzionano come un filtro normale: spuntato = lo vedi.** Apri la vista e sono spuntati tutti, quindi vedi tutto; togli una spunta e quello sparisce; togli tutte le spunte e la bacheca è vuota, con scritto «Nessuno stick». Prima era al contrario — «nessuna spunta» voleva dire «tutti» — e nessuno lo indovinava: con tutti i gruppi scelti le caselle restavano vuote. Prima i chip stavano tutti in riga, uno per gruppo e uno per categoria, col chip acceso invertito a fondo nero: con sette gruppi e undici categorie l'intestazione era una parete di pillole e non si capiva più cosa fosse acceso. Ora l'intestazione sta in **una riga di ~62 px**, e l'etichetta dice cosa hai spuntato («Categorie: Nota», «Gruppi: 3 spuntati», «Categorie: nessuna») e quanti stick restano. Se è tutto spuntato dice solo «Gruppi», che è il caso normale e non ha niente da aggiungere.
- **Dopo «Categorie» c'è «Stick»**, lo stesso pannello con una riga per stick: la casella lo toglie da questa vista, la × lo elimina davvero (con la domanda). L'etichetta conta solo i nascosti («Stick: 2 nascosti»), mai i nomi: con trentacinque stick l'elenco dei visibili non direbbe niente, e il numero dei nascosti è l'unica cosa che cambia. In cima, se ce n'è qualcuno fuori, «Mostra tutti». Nel pannello ci sono anche gli stick che i filtri di sopra hanno già tolto? No: il pannello degli stick mostra solo quelli che gruppi e categorie lasciano passare, e un nascosto in un gruppo che esce dalla vista si scorda — se no uno stick poteva restare invisibile per un filtro che non vedevi più.
- **Il tastino per nascondere sta in basso a sinistra dello stick**, un occhio sbarrato che compare al passaggio del mouse come la puntina. Toglie quello stick da questa vista e lo dice: ««X» nascosto: lo ritrovi in Stick». Nascondere non cancella niente ed è roba della vista, non dello stick: lo stesso stick può essere nascosto qui e visibile nella vista accanto. Con la vista bloccata il tastino non c'è, come la × del pannello.
- **Il salvataggio tiene i NON spuntati** (`flt.v = 2`), non gli spuntati: così «niente filtro» resta la lista vuota, un gruppo o una categoria che nasce adesso arriva già spuntata, e i salvataggi vecchi si girano al primo disegno. Lo stick appena fatto rimette la spunta al suo gruppo e alla sua categoria, se le aveva perse: non ha senso crearlo e non vederlo.
- **Dentro il pannello dei gruppi c'è tutto quello che li riguarda**: la casella, la × che toglie il gruppo da questa vista (o lo elimina, se questa è la sua unica casa), il doppio clic sul nome per rinominarlo, i gruppi da aggiungere alla vista e «+ Nuovo gruppo».
- **La × chiede sempre conferma, e la domanda dice quale delle due cose sta per fare**: «Eliminare «Casa» da questa vista?» quando il gruppo vive anche altrove — e lì resta, è il modo normale di spostare un gruppo da una vista a un'altra — oppure «Eliminare definitivamente «progetti»?» quando questa è la sua unica casa, perché allora spariscono anche i suoi stick (Annulla li rimette). Prima la prima delle due non chiedeva niente: un clic e una colonna spariva, senza sapere se l'avevi persa o spostata.
- **I gruppi da aggiungere si aprono a esplosione, per vista**: sotto «AGGIUNGI GRUPPO» ci sono le altre viste, una riga per una col numero dei suoi gruppi, e il clic apre la vista e mostra i gruppi da spuntare. Un gruppo da solo dice poco — «Casa» di chi? — mentre la vista dove vive lo colloca; e con sette viste un elenco piatto di gruppi non ci stava in uno schermo. Lo stesso per le categorie, con la × per quelle tue. **«Nuovo gruppo» chiude la lista dei gruppi di questa vista**, non il pannello: è l'ultimo posto dove guardi se quello che cerchi non c'è, e l'elenco sotto si chiama «Aggiungi gruppo da vista», che è quello che fa.
- **Una riga sola.** I comandi della bacheca — crea, carica e riassumi, carica, salva, tema — stavano in fila nella barra, un'icona per uno. Adesso stanno tutti nel menu **⋯**: un clic in più per ognuno, in cambio di un'intestazione che a bacheca aperta sta in ~119 px invece di ~199, con ricerca, annulla, avanti e ordine sullo stesso livello della vista e dei chip. Quando la riga non basta — schermo stretto, tanti chip — il blocco di destra scende sotto tutto intero, invece di spingere fuori la pagina. Sul telefono si scioglie nella barra: il ⋯ accanto al titolo, la ricerca su una riga sua.
- **Il lucchetto, a sinistra del nome della vista**, la blocca: niente rinomina, niente × sui gruppi né sulle categorie, niente «+», niente elimina o duplica, gli stick non si trascinano né si ridimensionano, **non si aprono e non si chiudono** (anche aprirne uno cambia come la bacheca è messa: occupa due colonne e sposta gli altri) e non si fissano. Per leggere uno stick c'è il **focus**, che resta libero: col mouse l'occhio compare passandoci sopra, sul telefono — dove il mouse non c'è — resta visibile su ogni stick, se no da bloccata non apriresti più niente. Modificare il testo, cestinare e creare stick restano liberi: il lucchetto è sulla vista, non su di loro. Sta nel salvataggio (`vista.lock`), quindi una bacheca condivisa arriva bloccata com'era.
- **Annulla e avanti sono due frecce e basta**, senza scritta: il nome lo dice il titolo al passaggio del mouse, e la riga resta corta.
- **Fuori dal menu resta solo la scintilla di «Carica e riassumi»**, a sinistra della ricerca: è il motivo per cui l'app esiste, non un comando di servizio.
- **Allineata a destra**, sotto le icone: **la ricerca** (cerca dentro la vista che guardi, quindi sta qui e non col titolo), **Annulla**, **Avanti** e **l'ordine**. Il pannellino dell'ordine si apre verso sinistra, allineato al suo pulsante: aprendosi verso destra usciva dallo schermo e la pagina si poteva scorrere di lato. A sinistra la gerarchia, a destra i comandi — la ricerca sta a destra da sempre, e lì è rimasta. Sul telefono la ricerca si prende la sua riga intera e il resto torna a sinistra, perché là i chip scorrono di lato e una casella in mezzo a loro sparirebbe scorrendo.
- **"Ordine" c'è sempre**, e dice quale ordine hai: A–Z, Z–A, Più recente, Dal meno recente. Prima era un interruttore che spariva appena premuto e sapeva fare solo A–Z: ma se si può ordinare dalla A alla Z si può anche fare il contrario, e per data. "Più recente" non chiede niente ai dati — l'id dello stick si porta dietro l'istante in cui è nato — però gli stick arrivati **insieme** da un import hanno lo stesso istante, e fra loro restano in ordine alfabetico.
- **"Il mio ordine" non è una voce dell'elenco**: ci si va trascinando uno stick, e allora il chip lo dice. L'ordine fatto a mano resta salvato anche mentre guardi la bacheca in A–Z, ma per tornarci si trascina di nuovo: un pulsante per una cosa che si fa già trascinando era un doppione.
- **"Chiudi tutti" e "Solo aperti" non ci sono.** Gli stick si chiudono uno a uno, dal tasto in alto a destra: sono pochi alla volta, e una scorciatoia che fa sparire tutto in un clic si preme per sbaglio.
- **"Annulla" e "Avanti" non sono filtri: sono la storia della bacheca.** Rimettono uno stick cancellato, il testo di prima, un gruppo con dentro i suoi stick, una vista, un import andato storto — cose che prima non tornavano più. Una mossa = un passo (i salvataggi dello stesso clic si uniscono), trenta passi, Ctrl+Z e Ctrl+Shift+Z. Copre anche **come hai messo gli stick** (uno spostato torna dov'era, uno allargato torna com'era) **e i filtri di gruppo e categoria**: un clic su un chip è una mossa come le altre. Due limiti, scelti: **non sopravvive a un ricaricamento** (la pila sta in memoria, perché trenta copie della bacheca in `localStorage` mangerebbero lo spazio che serve alla bacheca) e **non tocca l'ordine scelto, gli stick aperti, i blocchi di chip chiusi, i fissati e il lucchetto** — quelli restano come li hai adesso, anche annullando.
- Riga delle categorie: "Categorie N" + un interruttore per categoria. Con più gruppi, le categorie con lo stesso nome si sommano.
- Più interruttori accesi insieme; spento l'ultimo = tutti.
- "+ Stick" usa il primo gruppo acceso e, se è accesa una sola categoria, la propone. Uno stick appena salvato accende il suo gruppo e la sua categoria.

## Stick
- Titolo + descrizione + sezioni stile quaderno; ogni sezione con titolo facoltativo e icona copia dentro la cella; immagini piccola/standard, "+" per aggiungerne altre, clic per ingrandire.
- **Le sezioni sono di un tipo solo**, con tre interruttori dentro: **elenco puntato**, **testo esatto** (carattere a macchina, non va a capo) e **immagine**. Prima erano tre tasti — "+ Sezione", "+ Codice", "+ Immagine" — cioè tre tipi che non si potevano mischiare: per mettere una foto sotto due righe di testo servivano due sezioni, e "codice" invitava a incorniciare di grigio qualsiasi cosa (l'agente ci infilava gli allenamenti). Adesso una sezione è un titoletto, del testo e delle immagini, e gli interruttori dicono solo **come si vede** quel testo: elenco e testo esatto si escludono, l'immagine si somma a tutti e due. I salvataggi vecchi non si buttano: `code` diventa lo stile "riga", `img` una sezione con dentro solo immagini.
- **L'elenco si scrive una voce per riga** e i trattini davanti li toglie l'app, anche al salvataggio: chi ne scrive uno a mano ("- pane") non si ritrova il punto e il trattino. Lo stesso vale per quello che arriva da un file o dall'agente.
- **Il testo esatto resta**, ma non si chiama più codice: serve per un comando, una formula, un modello da copiare, cioè per le righe che vanno riportate come sono. Il carattere a macchina è l'unico modo di dire "qui gli spazi contano". Quello che cambia è chi lo sceglie: prima era un tipo di sezione con il suo tasto, e quindi la scelta di partenza; adesso è un interruttore che accendi quando serve davvero. **All'agente l'abbiamo tolto del tutto**: le sue sezioni sono testo, elenco e immagine, e un comando lo scrive in una sezione di testo.
- Chiuso: una colonna, forma piccola. Aperto: quadrato di due colonne con scorrimento interno; se l'hai ridimensionato si riapre all'ultima misura. "Chiudi" lo riporta piccolo.
- Da aperto: in alto a destra campanella (promemoria), occhio (focus) e chiudi (frecce verso l'interno); in basso a destra matita (modifica), copia, forbici (taglia), cestino (chiede conferma).
- **La campanella sta in alto, con l'occhio**, non in fondo con i comandi che cambiano lo stick: il promemoria si mette e si guarda senza aprire niente, come il focus. Da stick chiuso "chiudi" sparisce - su uno stick gia' chiuso non farebbe nulla - quindi in alto restano due icone come prima.
- **Da chiuso, in basso a destra c'e' un "..."** che apre modifica, copia, taglia ed elimina. Prima, per cambiare uno stick, bisognava per forza aprirlo: i quattro comandi esistevano solo da aperto. Quattro icone su una casella piccola sarebbero rumore, un punto solo no. Le voci fanno le stesse cose dei comandi di sopra, conferma dell'eliminazione compresa.
- **Copia e taglia, non «Inoltra»**: lo stick lo prendi e basta, e dove va lo scegli andandoci — apri la vista che vuoi e incolli, con **Ctrl+V** o col **tasto destro** (una voce sola, e compare solo se hai qualcosa in mano). Prima c'era «Inoltra», un elenco di tutti i gruppi dentro la card: dovevi riconoscere il posto da una riga di testo invece di guardarlo. Lo stick **tagliato resta al suo posto, smorto**, finché non incolli: non è sparito, è in mano. Negli appunti c'è un id, non una copia dei dati, quindi incolli sempre la versione di adesso.
- **Incollare porta nella vista il gruppo dello stick**, non lo stick in un gruppo di qui: così si porta dietro la sua categoria e resta quello che era. Il prezzo, scelto apposta: arriva tutto il gruppo, e dopo un «taglia» lo stick si vede anche dove stava, perché quel gruppo adesso è in tutte e due le viste — «taglia e incolla» vuol dire «portami qui questa colonna». **Copia** fa in più un secondo stick uguale nello stesso gruppo, ed è anche il modo di duplicare uno stick dove sta. Le immagini sono condivise per id, quindi una copia non le duplica.
- **In alto a destra quello che riguarda il guardarlo** — la puntina (fissa), l'occhio (focus) e il rimpicciolisci — **in basso quello che lo cambia**: matita, copia, taglia, cestino. Prima stavano tutti in fondo, e chiudere uno stick voleva dire andare a cercare il tasto in mezzo a quelli che lo modificano.
- **La puntina è storta come una puntina vera e si accende di rosso** quando è piantata, con lo stesso rosso e lo stesso sfondo che lo stick sia grande o rimpicciolito.
- **La bacheca si rimpicciolisce e si ingrandisce, la barra no**: dal 25% al 200% con Ctrl+rotella (solo col mouse sopra la bacheca), Ctrl + e Ctrl −, Ctrl 0 per tornare al 100%, e i due tasti −/+ con la percentuale in mezzo, che cliccata riporta al 100%. **I comandi stanno in basso a sinistra, sulla bacheca**, non nella barra in alto: sono comandi della bacheca, e lì non coprono niente — in alto a destra c'è il menu, in basso a destra il «+», in mezzo il messaggino. La barra è il comando e un comando non si rimpicciolisce. Dentro è la proprietà CSS `zoom` e non una trasformazione: così la griglia, trovandosi più spazio, ci mette **più colonne** — al 50% il doppio — che è il punto, vedere più stick insieme. **Sta nella disposizione della vista**, come l'ordine: ogni vista si ricorda a quanto l'hai lasciata. Sotto i 520 px i due tasti spariscono (sul telefono c'è il pizzico del browser), ma Ctrl +/− continua a funzionare.
- **Niente mano per scorrere**: provata e tolta. Doppio clic per entrare, trascina per scorrere, un clic per uscire — tre regole da ricordare per fare quello che la rotella fa già, e un modo in più di restare incastrati in una modalità. La bacheca è larga quanto la finestra e di lato non c'è dove andare: finché non c'è un piano infinito, scorrere è solo su e giù, e di quello se ne occupa la rotella.
- **Lo stick si prende da qualsiasi punto**, anche aperto e anche dal corpo del testo: prima lo stick aperto si trascinava solo dal titolo, e bisognava saperlo. Il prezzo è la selezione del testo: appena parte il trascinamento la selezione cominciata per sbaglio viene buttata via (doppio e triplo clic selezionano ancora, perché lì non si trascina). Il **cursore lo dice**: mano aperta dove si trascina, dito sugli stick fissati e nelle viste bloccate, che non si spostano.
- **Il lucchetto ferma anche i filtri, l'ordine e Annulla**, non solo il nome della vista e la disposizione: una vista bloccata è un piano, e cambiare le spunte la cambia. I comandi restano cliccabili e rispondono con un messaggio — «Sblocca la vista per interagire con il piano» — invece di essere spenti: un bottone spento non dice perché.
- **Uno stick fissato si riconosce dall'angolo piegato** in alto a sinistra, piccolo e nel colore della puntina: la puntina non sta più lì a dirlo. Sparisce quando lei torna, così non si sovrappongono.
- **La puntina è a scomparsa, sempre**: non sta mai ferma su uno stick, nemmeno da aperto e nemmeno quando è piantata. Compare quando ci passi sopra col mouse e si spegne ~0,7 s dopo che te ne vai, così non la perdi se sbandi col mouse. Un bottone sempre acceso su ogni stick era un rumore di fondo: la bacheca si guarda, non si comanda. **L'occhio e i comandi in basso** (matita, copia, taglia, cestino) fanno esattamente lo stesso, con gli stessi tempi: bottoni sullo stesso stick che si accendono in modo diverso sembrano cose scollegate. I comandi in basso si tengono il posto mentre sono spenti, così il testo non salta quando tornano. Uno stick aperto torna a essere un foglio scritto, non una barra di bottoni.
- **La puntina è in alto a sinistra** dello stick, da sola: è dove sta, non come lo guardi — a destra ci sono focus e rimpicciolisci. Si fissa anche da chiuso: è il caso più utile che ci sia, visto che è da chiusi che li rimescoli.
- **La puntina fissa lo stick**: tiene il posto che ha mentre gli altri si rimescolano — e non si muove nemmeno mentre trascini, che è il punto: l'anteprima lo faceva scivolare di un posto per poi rimetterlo a posto al rilascio, e si vedeva. Non si trascina più (le frecce per spostarlo non compaiono nemmeno). Sul telefono, dove il mouse non c'è, la puntina resta visibile da aperto e sugli stick fissati: se no non ci sarebbe modo di piantarla o di levarla. Sta nella disposizione della vista, come l'ordine: fissato qui, non nelle altre viste.
- **L'occhio è il focus**: lo stick si apre sopra tutto il resto, grande, e si guarda e basta — le icone di copia funzionano, le immagini si ingrandiscono, le frecce ← → passano a quello prima e a quello dopo, Escape o un clic sul fondale chiudono. Niente modifica: per quella c'è la matita.
- Ridimensionamento dai bordi destro/inferiore e dall'angolo, a scatti di colonna; doppio clic sul bordo = misura di base. Solo da aperto.
- Spostamento: trascinamento, oppure frecce che compaiono avvicinandosi a un bordo (ferme a metà lato); dopo un clic anche Invio e frecce della tastiera.
- **Il modulo è sempre una finestra centrata**, sia per uno stick nuovo sia per la modifica, e finché è aperta non si tocca il resto. Prima la modifica prendeva il posto dello stick dentro la griglia, con la stessa misura: bastava cambiare vista perché restasse lì sopra, aperta su uno stick che in quella bacheca non c'è.
- Da quella finestra si esce con Annulla. **Escape e il clic sul fondale la chiudono solo se non hai scritto niente**: con della roba dentro un Escape distratto ti butterebbe via le correzioni.

- **Buttare via qualcosa ha una faccia sola**: la domanda compare in una pastiglia accanto a quello che sparisce, con due pulsanti — Annulla e «Sì, elimina» (o «Sì, togli», che dice cosa succede: un «Sì» da solo, letto mezzo secondo dopo, non ricorda più a cosa stai rispondendo). Vale per gruppi, categorie e stick. Prima la domanda **prendeva il posto del bottone ×**: per confermare dovevi ricliccare la × che però intanto era diventata la domanda, e sulle righe strette diventava una striscia di testo senza nessun pulsante — si capiva poco e si confermava per sbaglio. Escape e il clic fuori annullano.
- **«Salva su file» e «Carica da file» non ci sono più**, né nella barra né nel menu: erano due icone e due voci per una cosa che si fa una volta ogni tanto. Caricare si fa **trascinando il file sulla bacheca** — un salvataggio, una bozza dell'agente o del testo da spacchettare, il file lo riconosce da sé — e per i salvataggi la domanda è sempre quella di prima: Annulla, «Aggiungi a quelli che ho», «Sostituisci tutto». Il prezzo, detto chiaro: **non c'è più un modo di portarsi fuori la bacheca**. Finché i dati stanno solo nel browser, se cancelli i dati del sito li perdi. Si rimette il giorno che c'è un database, o prima se serve.

## Le caselle della bacheca
- **La bacheca e' una griglia di caselle** larghe una colonna e alte 120 px, e uno stick puo' stare dove vuoi: anche lasciando caselle vuote. Prima gli stick erano una fila impacchettata — spostarne uno voleva dire infilarlo fra altri due, e il buco si richiudeva da solo. Il prezzo e' che adesso una bacheca puo' avere dei vuoti in mezzo: e' voluto, servono a raggruppare con gli occhi.
- **Finche' non sposti niente a mano, niente cambia**: la vista non ha posizioni e gli stick si impacchettano come hanno sempre fatto. Al primo spostamento la vista si segna dove sta ognuno in quel momento (quello che vedi diventa quello che e' scritto) e da li' in poi comandano le caselle.
- **Le caselle si vedono solo mentre trascini**, in trasparenza sopra gli stick, e quella dove stai per lasciare e' accesa. Fuori dal trascinamento la bacheca resta pulita: una griglia disegnata sempre e' un quaderno a quadretti, non una bacheca.
- **Due stick non si sovrappongono mai**: se ne lasci uno dove c'e' gia' qualcosa, quello sotto scende. La posizione che si salva e' dove gli stick finiscono davvero, non dove li hai lasciati, cosi' l'ordine di lettura — dall'alto e da sinistra a destra, quello che usano le frecce della tastiera — dice la stessa cosa dello schermo.
- **Le frecce sullo stick spingono di una casella**: se nella direzione c'e' gia' qualcuno ci si scambia il posto, se no lo stick fa un passo e dietro lascia il buco.
- **Fissare uno stick adesso vuol dire "non ti sposti nemmeno se ti spingono"**: i fissati prendono il loro posto per primi e sono gli altri a scendere.
- **Buchi solo nel tuo ordine**: con A–Z, Z–A o per data decide l'ordine, quindi si impacchetta tutto. Tornando a «Il mio ordine» le caselle sono quelle di prima — e' anche il modo per rimettere a posto una bacheca diventata troppo sparsa.
- **Sul telefono le caselle non ci sono**: lo schermo e' troppo stretto, e la bacheca si impacchetta da sola. Le posizioni restano scritte e tornano quando riapri la bacheca su uno schermo largo.

## Barra in alto
- Cerca, "⋯", Crea una bacheca (una griglia con il "+"), Carica e riassumi (scintilla), Carica (freccia), Salva (floppy), tema.
- **Sul computer il menu "⋯" non c'è.** Ogni comando ha un pulsante suo nella barra, e un menu che si apre su una voce sola è un clic buttato. Annulla, Avanti e l'ordine stanno nella riga sotto, dove si vedono senza aprire niente. "Chiave tua" non c'è — nessuno incolla la propria chiave API per provare un'app di appunti — e torna solo con `?chiave` nell'indirizzo, che è anche l'unica cosa capace di far ricomparire i "⋯" su un computer.
- **Sul telefono il "⋯" resta**, perché sotto i 600 px la barra non ha spazio per i pulsanti: dentro ci va quello che da fuori sparisce — Crea una bacheca, Carica e riassumi, Carica, Salva.
- "Crea una bacheca" e la scintilla ci sono solo con un backend configurato (`data-api`) o con una chiave propria: senza, sarebbero pulsanti che non fanno niente. L'icona della bacheca è una griglia di riquadri con un "+" nell'angolo: dice "bacheca" e "crea" senza prendere in prestito le scintille, che vogliono dire "ci pensa il modello".
- Salva scarica `Stick Note AAAA-MM-GG HH-MM.json`. Carica chiede: Annulla / Aggiungi a quelli che ho / Sostituisci tutto. **A bacheca vuota c'è un pulsante solo, "Crea la bacheca"**: non c'è niente da sostituire né a cui aggiungere, e due pulsanti che fanno la stessa cosa sono una domanda finta.
- Dopo un import dall'anteprima, la vista appena creata diventa quella attiva: è quella che l'utente si aspetta di vedere.
- La finestra della chiave, che si raggiunge con `?chiave`, dice in una riga, a piena leggibilità e non in grigio, dove va a finire: è una cosa che chi incolla una chiave ha il diritto di sapere, quindi non è un testo d'aiuto di quelli che evitiamo.

## Il gruppo in basso a destra
- Tre pulsanti sovrapposti nell'angolo, dal basso: **"+"** (nuovo stick, il pulsante che stava in alto a destra), **microfono** (detti un appunto), **foglio** (scrivi un appunto). Il "+" è il più grande e sta dove arriva il pollice.
- Appunto e microfono **ci sono solo con un backend** (`data-api`), come la scintilla: senza, sarebbero pulsanti che non fanno niente. Il "+" c'è sempre.
- **L'appunto è un biglietto scritto di fretta**: scrivi (o detti) due righe, il server ci mette un titolo, e nasce uno stick con titolo e descrizione e nessuna sezione, nella vista "Bozze". Niente gruppo da scegliere, niente categoria: se serve di più c'è il "+". Dopo si finisce sulla vista "Bozze", con lo stick aperto: è lì che si corregge il titolo se non piace.
- **Il pannello di carica e riassumi dice cosa accetta con le icone**: documenti e PDF, immagini, registrazioni, testo — quattro icone sotto "Trascina i file qui", invece di una riga di spiegazioni. Il selettore di file ha lo stesso elenco nel suo `accept`: prima lasciava scegliere qualsiasi cosa, anche un .exe, e lo rifiutava il server.
- **I due limiti si dicono prima di premere**, non dopo: oltre dieci file un toast lo dice e tiene i primi dieci (prima gli altri sparivano in silenzio), e oltre 20 MB in tutto "Riassumi" si spegne con la riga che spiega perché. Sono gli stessi numeri del server (`MAX_FILE`, `MAX_BYTE`): se li cambi di là, cambia `MAXFILE` e `MAXBYTE` di qua.
- **"Scrivi pure qualcosa", non "Oppure incolla del testo"**: non è un'alternativa ai file. Quello che scrivi serve all'agente per capire cosa vuoi, anche quando i file ci sono.
- **La riga del consenso nomina i fornitori, non i prodotti**: "I dati forniti vengono letti da modelli di intelligenza artificiale di Anthropic e OpenAI". Chi la legge deve sapere a quali aziende arrivano i suoi file, e resta vera sia quando c'è audio sia quando non c'è.
- **A fine giro c'è un resoconto**, in cima all'anteprima: cosa ha letto, quanti stick ne sono usciti e in quanti gruppi, in che vista vanno a finire, e — se altri file hanno prodotto qualcosa — quali file non sono finiti in nessuno stick. Sono **conti fatti dall'app** sulla bozza (`fonti`), non parole del modello: non costano niente e non possono raccontare storie. L'elenco qui sotto mostra già gli stick; quello che non si vede guardandolo è cosa è entrato e cosa è rimasto fuori.
- **Mentre registra** il microfono diventa una pastiglia con il quadratino di stop e i secondi che salgono; si ferma da sé a due minuti ("oltre non è un appunto"), e Escape butta via la registrazione senza mandarla.
- **La dettatura è dal vivo**: il testo compare nella casella mentre parli, e il pannello si apre solo quando il ponte risponde. "Crea" chiude il microfono, aspetta l'ultima trascrizione e manda. Il microfono flottante resta il tasto per fermare solo nel ripiego, perché lì il pannello non è aperto: con il pannello aperto lo coprirebbe.
- **I tasti della dettatura stanno dentro la casella**, in basso a destra, come nel composer di Claude. A riposo c'è solo il **microfono**; mentre detti al suo posto compaiono il **quadrato** (pausa, che diventa ▶ per riprendere) e l'**invio** — pallino rosso e secondi accanto. L'invio fa la cosa principale del pannello e si chiama come il suo pulsante: "Crea" nell'appunto, "Crea la mia bacheca" nell'onboarding, "Riassumi" in carica e riassumi; è spento quando è spento quello.
- **Il microfono è in tre caselle**: l'appunto, "Raccontami in due righe" dell'onboarding, "Scrivi pure qualcosa" di carica e riassumi. Serve solo a scrivere più in fretta. Una **traccia audio caricata** non passa di qui: va a Whisper tutta insieme, che per un file è più efficace e costa un terzo.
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

## Cercare
- La barra di ricerca filtra per lettere, come ha sempre fatto. **Dove c'è un server che sa cercare per significato** (`data-cerca` sull'`<html>`) gli stick che trova lui **si aggiungono** a quelli che il filtro mostra già, invece di sostituirli: cercando "ricetta" chi ha quella parola si vede comunque, e non dipende da una chiamata di rete riuscita.
- **Non si aspetta la risposta per disegnare.** La bacheca filtra subito, gli altri stick arrivano dopo: una ricerca che si blocca per mezzo secondo a ogni lettera è peggio di una ricerca che trova meno. Se il server non risponde non si dice niente e non si mostra nessun errore — la ricerca per lettere ha già dato un risultato, e un avviso rosso su una cosa che ha funzionato confonde e basta.
- Si chiede al server **da tre lettere in su** e 350 ms dopo l'ultimo tasto: sotto quella soglia la domanda non vuol dire ancora niente, e scrivendo in fretta partirebbe una chiamata a carattere.
- **Gli stick trovati per senso non sono segnati in nessun modo.** Ci abbiamo pensato (un bordo, un'etichetta "per senso") e l'abbiamo lasciato perdere: chi cerca vuole trovare, non sapere con che tecnica. L'unico segno utile sarebbe stato il punteggio, che però è un numero che non vuol dire niente a chi legge.
- **Chi non c'entra resta fuori.** Sotto una certa somiglianza non si risponde: cercando "ricetta della carbonara" in una bacheca di lavoro non esce niente, e va bene così. Tre stick a caso in fondo ai risultati fanno sembrare la ricerca rotta.

## Le lingue
- **L'inglese è la lingua di partenza, l'italiano si sceglie.** Chi apre la bacheca per la prima volta non è detto che sia italiano, e la bacheca sta su un indirizzo pubblico. La scelta resta in `localStorage` (`postit-lingua`) accanto al tema, quindi si fa una volta sola.
- **Due bandierine nel menu "⋯", in fondo, sotto il tema.** Con due sole lingue si vedono tutte e due e si clicca quella che si vuole: una voce che cicla come il tema — "English" → clic → "Italiano" — fa scegliere al buio. Quella attiva è piena, l'altra è smorzata.
- **Le bandiere sono disegnate, non emoji.** Su Windows 🇬🇧 non è una bandiera: è un riquadro con dentro "GB". Sono due SVG di poche righe, e il tricolore italiano sono tre rettangoli.
- **Cambiare lingua ricarica la pagina.** Le scritte stanno anche dentro stick aperti, menu chiusi e finestre a metà: inseguirle una per una è più codice e più modi di sbagliare, e la bacheca è già salvata, quindi non si perde niente.
- **I due dizionari hanno per forza le stesse voci**: c'è un test che lo controlla. Una voce tradotta a metà non darebbe errore, darebbe una scritta vuota sullo schermo — il tipo di difetto che si vede solo in produzione.
- **I dati restano come sono.** Si traduce l'interfaccia, non quello che hai scritto tu: i nomi dei gruppi, delle categorie e degli stick non si toccano.
- **I test dicono a voce alta in che lingua leggono** (`?lingua=it` nell'indirizzo). Se leggessero la lingua di partenza e questa cambiasse, i test proverebbero una pagina diversa da quella pubblicata — lo stesso difetto per cui la bacheca online era rimasta senza i suoi pulsanti.

## Le scadenze si vedono anche senza email
- **All'apertura la bacheca dice quante ne sono scadute.** I promemoria vanno per email, ma l'email arriva solo dove il servizio può consegnare: chi si iscrive senza che ci sia un dominio verificato non riceve niente e non lo sa. La scadenza però è già scritta negli stick, e per contarla non serve nessun servizio esterno.
- **Conta e lo dice, non apre niente.** Quali siano si vede dalla bacheca: gli stick con una data si riconoscono. Aprire una schermata per dire una cosa che è già sullo schermo sarebbe un passaggio in più per niente.
- **L'email resta, come di più.** Chi può riceverla la riceve; gli altri hanno comunque l'avviso quando aprono.

## Uscire vuol dire uscire
- **«Esci» porta via la sessione e anche il token.** Prima andava via solo la sessione: il token restava, riprendeva il sopravvento, e si atterrava dentro la bacheca condivisa piena di roba. Corretto a rigore — sei uscito dal profilo, resta l'accesso che avevi prima — ma «esci» che ti deposita in un'altra stanza non è quello che uno si aspetta. Si aspetta una porta chiusa.
- **Alla bacheca condivisa si torna col link.** È il modo in cui ci si entra la prima volta: non serve che ci sia anche una scorciatoia nascosta dentro l'uscita.

## Ogni bacheca ha il suo posto nel browser
- **Le chiavi in `localStorage` portano il nome di chi le ha scritte.** Senza, due persone sullo stesso computer si passavano la bacheca: la pagina riempie il browser solo quando il server ha qualcosa da dare, quindi chi entrava con un account nuovo trovava quella di prima e al primo salvataggio gliela spediva su come propria.
- **Il nome è un'impronta corta, non l'identificativo.** Finisce nell'HTML, e nell'HTML non deve esserci scritto chi sei.
- **La bacheca di casa resta senza prefisso.** Chi ce l'ha nel browser da prima di tutto questo non deve vedersela sparire per una riga di codice.

## Il Box di chi entra, non quello di chi ospita
- **«Collega il tuo Box» nel menu.** Un connettore Sprites è dell'organizzazione Fly, non di chi si iscrive: con quello solo, tutti leggerebbero la cartella del padrone di casa. Chi vuole la sua la collega con un OAuth normale, e da quel momento «Da Box» mostra la sua.
- **Chi non collega niente vede la cartella della demo.** Non è un ripiego: è come un giudice, o chiunque passi, può provare «Da Box» senza avere un account Box. Ed è il connettore Sprites su cui l'entry è costruita. Le due strade convivono.
- **La voce dice lo stato, non l'azione, quando è fatta.** «Collega il tuo Box» diventa «Box collegato» con la spunta: il menu è anche il posto dove vedi come sei messo.
- **I token stanno cifrati accanto alla bacheca.** Non è una cassaforte - chi entra nello Sprite trova anche il segreto - ma non si leggono in chiaro in un backup. E stando accanto alla bacheca, chiudere il profilo se li porta via senza doversene ricordare.

## I promemoria vanno a chi li ha scritti
- **L'email arriva da WorkOS a ogni accesso**, e si riscrive ogni volta: chi la cambia là la cambia qui senza passare da noi.
- **Chi non ha un'email viene saltato.** Meglio nessun avviso che l'avviso di uno mandato a un altro.
- **Un indirizzo rifiutato non ferma gli altri**, ma se non parte proprio niente la chiamata fallisce: un servizio email rotto non deve sembrare una giornata senza scadenze.

## I file che arrivano da un deposito
- **"Da Box" sta dentro "Carica e riassumi", accanto a "Scegli".** Sono la stessa cosa — dammi dei file — e chi ne ha quattro sul disco e due in cartella li mescola in una lista sola. Un pulsante a parte in cima alla bacheca avrebbe suggerito un'altra funzione, che non è.
- **Si spunta quello che si vuole, e basta.** Un agente che prende tutto quello che trova in una cartella decide al posto tuo: in una cartella di lavoro ci sono file che in bacheca non ci vuoi, e una volta che sono dentro toglierli è lavoro tuo. Niente "prendi tutto", neanche come scorciatoia: se te ne servono dieci, dieci clic sono il prezzo giusto per non doverne disfare dieci.
- **Quelli già letti restano in elenco, segnati e non spuntati.** Nasconderli sembrerebbe che la cartella si sia svuotata; spuntarli li rifarebbe a ogni giro. Si vedono, si capisce perché sono lì, e se uno lo vuoi rifare apposta lo spunti tu.
- **Al server vanno gli identificativi, non i byte.** Un PDF da venti mega non deve fare il giro dal computer di chi sceglie solo per tornare al server che ce l'ha già a portata di mano.
- **Il chip compare solo se il server ha una cartella.** Senza, il pannello è quello di sempre: un pulsante che non può funzionare è peggio di nessun pulsante.

## Quanto costa, invece di quante prove restano
- **Le prove per persona sono spente.** «Ti restano tre letture» era il freno di quando il backend era una demo aperta: senza accesso, chiunque avesse l'indirizzo poteva bruciare la giornata di chi paga. Con l'accesso il freno è il tetto di spesa, che è uno solo. Il meccanismo resta nel codice, spento (`QUOTA_LIBERA`), perché chi monta questo backend da solo lo vuole.
- **Quando non c'è limite, non si scrive niente.** La riga «prove rimaste» tace invece di dire «-1»: il server risponde -1 per dire «nessun limite», e quel numero non è fatto per essere letto da qualcuno.
- **«Consumi» nel menu, non una scritta fissa in bacheca.** Quanto si è speso oggi dentro il tetto, quanto ci hai messo tu, e le ultime due settimane a barre. Un tetto che non vedi arrivare un giorno smette di funzionare e non capisci perché; una scritta sempre accesa in bacheca sarebbe rumore. Nel menu c'è quando la cerchi.
- **Si vede la propria parte dentro il totale.** Senza il totale non si capisce perché il tetto si avvicina; senza la propria non si capisce di chi è la colpa. Nessun dettaglio per richiesta: serve sapere se sta per finire la benzina, non cosa hai chiesto il mese scorso.

## L'agente non guarda la cartella per conto suo
- **Nessuna sincronizzazione automatica.** Ci sono state due versioni: prima l'agente leggeva la cartella ogni quarto d'ora e scriveva gli stick da solo, poi una spunta accendeva un giro giornaliero che si limitava ad avvisare per email che c'era roba nuova. Tutte e due funzionavano e tutte e due sono state tolte. **Un agente che guarda da solo serviva a riempire la bacheca; se non la riempie più, non serve che guardi** — la cartella la apri tu da "Da Box" quando ti serve, e un'email che dice "ci sono quattro file" quando basta aprire l'elenco è una notifica in più e un'informazione in meno.
- Quello che resta automatico sono **i promemoria**: uno stick con una data manda un'email quando arriva il momento. Quella è una cosa che non puoi fare tu, perché richiede di essere svegli all'ora giusta.

## Più bacheche, uscire, cancellarsi
- **Entrare, uscire, sincronizzare, le proprie bacheche e chiudere il profilo stanno nel menu "⋯"**, non in pulsanti sparsi: riguardano tutte il server, che l'app da sola non ha. Chi serve la pagina le passa all'app (`window.snVoci`), che le disegna dove stanno le altre voci. L'ordine è fisso anche se le risposte arrivano in ordine sparso, se no il menu cambierebbe da una ricarica all'altra.
- **Un account può avere più bacheche**, separate per davvero. Si cambia ricaricando: l'app legge tutto all'avvio, e fingere di cambiarle sotto vorrebbe dire lasciarle mescolate. Quale si guarda sta nell'indirizzo, così due finestre possono stare aperte su due bacheche diverse.
- **La prima bacheca non si butta: si chiude il profilo.** Sono due cose diverse e devono costare due gesti diversi. Chiudere il profilo porta via tutto — bacheche, immagini, sessione — e lo dice prima, perché non si torna indietro.
- **La porta dice chi tiene la password.** Una riga sotto al pulsante: non spiega la schermata, dice a chi stai per dare la password, che è l'unica cosa che uno vuole sapere prima di premere.

## Il menu a mucchietti, e due temi invece di tre
- **Le voci del menu stanno in gruppi separati da una riga**: le bacheche (le tue, e farne una), il Box, poi i conti e le due uscite, infine lingua e tema. Otto voci in fila sono un elenco in cui si cerca; peggio, «esci» e «elimina l'account» appiccicate vogliono dire che ogni tanto si preme la seconda al posto della prima. Un mucchietto che resta vuoto — l'app da sola, senza server, ne ha quasi tutti vuoti — non lascia la sua riga, se no il menu sembra pieno di buchi.
- **Chi serve la pagina dice in quale mucchietto va ogni sua voce** (`chiave` dentro `snVoci`). L'app non può indovinare di che faccenda parla una voce che arriva da fuori, e senza quel nome può solo appenderla in fondo. Una voce che arriva senza chiave finisce in fondo alle uscite invece di sparire, così le due parti possono aggiornarsi in momenti diversi.
- **I temi sono due, chiaro e scuro.** Il terzo, «come il sistema», non è una scelta: è il punto di partenza di chi non ha ancora scelto. Prima il giro era automatico → chiaro → scuro, tre passi per due risultati, e il primo non si capiva — sembrava un tema a sé, mentre dice solo «come ce l'hai sul telefono».
- **Il pulsante del tema mostra dove vai, non dove sei**: il sole quando il buio ce l'hai già. Un segno che mostra lo stato lascia il dubbio se dica com'è adesso o cosa succede premendolo.
- **Il nome di un servizio che non è nostro si porta dietro una «i»** che apre casa loro in un'altra scheda. «Connect your Box» su un menu che non lo spiega è una parola in più da indovinare, e una riga di spiegazione lì sotto sarebbe la didascalia che non vogliamo da nessuna parte.

## Le viste: i comandi sulla riga, il «+» sotto la linea
- **Copia e cestino stanno sulla riga della vista**, a destra del nome, come per i gruppi. Prima erano due voci in fondo al pannello che dicevano «questa vista»: per sapere quale fosse «questa» dovevi ricordarti su quale riga eri, e per eliminarne un'altra dovevi prima andarci sopra. Compaiono quando passi sopra la riga e il posto se lo tengono sempre, se no i nomi ballano da una riga all'altra.
- **Con la vista bloccata restano, spenti.** Toglierli faceva saltare il contenuto fra un lucchetto e l'altro, e un comando che sparisce si cerca, invece di far capire che adesso non si può.
- **Duplicare una vista che non stai guardando prende i suoi dati salvati**, non quelli sullo schermo: dello schermo sappiamo solo la vista aperta. Per quella aperta, invece, contano i gruppi e i filtri come li vedi, perché lì c'è anche quello che hai appena cambiato e non è ancora finito nella vista.
- **Il «+» non è una vista e non sta nella pila**: va sotto la linea, da solo. In mezzo alle altre righe sembrava una vista che si chiama «Nuova vista».

## I consumi in percentuale
- **«4% del limite di oggi», non «0,42 € su 10,00 €».** Quello che serve sapere è quanto manca alla fine della giornata, e la percentuale lo dice in un colpo; due cifre in euro sono una divisione da fare a mente, e per giunta mettono il prezzo in faccia a chi sta solo lavorando.
- **Sotto l'1% si scrive «<1%», non «0%».** Dopo aver caricato un PDF, «0%» sembra che non abbia contato niente.
- **Senza tetto le due righe dei numeri tacciono**, invece di scrivere «0%»: è la stessa regola di «prove rimaste», che sta zitta quando il limite non c'è.

## Gli stick: niente attese, niente asticella
- **Le icone compaiono e spariscono con il mouse, senza dissolvenza.** C'erano 0,12 s per comparire e 0,25 s dopo averne aspettati 0,7 per sparire. Il ritardo doveva evitare lo sfarfallio passando da un'icona all'altra; il prezzo era che muovendo il mouse sulla bacheca restavano accese per quasi un secondo dove non eri più — su una griglia, cinque o sei file di bottoni accesi alle spalle.
- **Lo stick alto scorre senza l'asticella grigia.** Su un foglietto giallo quella barra è un pezzo di finestra di sistema finito lì dentro. Al suo posto un'ombra sul bordo, presente solo dal lato dove il testo continua: sotto se c'è altro sotto, sopra se sei già sceso, niente quando ci sta tutto. È il trucco dei due fondi sovrapposti, senza una riga di JavaScript, e prende il colore dallo stick, quindi segue anche i due temi.

## Un mucchietto del menu può avere più voci

Le voci che arrivano da chi serve la pagina dicono in quale mucchietto
vogliono stare. Finché ce n'era una per mucchietto nessuno se n'era
accorto, ma la seconda cancellava la prima: l'ultima arrivata vinceva, in
silenzio. Adesso stanno in fila, nell'ordine in cui arrivano.

Serve a due cose vere: le bacheche d'esempio, che sono tre e vogliono
stare insieme sotto le bacheche, e il giorno in cui «Le mie bacheche»
smetterà di essere un pannello e diventerà l'elenco vero dentro al menu.

## L'onboarding non è un comando

Stava nel menu come «Fai una bacheca», poi come «Riempi questa bacheca»,
e in tutti e due i modi diceva una bugia. Accanto a «Le mie bacheche»
sembrava che ne facesse un'altra; come «riempi» sembrava il modo di
aggiungere roba, che invece sono la scintilla, l'appunto, la voce e la
cartella di Box.

Serve a far partire una bacheca vuota, e quello lo fa da sé: a bacheca
vuota l'agente si presenta. Quindi via la voce, via il pulsante gemello
nella barra, e via la riga che diceva dove ritrovare il comando — con il
comando non c'è più niente da ritrovare, e indicare un pulsante che non
esiste è peggio che tacere.

Con la chiave tua restava un buco: all'avvio la chiave non c'è, quindi la
bacheca parte come se di agente non ce ne fosse. Adesso l'agente si
presenta quando salvi una chiave che prima non c'era. Una volta.

## La vista la può apparecchiare l'agente

Nel pannello delle viste, sotto la linea, accanto a «+ Nuova vista» c'è
una scintilla: «Chiedila all'agente». Scrivi che vista ti serve — «la
roba per l'esame di giovedì» — e lui sceglie fra gli stick che hai già.

È l'unico agente che non scrive niente. Gli altri fanno stick: un file,
una voce, un appunto, e la bacheca cresce. Questo guarda quello che c'è
e decide cosa metterti davanti. Per questo sta nel pannello delle viste e
non accanto alla scintilla della barra: la roba che fa non è un post-it,
è una vista.

Perché si può lasciar fare a un modello: non può inventare. Risponde con
gli id degli stick che esistono e con tre parole — grande, medio,
piccolo — e il resto lo calcola il server. Le misure e le posizioni non
gliele chiediamo: tornerebbero numeri plausibili e sbagliati, e due
stick uno sopra l'altro sembrano un difetto dell'app, non una scelta
dell'agente. Così la stessa scelta dà sempre la stessa disposizione: la
rifai e non ti si sposta tutto.

Una vista sceglie gruppi, non stick, quindi senza altro mostrerebbe tutti
gli stick dei gruppi toccati — chiedine otto su novanta e te ne
ritroveresti sessanta. Gli altri finiscono fra quelli nascosti nella
vista (`flt.s`), che esisteva già per le spunte. Uno stick scritto dopo
non è in quella lista e quindi comparirà: una vista non è una fotografia.

Il peggio che può fare è una vista brutta. Nasce come tutte le altre, si
rinomina, si cambia e si butta con un clic sul cestino.

Senza backend il pulsante non c'è: niente agente, niente comando. Nelle
bacheche d'esempio compare e dà il muro, come tutti gli altri.
