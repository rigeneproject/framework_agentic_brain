# GOEF Studio · Interfaccia web

Su Windows apri Ollama e fai doppio clic su **Avvia_GOEF.cmd**. Su altri sistemi esegui `python studio.py`. Il browser apre http://127.0.0.1:8787/ sul PC. Richiede Python 3.10+ e la libreria standard. Chiudi il server con Ctrl+C nella console.

- **Ollama locale** interroga 127.0.0.1:11434 e propone i modelli installati. Se necessario avvia Ollama e premi Aggiorna. Seleziona un modello di chat con supporto JSON strutturato, quindi Applica configurazione. Il primo caricamento può richiedere alcuni minuti. Il filtro dei modelli esclude nomi cloud, embedding e reranker noti. Non tutti i modelli sono compatibili.
- **OpenAI, Ollama Cloud, Gemini e Groq** usano endpoint predefiniti compatibili con Chat Completions. Verifica l'ID del modello sul tuo account, inserisci la chiave e premi Applica. La verifica avviene al primo messaggio. Chiavi e profili restano in memoria nella scheda e vengono trasmessi al server locale per ogni turno. Il server inoltra la chiave solo al provider selezionato. Le chiamate cloud possono avere un costo.
- **Chat** distinta per coppia provider e modello. Ogni turno completato in Studio viene associato alla conversazione corrente. Il menu Conversazioni sul PC permette di riaprire le chat, con pagine di 30 turni e senza un tetto complessivo. Il pannello **Contesto e autocompattazione** salva la finestra scelta per quella conversazione. Nel runtime rimangono i limiti separati per singolo messaggio, risposta e numero di azioni. Il modello riceve anche profilo GOEF e ricevute. Una azione per turno locale normale, fino a quattro in modalità agentica e nel cloud. Espandi ogni risposta per verificare piano, limiti e ricevute.
- **Privacy** Usa il servizio su un computer fidato. Non esporlo in rete. Non incollare segreti nella chat. Nuova chat azzera il contesto attivo. Ricaricando la pagina si perdono chiavi e autorizzazioni attive nella scheda. Nuova chat conserva le conversazioni precedenti. Le registrazioni del runtime in runs/brain.sqlite3 rimangono in chiaro sul PC. Nei profili cloud la chiave dimenticata va reinserita. I messaggi con formato non valido vengono bloccati.

## Contesto e autocompattazione

- Ollama locale richiede 8192 token per impostazione iniziale. Il menu consente da 4096 a 32768 token tramite num_ctx. Una finestra più ampia richiede più memoria e può rallentare il modello. Se il caricamento fallisce, riduci la finestra.
- Per i provider cloud il budget iniziale è 32768 token, configurabile fino a 131072. È un limite di composizione del messaggio in Studio. Il modello e il contratto del provider determinano la capacità effettiva e il costo.
- Ogni messaggio utente può contenere fino a 12000 caratteri. GOEF riserva spazio per istruzioni, richiesta, ricevute e risposta. La stima usa 2,5 byte UTF-8 per token e un margine di 1900 token. La barra mostra la quota stimata dello spazio per la cronologia, non la fatturazione reale. Se la richiesta corrente è troppo grande, occorre ridurla o aumentare la finestra.
- Oltre l’85% del budget storico, Studio conserva i turni recenti integrali entro il 64% del budget e seleziona estratti più vecchi per il resto. Privilegia corrispondenze con la domanda, vincoli e decisioni. Gli estratti sono prodotti localmente e memorizzati in SQLite. Nessuna chiamata generativa supplementare. Il metodo può omettere dettagli. I turni originali rimangono consultabili anche quando nessun estratto entra nel prompt.
- L’anteprima iniziale usa un budget indicativo. Dopo l’invio si vedono gli estratti selezionati per l’ultima richiesta al modello. Cambiare finestra ricalcola il contesto senza alterare la cronologia. In modalità cloud anche gli estratti selezionati vengono inviati al provider scelto.

## Laboratorio GOEF · otto moduli

Apri **Moduli** nella barra superiore. Con un profilo attivo le configurazioni e gli esiti sono separati per provider, modello e conversazione. Senza profilo il laboratorio usa uno spazio offline separato. Completa almeno un turno per conservare la conversazione nell’elenco. Le impostazioni del laboratorio si applicano a Studio. Il client CLI continua a usare il profilo base.

| Modulo | Funzione verificabile |
|---|---|
| Genoma ed epigenoma | Verifica del manifest e dell’impronta del GENOME.json. Chat, operazioni sui file e feedback generano proposte da un catalogo chiuso di strategie. Approva, scarta o annulla. Le revisioni restano in SQLite e modificano le istruzioni dei turni successivi |
| Obiettivi | Nove obiettivi collegati. La priorità scelta vincola il piano e suggerisce l’esperimento. La valutazione umana di utilità non dimostra il raggiungimento del target |
| Aree cerebrali | Dieci aree descritte dal grafo di progetto. Quattro ruoli orientano il singolo modello. Gli altri nodi mostrano operazioni e responsabilità di base. Il riepilogo indica azioni e impostazioni realmente usate, senza inferire stati mentali |
| Skill | Quattro trasformazioni testuali, concatenazione fino a sei passaggi, massimo 32 fusioni per conversazione. Quattro test di equivalenza per candidata. L’abilitazione richiede una decisione umana. Disabilitare una fusione non rimuove le sequenze di primitive già copiate in altre fusioni |
| Plugin | Catalogo dei nove strumenti interni con blocco applicato anche alla chat. Prova la composizione skill → count. Il permesso sulla cartella resta necessario. Nessuna installazione di codice o integrazione MCP automatica |
| Attività | Sei operazioni dipendenti, eseguite in ordine topologico. Un ciclo verifica integrità, osserva episodi, calcola associazioni e copertura degli obiettivi, propone una fusione e consolida ipotesi. Conserva gli ultimi 20 rapporti |
| Algoritmi | Somma, conteggio, metriche E001 e consultazione degli obiettivi senza chiamate al modello |
| Memoria | Grafo lessicale ricostruito dagli ultimi 100 episodi della chat con fino a 150 relazioni. Il ruolo associativo può richiamare tag da tre episodi pertinenti. Le ipotesi rimangono in revisione e non diventano istruzioni |

### Prova pratica

1. Scrivi due richieste con un tema comune, per esempio “memoria delle città” e “memoria collettiva delle reti”. In **Memoria associativa** verifica i tag e valuta un episodio.
2. In **Genoma ed epigenoma** approva una proposta. Dopo un nuovo turno apri **Aree cerebrali** per verificarne l’applicazione. Annullala per tornare alla strategia precedente.
3. In **Grafo delle skill** fondi minuscole e unici. Prova “A a B”, verifica “a b” e abilita la candidata. In **Rete dei plugin** controlla che il conteggio restituisca due parole.
4. In **Attività pianificate** scegli una singola esecuzione oppure attiva esplicitamente la frequenza desiderata. Nessun ciclo è attivo all’avvio. Il timer opera solo con la scheda aperta e può subire ritardi. Cambiare profilo o chat, ricaricare o chiudere la scheda lo termina. STOP impedisce nuovi cicli e turni. Una chiamata già trasmessa può concludersi.
5. Con Ollama locale e almeno due episodi, la rielaborazione creativa opzionale invia al modello solo i tag e gli obiettivi della coppia selezionata. Una chiamata per ciclo, senza strumenti, rete esterna o accesso ai file. Il controllo verifica la presenza di ipotesi e prova, non la loro validità scientifica.

### Revisione del genoma

Il runtime non offre una funzione per modificare il genoma. Per una revisione umana lavorare su un ramo di prova, rivedere le differenze, aggiornare i manifest, la prova riproducibile e il valore PIN in cortex.py. Eseguire `python -m unittest`, `python goef.py verify seed` e `python goef.py verify evidence` prima dell’integrazione. Questi controlli rilevano variazioni dei dati rispetto alla versione distribuita, senza proteggere da un amministratore che riscriva il codice stesso.


## Modalità agentica su PC

Con il modello attivo seleziona **Sola lettura** o **Lettura e scrittura con conferma**, poi **Scegli cartella**. Il selettore nativo richiede Python con Tk. Usa una cartella locale dedicata, fuori dal progetto GOEF, senza segreti né altri programmi che ne cambiano i percorsi. La radice del disco, la home e il progetto GOEF non sono selezionabili. Il modello non sceglie la radice. Il permesso dura un’ora e si può revocare subito. Passare ad altra chat o configurazione disattiva la concessione. La scadenza riguarda i nuovi accessi e non ritira dati già letti.

- Prova “Elenca i file nella cartella corrente con list_files” oppure “Leggi note.txt e riassumilo”. Sono ammessi percorsi relativi con /, sottocartelle esistenti e file testuali UTF-8. Il listato mostra al massimo 80 voci tra le prime 500. Il limite di lettura è 64 KiB, con anteprima dei primi 8000 caratteri.
- Prova “Proponi di creare sintesi.md usando write_file”. Controlla percorso e testo completo, poi conferma. La scrittura sostituisce tutto il contenuto o crea un nuovo file. Nessuna cancellazione, esecuzione o creazione di directory. Le modifiche concorrenti rilevate interrompono il salvataggio. Una proposta rimasta PENDING dopo la revoca richiede un nuovo turno.
- Le ricevute possono contenere dati dei file e restano nel database. Per provider remoti autorizza esplicitamente la trasmissione al servizio. Le risposte passate possono contenere estratti anche dopo la revoca. Inizia una nuova chat quando cambi progetto.
- Controlli applicativi su percorsi, collegamenti e file nascosti. Non equivalgono a isolamento del sistema operativo contro un altro processo che altera contemporaneamente le directory. Non eseguire codice generato senza revisione. Le sessioni della versione precedente restano nel database senza associazione retroattiva a una chat.

Per ottenere anche Studio usa il ramo main. Il tag v0.2.0 contiene solo la versione a riga di comando descritta di seguito.


# Framework Agentic Brain · GOEF v0.2.0

Un runtime per agenti che condividono la stessa procedura di lavoro. Il modello propone un piano, richiede azioni e formula una risposta. Python verifica ogni passaggio e produce le ricevute. Il laboratorio GOEF v0.1 resta riproducibile separatamente.

## Avvio rapido

Python 3.10+ con SQLite e libreria standard. Nessuna installazione di pacchetti.

```sh
git clone --branch v0.2.0 --depth 1 https://github.com/rigeneproject/framework_agentic_brain.git
cd framework_agentic_brain
python -m unittest
python brain.py demo
```

La demo usa tre messaggi predefiniti e calcola davvero 17 + 25. Il risultato contiene phase done e la ricevuta 1 con valore 42.

## A · Agente via API key

Usare un terminale interattivo. Sostituire endpoint e modello con quelli del proprio provider HTTPS compatibile con Chat Completions, messaggi system/user, max_tokens e risposta testuale JSON senza streaming.

```sh
python brain.py ask --endpoint https://api.openai.com/v1/chat/completions --model MODEL_ID
```

Inserire il compito e poi la chiave al prompt nascosto. Per esecuzioni non interattive fornire GOEF_API_KEY tramite il gestore di segreti dell'host e il compito su stdin. Non usare parametri CLI per le chiavi. Selezionare personalmente un endpoint fidato. Non farlo scegliere al modello. Il server riceve la chiave Bearer, il profilo GOEF, il compito e lo stato della sessione con le ricevute. La chiave non è un campo del prompt. Le chiamate possono comportare costi. Massimo sei richieste per compito, 1600 token richiesti per risposta e timeout di socket di 45 secondi. Nessun retry automatico. Risposte non conformi possono interrompere il lavoro.

## B · Dot o agente già disponibile, senza seconda API key

Dopo il clone, assegnare all'agente questa istruzione operativa.

> Per ogni compito affidato a GOEF segui AGENTS.md dalla radice del clone. Usa start e step per piano, azioni e risposta. Consegna solo il risultato done con limiti e ricevute. In caso di blocco riferisci lo stato e fermati.

Esempio completo PowerShell. L'agente genera i JSON illustrati qui, il framework convalida i passaggi. In un'integrazione programmatica usare stdin senza concatenare testo del modello in una shell.

```powershell
$r = 'Quanto fa 17 + 25?' | python brain.py start | ConvertFrom-Json
$id = $r.session.id
'{"kind":"plan","goal":"reasoning","plan":"Calcolare la somma"}' | python brain.py step $id 0
'{"kind":"action","tool":"sum","value":[17,25]}' | python brain.py step $id 1
'{"kind":"final","answer":"42","limits":"Solo interi","receipts":[1]}' | python brain.py step $id 2
python brain.py audit $id
```

## C · Integrazione diretta Python

```python
import brain
import json

def governed_task(task, model):
    def generate(state):
        return model.generate(json.dumps({"policy": brain.policy(), "session": state}))
    return brain.run(task, generate)
```

Il modello deve restituire testo JSON. L'host conserva il controllo del trasporto. Esporre all'utente solo il risultato restituito da governed_task, senza trasmettere direttamente i messaggi intermedi. Per vincoli obbligatori usare un processo separato controllato dall'host, senza accesso diretto del modello al filesystem, agli strumenti o al canale utente. Un clone con AGENTS.md richiede la collaborazione dell'agente. GOEF non intercetta strumenti nativi o messaggi inviati fuori dal runtime.

## Contratto operativo

| Fase | Controllo |
|---|---|
| start | Verifica seed e STOP. Apre una sessione con identificatore e profilo versionato |
| plan | Richiede obiettivo del grafo e piano pubblico sintetico |
| action | Da zero a quattro azioni, argomenti tipizzati e ricevute numerate |
| final | Richiede risposta, limiti e lista esatta delle ricevute in ordine. Chiude la sessione |
| audit | Mostra orario Unix, tipo di evento e digest dello stato |

Azioni ammesse in questa release

| Nome | Valore | Effetto |
|---|---|---|
| sum | 1–100 interi, valore assoluto fino a 10¹² | Somma deterministica |
| count | Testo | Conteggio parole e caratteri |
| goal | Identificatore di obiettivo | Lettura di metrica, dipendenze e rischi |
| metrics | E001 | Verifica e lettura delle metriche del laboratorio |
| propose | Testo fino a 1500 caratteri | Registra proposta PENDING nella sessione, senza applicarla |

Il runtime rifiuta strumenti sconosciuti, chiavi duplicate, turni ripetuti e ricevute inventate. La verifica riguarda struttura e provenienza delle ricevute. Accuratezza semantica, coerenza del testo con i risultati e qualità del piano richiedono revisione. Navigazione, comandi di sistema, modifica del SIK e schedulazione non sono strumenti disponibili. Il profilo operativo estende il laboratorio con un trasporto scelto esplicitamente dall'host. I registri in seed descrivono il laboratorio v0.1.

## Persistenza e arresto

Sessioni e audit in runs/brain.sqlite3, escluso da Git. Contiene testo in chiaro, incluse richieste e risultati. Usare un clone privato per ciascun operatore e proteggere il file. Non inserire segreti nei compiti. Nessuna memoria condivisa automaticamente tra sessioni. L'audit locale non resiste alla riscrittura del database da parte di chi può modificarlo.

Creare STOP nella radice per arrestare il runtime ai controlli successivi. Non annulla richieste già trasmesse. L'operatore può rimuoverlo per riprendere. Una decisione JSON rifiutata chiude la sessione. Errori di trasporto interrompono il comando.

## Laboratorio originale

[Rapporto GOEF-INIT-001](GOEF-INIT-001.md) · [Dati](seed/) · [Prova E001](evidence/EXPERIMENTS.jsonl)

```powershell
python goef.py verify seed
python goef.py verify evidence
New-Item -ItemType Directory -Force runs
python goef.py run runs/trial01
python goef.py verify runs/trial01
```

Usare una cartella nuova per ogni prova. Licenza MIT.
