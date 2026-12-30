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
