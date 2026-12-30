# GOEF-INIT-001 · Rapporto tecnico per Roberto De Biase

30 dicembre 2026 · v0.1.0 · In attesa di approvazione

## Decisione proposta

Autorizzare una seconda prova offline su dati separati, con una regola esplicita per le rettifiche. La prima candidata perde due decisioni prima corrette. Tenerla disabilitata. Rimandare integrazioni, pubblicazioni automatiche e pianificazioni a decisioni specifiche.

## Perimetro e architettura

GOEF generalizza il ruolo di GPTdot separando l'identità dell'agente dal protocollo del provider. In SPEACE macro un nodo potrebbe scambiare proposte tramite SIK. A livello q_speace il laboratorio valuta strategie contestuali e controesempi. DCEK-GES ispira la separazione fra genoma stabile ed epigenoma reversibile. SIK-EVO motiva confronto e revisione umana. Lo swarm cerebrale suggerisce la divisione dei ruoli. Questi sono riferimenti progettuali. Il prototipo non è collegato ai nodi e non certifica conformità SIK.

Flusso locale a singolo processo

1. Il coordinatore verifica l'integrità della configurazione e le dipendenze degli obiettivi e dei compiti.
2. Osserva il lotto, recupera il concetto pertinente per tag e segnala la competenza mancante.
3. Due prospettive predefinite suggeriscono alternative. Ipotesi, confronto e soglie precedono il calcolo.
4. Il valutatore deterministico confronta le decisioni con un riferimento esplicito, registra errori e regressioni e produce una proposta inattiva.
5. Il controllo impedisce la promozione. Il consolidamento crea una copia con risultati e controesempi. Le dodici fasi sono ispezionabili nel registro. L'approvazione è un punto di arresto.

## Fattibilità e inventario

Lo stato riguarda la funzione delimitata nella seconda colonna. Il registro delle capacità descrive il processo Python distribuito, indipendentemente dagli strumenti disponibili all'autore.

| Modulo | Funzione valutata | Stato | Limite e sviluppo |
|---|---|---|---|
| M01 | Separazione, confronto configurazioni protette e ritorno al seed | IMPLEMENTED | Versioni successive da revisionare in Git. Mancano firme indipendenti |
| M02 | Nove obiettivi in tre gruppi e ordinamento delle dipendenze | IMPLEMENTED | Baseline generali ignote. Misurarle su campioni riservati |
| M03 | Dieci aree funzionali | SIMULATED | Ruoli e algoritmi nello stesso processo. Mancano agenti indipendenti e percezione multimediale |
| M04 | Proposta versionata e disabilitata, confronto con skill esistente | IMPLEMENTED | Una regola ammessa. Composizione e trasferimento generici da sviluppare |
| M05 | Catalogo statico e collegamento simulato con API key | SIMULATED | Inferenza live BLOCKED. MCP NOT_AVAILABLE. Verificare permessi per ogni futura composizione |
| M06 | Cicli periodici e su evento | PROPOSED | Nessun esecutore. Ogni attivazione richiede Roberto De Biase |
| M07 | Validazione, conteggi, grafi, integrità e regressione | IMPLEMENTED | Compito sintetico limitato |
| M08 | Persistenza, recupero per tag e archi di controesempio | IMPLEMENTED | Nessun apprendimento tra prove. Consolidamento trasversale PROPOSED |
| M09 | STOP cooperativo, quarantena, controlli di integrità e ambiguità | IMPLEMENTED | Nessuna difesa generale contro manipolazione o codice ostile |

I file in seed definiscono il contratto iniziale. BRAIN_ARCHITECTURE indica i meccanismi effettivi per area. PLUGIN_GRAPH esplicita permessi, costi e condizioni. TASK_GRAPH separa dipendenze logiche e trigger. Le metriche E001 valgono solo per il compito sintetico. La versione dello schema è distinta dalla release software. Per ogni nuova strategia conservare versione precedente, motivazione, identificativo dell'esperimento ed esito della revisione.

Il manifest SHA-256 copre i quattordici artefatti. La catena del registro termina nello stato della prova. Una modifica coordinata dei file e dei digest resta possibile. Confrontare con una revisione Git fidata. La sandbox è logica e usa dati interni, senza isolamento del sistema operativo. Vietare input eseguibili e accesso diretto del modello alle credenziali. Il rollback seleziona la copia verificata precedente, senza cancellare risultati negativi.

## E001 · Confronto appaiato eseguito

Ogni sequenza contiene etichette A o B, rumore o una rettifica FINAL. In assenza di rettifica, etichette discordanti richiedono astensione. Dopo FINAL vale l'etichetta indicata. Il controllo sceglie la prima etichetta. La candidata si astiene quando trova due valori distinti. Entrambi ignorano la semantica di FINAL. Stessi 18 casi, stesso ordine, una sola variabile. Soglia esplorativa di almeno 10 punti percentuali di guadagno e zero regressioni.

| Indicatore | Controllo | Candidata |
|---|---:|---:|
| Decisioni corrette, astensioni dovute incluse | 12/18 | 14/18 |
| Accuratezza | 66,67% | 77,78% |
| Risposte errate diverse dall'astensione | 6 | 0 |
| Astensioni errate | 0 | 4 |
| Simboli in ingresso | 41 | 41 |
| Chiamate API | 0 | 0 |

**Esito negativo**. Quattro errori recuperati, due regressioni. Su A B FINAL A il controllo restituisce A per coincidenza e la candidata si astiene. Il caso speculare produce la seconda regressione. Il numero di simboli è una misura del volume in ingresso. Tempo CPU, memoria e token di modelli non sono stati misurati. Il campione costruito a mano e simmetrico non giustifica inferenze statistiche né dimostra miglioramenti di GPTdot, AGI, coscienza o cambiamenti dei pesi.

## Laboratorio multidisciplinare proposto

| Prospettive | Processo | Prova falsificabile |
|---|---|---|
| Biologia evolutiva e vita artificiale | Morfogenesi e neurogenesi | Aggiungere un nodo solo dopo tre errori simili. Confrontare con grafo fisso a parità di budget |
| Neuroscienze e teoria delle reti | Potatura e consolidamento | Rimuovere in copia archi inutilizzati. Rifiutare se il recupero dei controesempi cala |
| Cibernetica e teoria dei sistemi | Omeostasi | Regolare la soglia di astensione sul set di sviluppo. Verificare su dati separati se diminuiscono gli errori a copertura costante |
| Informatica e matematica | Controllo deterministico | Confrontare un parser di rettifiche con E001. Richiedere zero regressioni |
| Robotica ed economia computazionale | Metabolismo | Simulare budget per azione. Misurare costo per decisione corretta e arresti oltre soglia |
| Sistemi complessi e intelligenza collettiva | Simbiosi | Confrontare due revisori con uno a costo costante. Misurare errori correlati e disaccordi risolti |

## Roadmap e manutenzione

1. **E002 offline**. Congelare prima della prova 100 casi inediti con rettifiche valide, incomplete e conflitti. Separare sviluppo e valutazione. Confrontare prima etichetta, regola E001 e parser FINAL. Richiedere almeno 95% corretto e nessuna regressione rispetto al controllo. Pubblicare anche i fallimenti.
2. **E003 con provider autorizzato**. Usare lo stesso agente con e senza contesto GOEF, stessa versione modello, temperatura, limiti, strumenti e dati. Randomizzare l'ordine per coppia, azzerare la sessione, ripetere tre volte, valutare alla cieca per caso. Registrare accuratezza, regressioni, intervalli appaiati per caso, latenza, token, errori e costo. Arrestare al tetto autorizzato. Se GPTdot non è accessibile nelle due condizioni, limitare le conclusioni al modello disponibile.
3. **Memoria e skill**. Introdurre recupero da copie precedenti con filtro di provenienza, scadenza, conflitti, revisione e prove di rollback. Disattivare in copia le skill con regressioni e sottoporre la differenza al responsabile.
4. **Integrazione eventuale**. Isolare i processi, verificare gli strumenti in sola lettura, limitare i permessi all'intersezione di quelli concessi e richiedere veto umano prima di ogni nuova connessione SIK.

Proposte inattive in TASK_GRAPH. Ricerca e brainstorming settimanali, valutazione su proposta, consolidamento mensile e controllo a ogni snapshot. Nessun servizio in background. Per la fase successiva si richiede esclusivamente l'approvazione di E002.
