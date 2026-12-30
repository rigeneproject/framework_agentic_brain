# Framework Agentic Brain · GOEF 0.1

General Organismic Evolution Framework, derivato dal progetto GPTdot. Laboratorio locale per valutare adattamenti prima di proporli a una persona. Stato **proposal-only**.

[Rapporto GOEF-INIT-001](GOEF-INIT-001.md) · [Dati iniziali](seed/) · [Prova E001](evidence/EXPERIMENTS.jsonl) · [Registro](evidence/EVOLUTION_LEDGER.jsonl)

## Riproduzione

Dalla radice del repository con Python 3.10+ e la sola libreria standard, in PowerShell

```powershell
python -m unittest -v
python goef.py verify seed
python goef.py verify evidence
New-Item -ItemType Directory -Force runs
python goef.py run runs/trial01
python goef.py verify runs/trial01
```

Scegli una nuova directory per ogni esecuzione. Una cartella esistente viene rifiutata. Un file STOP alla radice sospende le nuove prove e interrompe la prova corrente al prossimo controllo. Ignora le copie prive di manifest valido. Per tornare allo stato iniziale verifica seed e avvia una nuova prova. Nessuna prova promuove modifiche. I dati in runs restano locali.

## Collegare un agente

Il contratto minimo è generate(prompt: str) -> str. ChatAdapter riceve nome del modello e funzione di trasporto fidata compatibile con Chat Completions. Legge GOEF_API_KEY dall'ambiente del processo solo alla chiamata. Il test test_transport illustra il contratto con dati sintetici. Per protocolli diversi implementare generate con il relativo SDK. Non inserire chiavi in Git, prompt o file JSON.

La CLI usa solo il simulatore. Il trasporto di rete e l'esecuzione di prove a pagamento restano da approvare. Prima di collegare un provider occorrono endpoint autorizzato, limiti di costo, timeout, gestione sicura degli errori e verifica del trattamento dei dati. Non affidare il trasporto a codice proposto da un modello.

Licenza MIT. Vedi LICENSE.
